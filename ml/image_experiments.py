"""Image experiments: trained CNNs vs a zero-shot vision LLM vs a confidence-gated hybrid.

Tasks
  T1  issue type   : road_damage | garbage | no_issue          (785 images)
  T2  pothole severity: none | low | medium | severe           (385 pothole-set images)

Models compared (same train/val/test split, same test images)
  resnet18_lr   : frozen ImageNet ResNet18 features + logistic regression
  mobilenet_lr  : frozen ImageNet MobileNetV3-small features + logistic regression
  mobilenet_ft  : MobileNetV3-small fine-tuned (last 3 blocks + head, augmentation)
  vlm_zero_shot : Groq vision LLM with the production prompt, no training
  hybrid        : fine-tuned CNN if its confidence >= tau, else the vision LLM (tau chosen on validation)

Leakage control: consecutive photo numbers (IMG_1181, IMG_1182...) are grouped and never split apart.
Usage: python ml/image_experiments.py [--skip-vlm] [--epochs 8]
"""
import argparse
import base64
import hashlib
import json
import re
import sys
import time
from io import BytesIO

import httpx
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torchvision
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from torchvision import transforms as T

from common import OUT, RAW, ROOT, SEED, load_env, seed_everything

sys.path.insert(0, str(ROOT / "backend"))
from app.services.classifier import _PROMPT, parse_classification  # noqa: E402  (single source of truth for the prompt)

T1_CLASSES = ["road_damage", "garbage", "no_issue"]
T2_CLASSES = ["none", "low", "medium", "severe"]
MODELS_DIR = OUT / "models"
MODELS_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------- data
def build_frame() -> pd.DataFrame:
    m = pd.read_csv(RAW / "hf" / "images_manifest.csv")
    rows = []
    for r in m.itertuples():
        p = r.path.replace("\\", "/")  # manifest was written on Windows; forward slashes work on every OS
        if "Pothole" in r.source:
            sev = r.rel.split("/")[2]
            num = re.search(r"(\d+)", r.rel.split("/")[-1])
            rows.append(dict(path=p, sev=sev, t1="no_issue" if sev == "none" else "road_damage",
                             num=int(num.group(1)) if num else -1, src="pothole"))
        else:
            rows.append(dict(path=p, sev=None, t1="garbage", num=-1, src="garbage"))
    df = pd.DataFrame(rows)
    # Near-duplicate shots of one pothole must stay in one split. Photo numbers run consecutively across the whole dataset, so
    # "number within 3 of the previous" chained all 335 pothole photos into ONE group (train had no val/test examples of
    # road damage). Instead: blocks of 5 consecutive photo numbers inside one severity folder form a group, and the split is
    # done separately inside each class (stratified), so every split contains every class.
    df["stratum"] = np.where(df["src"] == "pothole", df["sev"].fillna("none"), "garbage")
    df = df.sort_values(["src", "sev", "num", "path"]).reset_index(drop=True)
    block = np.where(df["src"] == "pothole", df["num"] // 5, np.arange(len(df)))  # garbage photos: one group each
    df["group"] = pd.factorize(df["stratum"] + ":" + pd.Series(block).astype(str))[0]
    rng = np.random.default_rng(SEED)
    split_of = {}
    for stratum in sorted(df["stratum"].unique()):
        sub = df[df["stratum"] == stratum]
        sizes = sub.groupby("group").size()
        groups = sizes.index.to_numpy().copy()
        rng.shuffle(groups)
        counts, n = {"train": 0, "val": 0, "test": 0}, len(sub)
        target = {"train": 0.70 * n, "val": 0.15 * n, "test": 0.15 * n}
        for g in groups:
            s = max(counts, key=lambda k: target[k] - counts[k])
            split_of[g] = s
            counts[s] += int(sizes[g])
    df["split"] = df["group"].map(split_of)
    return df.drop(columns=["stratum"])


def load_pil(path: str, short=256) -> Image.Image:
    im = Image.open(RAW / path).convert("RGB")
    w, h = im.size
    s = short / min(w, h)
    return im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.BILINEAR)


# ---------------------------------------------------------------- CNN models
def extract_features(kind: str, imgs: list[Image.Image]) -> np.ndarray:
    if kind == "resnet18":
        w = torchvision.models.ResNet18_Weights.IMAGENET1K_V1
        m = torchvision.models.resnet18(weights=w)
        m.fc = nn.Identity()
    else:
        w = torchvision.models.MobileNet_V3_Small_Weights.IMAGENET1K_V1
        m = torchvision.models.mobilenet_v3_small(weights=w)
        m.classifier = nn.Identity()
    m.eval()
    tf = w.transforms()
    out = []
    with torch.no_grad():
        for i in range(0, len(imgs), 32):
            x = torch.stack([tf(im) for im in imgs[i:i + 32]])
            out.append(m(x).numpy())
    return np.concatenate(out)


def fit_lr(Xtr, ytr, Xva, yva):
    best = None
    for C in (0.05, 0.2, 1.0, 5.0):
        clf = LogisticRegression(C=C, max_iter=3000, class_weight="balanced").fit(Xtr, ytr)
        f1 = f1_score(yva, clf.predict(Xva), average="macro")
        if best is None or f1 > best[0]:
            best = (f1, C, clf)
    return best[2], best[1]


def finetune(tr_imgs, ytr, va_imgs, yva, n_classes, epochs, tag):
    w = torchvision.models.MobileNet_V3_Small_Weights.IMAGENET1K_V1
    m = torchvision.models.mobilenet_v3_small(weights=w)
    m.classifier[3] = nn.Linear(m.classifier[3].in_features, n_classes)
    for p in m.parameters():
        p.requires_grad = False
    for p in list(m.features[-3:].parameters()) + list(m.classifier.parameters()):
        p.requires_grad = True
    norm = T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    aug = T.Compose([T.RandomResizedCrop(224, scale=(0.6, 1.0)), T.RandomHorizontalFlip(),
                     T.ColorJitter(0.25, 0.25, 0.25), T.ToTensor(), norm])
    ev = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(), norm])
    counts = np.bincount(ytr, minlength=n_classes).astype(float)
    cw = torch.tensor(counts.sum() / (n_classes * np.maximum(counts, 1)), dtype=torch.float32)
    lossf = nn.CrossEntropyLoss(weight=cw, label_smoothing=0.05)
    opt = torch.optim.AdamW([
        {"params": m.features[-3:].parameters(), "lr": 2e-4},
        {"params": m.classifier.parameters(), "lr": 1e-3}], weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    yva = np.asarray(yva)
    best, best_state, hist = -1, None, []
    rng = np.random.default_rng(SEED)
    for ep in range(epochs):
        m.train()
        idx = rng.permutation(len(tr_imgs))
        tl = 0.0
        for i in range(0, len(idx), 32):
            b = idx[i:i + 32]
            x = torch.stack([aug(tr_imgs[j]) for j in b])
            y = torch.tensor([ytr[j] for j in b])
            opt.zero_grad()
            loss = lossf(m(x), y)
            loss.backward()
            opt.step()
            tl += loss.item() * len(b)
        sched.step()
        pv = predict_proba(m, va_imgs, ev)
        f1 = f1_score(yva, pv.argmax(1), average="macro")
        hist.append({"epoch": ep + 1, "train_loss": round(tl / len(idx), 4), "val_macro_f1": round(float(f1), 4),
                     "val_acc": round(float(accuracy_score(yva, pv.argmax(1))), 4)})
        print(f"  [{tag}] epoch {ep + 1}/{epochs} loss {tl / len(idx):.3f} val_f1 {f1:.3f}", flush=True)
        if f1 > best:
            best, best_state = f1, {k: v.clone() for k, v in m.state_dict().items()}
    m.load_state_dict(best_state)
    return m, ev, hist


def predict_proba(m, imgs, ev):
    m.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(imgs), 32):
            x = torch.stack([ev(im) for im in imgs[i:i + 32]])
            out.append(torch.softmax(m(x), 1).numpy())
    return np.concatenate(out)


# ---------------------------------------------------------------- zero-shot VLM (Groq)
VLM_CACHE = OUT / "vlm_image_cache.json"


def vlm_predict(path: str, cache: dict, key: str, model: str) -> dict:
    h = hashlib.sha256((RAW / path).read_bytes()).hexdigest()
    if h in cache and not cache[h].get("error"):
        return cache[h]
    # 384 px short side: at 640 px each call cost ~5x the tokens and the free tier (8,000 tokens/min) made the run take hours.
    im = load_pil(path, short=384)
    buf = BytesIO()
    im.save(buf, "JPEG", quality=85)
    uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    body = {"model": model, "max_tokens": 300, "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "text", "text": f"{_PROMPT}\n\nCitizen text: (none)"}, {"type": "image_url", "image_url": {"url": uri}}]}]}
    res = {"error": True, "latency": None}
    for attempt in range(6):
        t0 = time.time()
        try:
            r = httpx.post("https://api.groq.com/openai/v1/chat/completions", json=body,
                           headers={"Authorization": f"Bearer {key}"}, timeout=60)
        except httpx.HTTPError:
            time.sleep(3)
            continue
        if r.status_code == 429:
            time.sleep(float(r.headers.get("retry-after", 6)) + 1)
            continue
        if r.status_code >= 500:
            time.sleep(3)
            continue
        if r.status_code == 200:
            c = parse_classification(r.json()["choices"][0]["message"]["content"])
            res = {"error": False, "category": c.category, "severity": c.severity, "confidence": c.confidence,
                   "description": c.description, "latency": round(time.time() - t0, 2)}
        break
    cache[h] = res
    VLM_CACHE.write_text(json.dumps(cache), encoding="utf-8")
    time.sleep(1.0)  # the token-per-minute limit is the real throttle; 429s are retried above
    return res


def vlm_to_t1(p: dict) -> str:
    return {"road": "road_damage", "garbage": "garbage"}.get(p.get("category"), "no_issue")


def vlm_to_t2(p: dict) -> str:
    if p.get("category") != "road":
        return "none"
    s = p.get("severity", 1)
    return "low" if s <= 2 else "medium" if s == 3 else "severe"


# ---------------------------------------------------------------- metrics
def metrics(y, pred, classes, seed=SEED):
    y, pred = np.asarray(y), np.asarray(pred)
    acc = float(accuracy_score(y, pred))
    rng = np.random.default_rng(seed)
    boots = [accuracy_score(y[i], pred[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(1000))]
    return {
        "n": int(len(y)), "accuracy": round(acc, 4),
        "accuracy_ci95": [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)],
        "macro_f1": round(float(f1_score(y, pred, average="macro", labels=range(len(classes)))), 4),
        "per_class_f1": {c: round(float(f), 4) for c, f in zip(classes, f1_score(y, pred, average=None, labels=range(len(classes))), strict=True)},
        "confusion": confusion_matrix(y, pred, labels=range(len(classes))).tolist(),
    }


def pick_tau(conf_va, cnn_va, vlm_va, y_va):
    best = None
    for tau in np.round(np.arange(0.5, 1.001, 0.025), 3):
        use_cnn = conf_va >= tau
        pred = np.where(use_cnn, cnn_va, vlm_va)
        f1 = f1_score(y_va, pred, average="macro")
        rate = 1 - use_cnn.mean()
        key = (round(f1, 3), -rate)  # best val F1, then fewest LLM calls
        if best is None or key > best[0]:
            best = (key, float(tau))
    return best[1]


# ---------------------------------------------------------------- main
def run_task(name, classes, df, imgs, feats, args, vlm_map, vlm_preds):
    print(f"\n=== {name} ===", flush=True)
    label_col = "t1" if name == "T1_issue_type" else "sev"
    sub = df[df[label_col].notna()].copy()
    if name != "T1_issue_type":
        sub = sub[sub["src"] == "pothole"]
    ids = {c: i for i, c in enumerate(classes)}
    y = sub[label_col].map(ids).to_numpy()
    sp = sub["split"].to_numpy()
    idx = {s: np.where(sp == s)[0] for s in ("train", "val", "test")}
    sub_idx = sub.index.to_numpy()
    print({s: dict(zip(classes, np.bincount(y[i], minlength=len(classes)).tolist(), strict=True)) for s, i in idx.items()}, flush=True)

    res, probs = {}, {}
    for kind in ("resnet18", "mobilenet"):
        X = feats[kind][sub_idx]
        clf, C = fit_lr(X[idx["train"]], y[idx["train"]], X[idx["val"]], y[idx["val"]])
        pv, pt = clf.predict_proba(X[idx["val"]]), clf.predict_proba(X[idx["test"]])
        probs[f"{kind}_lr"] = (pv, pt)
        res[f"{kind}_lr"] = {"test": metrics(y[idx["test"]], pt.argmax(1), classes), "val_macro_f1": round(float(f1_score(y[idx["val"]], pv.argmax(1), average="macro")), 4), "C": C}
        print(f"  {kind}_lr  test acc {res[f'{kind}_lr']['test']['accuracy']}  macroF1 {res[f'{kind}_lr']['test']['macro_f1']}", flush=True)

    sub_imgs = [imgs[i] for i in sub_idx]
    t0 = time.time()
    m, ev, hist = finetune([sub_imgs[i] for i in idx["train"]], y[idx["train"]].tolist(),
                           [sub_imgs[i] for i in idx["val"]], y[idx["val"]], len(classes), args.epochs, name)
    train_s = time.time() - t0
    pv = predict_proba(m, [sub_imgs[i] for i in idx["val"]], ev)
    t1 = time.time()
    pt = predict_proba(m, [sub_imgs[i] for i in idx["test"]], ev)
    infer_ms = 1000 * (time.time() - t1) / max(1, len(idx["test"]))
    probs["mobilenet_ft"] = (pv, pt)
    res["mobilenet_ft"] = {"test": metrics(y[idx["test"]], pt.argmax(1), classes),
                           "val_macro_f1": round(float(f1_score(y[idx["val"]], pv.argmax(1), average="macro")), 4),
                           "train_seconds": round(train_s, 1), "cpu_ms_per_image": round(infer_ms, 1), "history": hist}
    print(f"  mobilenet_ft test acc {res['mobilenet_ft']['test']['accuracy']}  macroF1 {res['mobilenet_ft']['test']['macro_f1']}", flush=True)
    torch.save(m.state_dict(), MODELS_DIR / f"mobilenet_v3_small_{name}.pt")

    if vlm_preds is not None:
        paths = sub["path"].to_numpy()
        def vl(split):
            return np.array([ids[vlm_map(vlm_preds[paths[i]])] for i in idx[split]])
        errs = sum(1 for i in idx["test"] if vlm_preds[paths[i]].get("error"))
        lat = [vlm_preds[paths[i]]["latency"] for i in idx["test"] if vlm_preds[paths[i]].get("latency")]
        v_va, v_te = vl("val"), vl("test")
        res["vlm_zero_shot"] = {"test": metrics(y[idx["test"]], v_te, classes),
                                "val_macro_f1": round(float(f1_score(y[idx["val"]], v_va, average="macro")), 4),
                                "api_errors_on_test": int(errs), "mean_latency_s": round(float(np.mean(lat)), 2) if lat else None}
        print(f"  vlm_zero_shot test acc {res['vlm_zero_shot']['test']['accuracy']}  macroF1 {res['vlm_zero_shot']['test']['macro_f1']}", flush=True)

        best_name = max(("resnet18_lr", "mobilenet_lr", "mobilenet_ft"), key=lambda k: res[k]["val_macro_f1"])
        pv, pt = probs[best_name]
        tau = pick_tau(pv.max(1), pv.argmax(1), v_va, y[idx["val"]])
        use = pt.max(1) >= tau
        hyb = np.where(use, pt.argmax(1), v_te)
        res["hybrid"] = {"cnn": best_name, "tau_chosen_on_val": tau, "llm_call_rate": round(float(1 - use.mean()), 3),
                         "test": metrics(y[idx["test"]], hyb, classes)}
        sweep = []
        for t in np.round(np.arange(0.5, 1.001, 0.05), 2):
            u = pt.max(1) >= t
            sweep.append({"tau": float(t), "llm_call_rate": round(float(1 - u.mean()), 3),
                          "accuracy": round(float(accuracy_score(y[idx["test"]], np.where(u, pt.argmax(1), v_te))), 4)})
        res["hybrid"]["sweep"] = sweep
        print(f"  hybrid({best_name}, tau={tau}) test acc {res['hybrid']['test']['accuracy']} macroF1 {res['hybrid']['test']['macro_f1']} LLM calls {res['hybrid']['llm_call_rate']:.0%}", flush=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-vlm", action="store_true")
    ap.add_argument("--epochs", type=int, default=8)
    args = ap.parse_args()
    load_env()
    seed_everything()
    torch.set_num_threads(6)

    df = build_frame()
    print("images:", len(df), "| splits:", df["split"].value_counts().to_dict(), "| groups:", df["group"].nunique(), flush=True)
    imgs = [load_pil(p) for p in df["path"]]
    feats = {k: extract_features(k, imgs) for k in ("resnet18", "mobilenet")}
    print("features extracted", {k: v.shape for k, v in feats.items()}, flush=True)

    vlm_preds = None
    if not args.skip_vlm:
        key = __import__("os").environ.get("GROQ_API_KEY", "")
        model = __import__("os").environ.get("GROQ_MODEL", "qwen/qwen3.8-27b")
        if not key:
            sys.exit("GROQ_API_KEY missing (put it in .env)")
        cache = json.loads(VLM_CACHE.read_text(encoding="utf-8")) if VLM_CACHE.exists() else {}
        need = df[df["split"].isin(["val", "test"])]
        print(f"zero-shot VLM on {len(need)} val+test images (cached: {sum(1 for p in need['path'] if hashlib.sha256((RAW / p).read_bytes()).hexdigest() in cache)})", flush=True)
        vlm_preds = {}
        for n, p in enumerate(need["path"], 1):
            vlm_preds[p] = vlm_predict(p, cache, key, model)
            if n % 20 == 0:
                print(f"  vlm {n}/{len(need)}", flush=True)

    results = {"meta": {"seed": SEED, "epochs": args.epochs, "n_images": len(df), "splits": df["split"].value_counts().to_dict(),
                        "vlm_model": None if args.skip_vlm else model, "torch": torch.__version__, "device": "cpu"}}
    results["T1_issue_type"] = run_task("T1_issue_type", T1_CLASSES, df, imgs, feats, args, vlm_to_t1, vlm_preds)
    results["T2_pothole_severity"] = run_task("T2_pothole_severity", T2_CLASSES, df, imgs, feats, args, vlm_to_t2, vlm_preds)
    (OUT / "image_results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("\nwrote", OUT / "image_results.json")


if __name__ == "__main__":
    main()
