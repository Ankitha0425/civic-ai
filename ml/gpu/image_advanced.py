"""Stronger image models on the SAME (corrected) split, tasks and metrics as image_experiments.py (T1 issue type, T2 pothole severity).

  1. DINOv2 (facebook/dinov2-base) frozen features + logistic regression (C tuned on validation)
  2. CLIP ViT-B/16 (openai/clip-vit-base-patch16): zero-shot with fixed text prompts AND a linear probe on its image features
  3. ConvNeXt-tiny fine-tuned (torchvision ImageNet weights)
  4. ViT-B/16 fine-tuned (torchvision ImageNet weights)
  5. T2 only: ordinal (CORAL cumulative-logit) version of the best fine-tuned model, compared with its plain classifier
Fine-tuning rules: AdamW, cosine schedule with 10% warmup, backbone lr 2e-5 / head lr 1e-3, random-resized-crop + flip + light colour jitter,
max 30 epochs, early stopping on VALIDATION macro-F1 (patience 5), 3 seeds (42/43/44). Frozen-feature models are deterministic: one run.

CAVEATS (also in the results file): T1 mixes two different datasets (potholes vs garbage bins) so it is nearly trivial; T2 has only 5 `none`
test images; images are not Bengaluru-specific. The class-weighted loss with label smoothing 0.05 is the recipe of the old MobileNet baseline,
kept so rows stay comparable (label smoothing affects calibration).

Usage (from ml/):  CIVIC_RESULTS_DIR=results_gpu python gpu/image_advanced.py [--smoke] [--only convnext_tiny_ft ...] [--force]
Writes results_gpu/image_advanced_results.json (resumable per task+model).
"""
import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("CIVIC_RESULTS_DIR", "results_gpu")

import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torch.nn.functional as F  # noqa: E402
import torchvision  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import f1_score  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402
from torchvision import transforms as T  # noqa: E402
from transformers import get_cosine_schedule_with_warmup  # noqa: E402

import image_experiments as ie  # noqa: E402
from adv_common import SEEDS, STD_NOTE, EarlyStopper, _sd, agg_metric, err_record, load_results, run_metrics, save_results  # noqa: E402
from common import OUT, seed_everything  # noqa: E402

DEV = "cuda" if torch.cuda.is_available() else "cpu"
TASKS = {"T1_issue_type": ie.T1_CLASSES, "T2_pothole_severity": ie.T2_CLASSES}
LABELS = {"dinov2_base_lr": "DINOv2-B frozen + LogReg", "clip_vitb16_zeroshot": "CLIP ViT-B/16 zero-shot",
          "clip_vitb16_linear_probe": "CLIP ViT-B/16 linear probe", "convnext_tiny_ft": "ConvNeXt-tiny fine-tuned",
          "vit_b16_ft": "ViT-B/16 fine-tuned"}
FROZEN = ["dinov2_base_lr", "clip_vitb16_zeroshot", "clip_vitb16_linear_probe"]
FINETUNED = ["convnext_tiny_ft", "vit_b16_ft"]
CAVEATS = ["T1 images come from two different datasets (potholes vs garbage bins), so T1 is nearly trivial: ~100% mostly reflects dataset differences.",
           "Only 5 `no_issue`/`none` images are in the test set (8 in val), so per-class numbers for that class are very noisy.",
           "Images are public Hugging Face datasets (potholes MIT, garbage bins CC-BY-4.0), not Bengaluru-specific.",
           "Test sets are ~119 images: differences of a few points are within the bootstrap CI."]
# Fixed BEFORE any result was seen; never tuned on val/test. Per-class text embeddings are averaged over the prompts.
CLIP_PROMPTS = {
    "T1_issue_type": {
        "road_damage": ["a photo of a pothole in a road", "a photo of a damaged road with cracks and holes", "a photo of a broken road surface"],
        "garbage": ["a photo of an overflowing garbage bin", "a photo of a pile of rubbish and waste on the street", "a photo of litter and trash dumped around a bin"],
        "no_issue": ["a photo of a smooth undamaged road", "a photo of a clean road surface in good condition", "a photo of a clean street with no garbage"]},
    "T2_pothole_severity": {
        "none": ["a photo of a smooth undamaged road", "a photo of an intact asphalt road surface in good condition"],
        "low": ["a photo of a road with small cracks and a minor shallow pothole", "a photo of a slightly damaged road surface with small cracks"],
        "medium": ["a photo of a road with a medium-sized pothole", "a photo of a road with several moderate potholes"],
        "severe": ["a photo of a road with a large deep pothole", "a photo of a severely damaged road full of big potholes"]}}

_FEATS: dict = {}
_EVT: dict = {}


def _sync():
    if DEV == "cuda":
        torch.cuda.synchronize()


# ------------------------------------------------------------------ data (identical selection to image_experiments.run_task)
def get_task(name, classes, df, smoke):
    label_col = "t1" if name == "T1_issue_type" else "sev"
    sub = df[df[label_col].notna()].copy()
    if name != "T1_issue_type":
        sub = sub[sub["src"] == "pothole"]
    ids = {c: i for i, c in enumerate(classes)}
    y = sub[label_col].map(ids).to_numpy()
    sp = sub["split"].to_numpy()
    idx = {s: np.where(sp == s)[0] for s in ("train", "val", "test")}
    if smoke:
        rng = np.random.default_rng(0)
        idx = {s: np.sort(rng.permutation(i)[:k]) for (s, i), k in zip(idx.items(), (32, 12, 12), strict=True)}
    return {"name": name, "classes": classes, "y": y, "idx": idx, "sub_idx": sub.index.to_numpy(), "ordinal_task": name != "T1_issue_type",
            "counts": {s: dict(zip(classes, np.bincount(y[i], minlength=len(classes)).tolist(), strict=True)) for s, i in idx.items()}}


def metric_fn(td):
    def f(y, pred):
        m = ie.metrics(y, pred, td["classes"])
        if td["ordinal_task"]:
            m["ordinal_mae"] = round(float(np.abs(np.asarray(pred) - np.asarray(y)).mean()), 4)  # mean error in severity steps
        return m
    return f


# ------------------------------------------------------------------ frozen features
@torch.no_grad()
def extract(kind, imgs):
    """Returns (features, total_seconds). Features are L2-normalised for CLIP; DINOv2 = [CLS, mean patch token]."""
    if kind in _FEATS:
        return _FEATS[kind]
    out, t0 = [], time.time()
    if kind == "dinov2":
        from transformers import AutoImageProcessor, AutoModel
        proc, model = AutoImageProcessor.from_pretrained("facebook/dinov2-base"), AutoModel.from_pretrained("facebook/dinov2-base").to(DEV).eval()
        for i in range(0, len(imgs), 32):
            px = proc(images=imgs[i:i + 32], return_tensors="pt")["pixel_values"].to(DEV)
            h = model(pixel_values=px).last_hidden_state
            out.append(torch.cat([h[:, 0], h[:, 1:].mean(1)], 1).float().cpu().numpy())
    else:
        from transformers import CLIPModel, CLIPProcessor
        proc, model = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch16"), CLIPModel.from_pretrained("openai/clip-vit-base-patch16").to(DEV).eval()
        for i in range(0, len(imgs), 32):
            px = proc(images=imgs[i:i + 32], return_tensors="pt")["pixel_values"].to(DEV)
            f = _as_tensor(model.get_image_features(pixel_values=px))
            out.append(F.normalize(f.float(), dim=-1).cpu().numpy())
        _FEATS["clip_model"] = (model, proc)  # kept for the zero-shot text side
    _sync()
    res = (np.concatenate(out), time.time() - t0)
    _FEATS[kind] = res
    if kind == "dinov2":
        del model
        torch.cuda.empty_cache()
    return res


def _as_tensor(x):
    return x if isinstance(x, torch.Tensor) else x.pooler_output


@torch.no_grad()
def clip_text_embeddings(task, classes):
    model, proc = _FEATS["clip_model"]
    embs = []
    for c in classes:
        tok = proc(text=CLIP_PROMPTS[task][c], padding=True, return_tensors="pt").to(DEV)
        e = F.normalize(_as_tensor(model.get_text_features(**tok)).float(), dim=-1).mean(0)
        embs.append(F.normalize(e, dim=-1))
    return torch.stack(embs), float(model.logit_scale.exp())


def run_frozen(key, td, feats_for, smoke):
    y, idx, sub = td["y"], td["idx"], td["sub_idx"]
    mf = metric_fn(td)
    kind = "dinov2" if key.startswith("dinov2") else "clip"
    X_all, ext_s = feats_for(kind)
    X = X_all[sub]
    ms_img = 1000 * ext_s / len(X_all)
    if key == "clip_vitb16_zeroshot":
        W, scale = clip_text_embeddings(td["name"], td["classes"])
        logits = scale * torch.tensor(X, dtype=torch.float32).to(DEV) @ W.T
        P = torch.softmax(logits, -1).cpu().numpy()
        pv, pt = P[idx["val"]], P[idx["test"]]
        return {"seed": None, "val_macro_f1": round(float(f1_score(y[idx["val"]], pv.argmax(1), average="macro")), 4), "train_seconds": 0.0,
                "ms_per_image": round(ms_img, 2), "prompts": CLIP_PROMPTS[td["name"]], "logit_scale": round(scale, 2),
                "test": run_metrics(mf, y[idx["test"]], pt)}
    sc = StandardScaler().fit(X[idx["train"]])
    Z = sc.transform(X)
    best, t0 = None, time.time()
    for C in (0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0):
        clf = LogisticRegression(C=C, max_iter=5000, class_weight="balanced").fit(Z[idx["train"]], y[idx["train"]])
        f1 = f1_score(y[idx["val"]], clf.predict(Z[idx["val"]]), average="macro")
        if best is None or f1 > best[0]:
            best = (f1, C, clf)
    fit_s = time.time() - t0
    pt = best[2].predict_proba(Z[idx["test"]])
    train_s = fit_s + ext_s * len(idx["train"]) / len(X_all)
    return {"seed": None, "C": best[1], "dim": int(X.shape[1]), "val_macro_f1": round(float(best[0]), 4), "train_seconds": round(train_s, 1),
            "ms_per_image": round(ms_img, 2), "test": run_metrics(mf, y[idx["test"]], pt)}


# ------------------------------------------------------------------ fine-tuning
class CoralHead(nn.Module):
    """CORAL: one shared weight vector + (K-1) ordered biases -> K-1 cumulative logits for P(y > k)."""

    def __init__(self, in_features, n_classes):
        super().__init__()
        self.fc = nn.Linear(in_features, 1, bias=False)
        self.bias = nn.Parameter(torch.arange(n_classes - 1, 0, -1).float() / (n_classes - 1))

    def forward(self, x):
        return self.fc(x) + self.bias


def coral_probs(logits):
    s = torch.sigmoid(logits)  # (N, K-1) = P(y > k)
    ones, zeros = torch.ones_like(s[:, :1]), torch.zeros_like(s[:, :1])
    p = torch.cat([ones, s], 1) - torch.cat([s, zeros], 1)  # P(y=k) = P(y>k-1) - P(y>k)
    p = p.clamp_min(1e-6)
    return p / p.sum(1, keepdim=True)


def build_model(arch, n_out, ordinal):
    if arch == "convnext_tiny":
        m = torchvision.models.convnext_tiny(weights=torchvision.models.ConvNeXt_Tiny_Weights.IMAGENET1K_V1)
        in_f = m.classifier[2].in_features
        m.classifier[2] = CoralHead(in_f, n_out) if ordinal else nn.Linear(in_f, n_out)
        head_prefix = "classifier.2"
    else:
        m = torchvision.models.vit_b_16(weights=torchvision.models.ViT_B_16_Weights.IMAGENET1K_V1)
        in_f = m.heads.head.in_features
        m.heads.head = CoralHead(in_f, n_out) if ordinal else nn.Linear(in_f, n_out)
        head_prefix = "heads.head"
    head = [p for n, p in m.named_parameters() if n.startswith(head_prefix)]
    backbone = [p for n, p in m.named_parameters() if not n.startswith(head_prefix)]
    return m, backbone, head


def eval_tensors(imgs):
    """Deterministic eval preprocessing done once for all images (resize 256, centre-crop 224, ImageNet norm)."""
    if "ev" not in _EVT:
        norm = T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ev = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(), norm])
        t0 = time.time()
        _EVT["ev"] = torch.stack([ev(im) for im in imgs])
        _EVT["pre_ms"] = 1000 * (time.time() - t0) / len(imgs)
    return _EVT["ev"], _EVT["pre_ms"]


@torch.no_grad()
def predict_logits(m, X, bs=64):
    m.eval()
    out = []
    for i in range(0, len(X), bs):
        with torch.autocast(DEV, dtype=torch.bfloat16, enabled=DEV == "cuda"):
            out.append(m(X[i:i + bs].to(DEV)).float().cpu())
    return torch.cat(out)


def finetune_run(arch, td, imgs, seed, ordinal, max_epochs, patience, bs=32):
    y, idx, sub = td["y"], td["idx"], td["sub_idx"]
    K, mf = len(td["classes"]), metric_fn(td)
    seed_everything(seed)
    torch.backends.cudnn.benchmark = False
    EV, pre_ms = eval_tensors(imgs)
    EVs = EV[sub]
    norm = T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    aug = T.Compose([T.RandomResizedCrop(224, scale=(0.6, 1.0)), T.RandomHorizontalFlip(), T.ColorJitter(0.25, 0.25, 0.25), T.ToTensor(), norm])
    tr_imgs = [imgs[sub[i]] for i in idx["train"]]
    ytr = y[idx["train"]]
    m, backbone, head = build_model(arch, K, ordinal)
    m.to(DEV)
    counts = np.bincount(ytr, minlength=K).astype(float)
    cw = torch.tensor(counts.sum() / (K * np.maximum(counts, 1)), dtype=torch.float32).to(DEV)
    ce = nn.CrossEntropyLoss(weight=cw, label_smoothing=0.05)
    levels_of = lambda yy: (yy[:, None] > torch.arange(K - 1, device=yy.device)[None]).float()  # noqa: E731

    def train_loss(logits, yy):
        if not ordinal:
            return ce(logits, yy)
        bce = F.binary_cross_entropy_with_logits(logits, levels_of(yy), reduction="none").mean(1)
        return (bce * cw[yy]).sum() / cw[yy].sum()  # same class balancing as the plain classifier

    def val_loss_fn(logits, yy):  # unweighted, no smoothing: NLL (plain) / mean threshold BCE (ordinal)
        return float(F.cross_entropy(logits, yy) if not ordinal else F.binary_cross_entropy_with_logits(logits, levels_of(yy)))

    to_probs = (lambda lg: coral_probs(lg)) if ordinal else (lambda lg: torch.softmax(lg, -1))
    # standard CORAL rule: predicted rank = number of cumulative thresholds with P(y > k) > 0.5 (argmax of the derived class probabilities
    # starves the middle classes; a first attempt that used it collapsed to none/severe and is kept as a discarded attempt in the JSON)
    to_pred = (lambda lg: (torch.sigmoid(lg) > 0.5).sum(1)) if ordinal else (lambda lg: torch.softmax(lg, -1).argmax(1))
    opt = torch.optim.AdamW([{"params": backbone, "lr": 2e-5}, {"params": head, "lr": 1e-3}], weight_decay=1e-4)
    steps = max_epochs * ((len(tr_imgs) + bs - 1) // bs)
    sched = get_cosine_schedule_with_warmup(opt, int(0.1 * steps), steps)
    stopper, hist = EarlyStopper(patience), []
    yva_t = torch.tensor(y[idx["val"]])
    _sync()
    t0 = time.time()
    for ep in range(1, max_epochs + 1):
        m.train()
        order = np.random.default_rng(seed * 1000 + ep).permutation(len(tr_imgs))
        tl = 0.0
        for i in range(0, len(order), bs):
            b = order[i:i + bs]
            x = torch.stack([aug(tr_imgs[j]) for j in b]).to(DEV)
            yy = torch.tensor(ytr[b]).to(DEV)
            opt.zero_grad()
            with torch.autocast(DEV, dtype=torch.bfloat16, enabled=DEV == "cuda"):
                logits = m(x).float()
            loss = train_loss(logits, yy)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            opt.step()
            sched.step()
            tl += loss.item() * len(b)
        lg = predict_logits(m, EVs[idx["val"]])
        f1 = float(f1_score(y[idx["val"]], to_pred(lg).numpy(), average="macro"))
        vl = val_loss_fn(lg, yva_t)
        hist.append({"epoch": ep, "train_loss": round(tl / len(order), 4), "val_loss": round(vl, 4), "val_macro_f1": round(f1, 4)})
        print(f"    [{td['name']}/{arch}{'/coral' if ordinal else ''}] seed {seed} epoch {ep}/{max_epochs} train_loss {tl / len(order):.3f} val_loss {vl:.3f} val_f1 {f1:.4f}", flush=True)
        if stopper.step(f1, ep, m):
            break
    _sync()
    train_s = time.time() - t0
    stopper.restore(m)
    t1 = time.time()
    lg_t = predict_logits(m, EVs[idx["test"]])
    pt, pred_t = to_probs(lg_t).numpy(), to_pred(lg_t).numpy()
    _sync()
    ms = 1000 * (time.time() - t1) / len(idx["test"]) + pre_ms
    run = {"seed": seed, "best_epoch": stopper.best_epoch, "epochs_run": len(hist), "stopped_early": len(hist) < max_epochs,
           "val_macro_f1": round(stopper.best, 4), "train_seconds": round(train_s, 1), "ms_per_image": round(ms, 2), "history": hist,
           "pred_rule": "CORAL rank = count of thresholds with P(y>k)>0.5 (ECE uses the derived class probability of that class)" if ordinal else "argmax softmax",
           "test": run_metrics(mf, y[idx["test"]], pt, pred=pred_t)}
    params = round(sum(p.numel() for p in m.parameters()) / 1e6, 1)
    del m, opt
    torch.cuda.empty_cache()
    return run, params


def summarise(runs):
    out = {"test": agg_metric([r["test"] for r in runs]), "val_macro_f1_mean": round(float(np.mean([r["val_macro_f1"] for r in runs])), 4),
           "train_seconds_mean": round(float(np.mean([r["train_seconds"] for r in runs])), 1),
           "train_seconds_std": round(_sd([r["train_seconds"] for r in runs]), 1), "ms_per_image_mean": round(float(np.mean([r["ms_per_image"] for r in runs])), 2)}
    if "best_epoch" in runs[0]:
        out |= {"best_epochs": [r["best_epoch"] for r in runs], "epochs_run": [r["epochs_run"] for r in runs]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="+", default=None, help="subset of: " + ", ".join(FROZEN + FINETUNED + ["ordinal"]))
    ap.add_argument("--max-epochs", type=int, default=30)
    ap.add_argument("--patience", type=int, default=5)
    ap.add_argument("--smoke", action="store_true", help="tiny subset, 1 seed, 2 epochs")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    torch.backends.cuda.matmul.allow_tf32 = True
    seeds, max_epochs, patience = (SEEDS[:1], 2, 2) if a.smoke else (SEEDS, a.max_epochs, a.patience)
    todo = a.only or (FROZEN + FINETUNED + ["ordinal"])

    df = ie.build_frame()
    print("images:", len(df), "| splits:", df["split"].value_counts().to_dict(), "| groups:", df["group"].nunique(), "| device", DEV,
          torch.cuda.get_device_name(0) if DEV == "cuda" else "", flush=True)
    imgs = [ie.load_pil(p) for p in df["path"]]  # short side 256, same as the old pipeline
    path = OUT / "image_advanced_results.json"
    res = load_results(path)
    res["meta"] = {"caveats": CAVEATS, "seeds": list(seeds), "max_epochs": max_epochs, "patience": patience, "smoke": a.smoke,
                   "early_stopping_on": "validation macro-F1 (never the test set)", "std": STD_NOTE,
                   "optimizer": "AdamW wd 1e-4, backbone lr 2e-5, head lr 1e-3, cosine over max_epochs with 10% warmup, bf16 autocast, batch 32, grad-clip 1.0",
                   "augmentation": "RandomResizedCrop(224, scale 0.6-1) + horizontal flip + ColorJitter(0.25,0.25,0.25)",
                   "loss": "class-weighted cross-entropy, label smoothing 0.05 (same recipe as the old MobileNet baseline); ordinal = class-weighted CORAL BCE",
                   "ci": "accuracy_ci95_mean_of_seeds = mean of per-seed bootstrap 95% CI bounds (1000 resamples, same code as the old rows)",
                   "ms_per_image": "fine-tuned: GPU forward + CPU preprocessing per image, batch 64; frozen: feature extraction incl. preprocessing, batch 32",
                   "split": "corrected build_frame() split (grouped, stratified 70/15/15); counts under each task",
                   "gpu": torch.cuda.get_device_name(0) if DEV == "cuda" else None, "torch": torch.__version__}
    res.setdefault("tasks", {})
    feats_for = lambda kind: extract(kind, imgs)  # noqa: E731

    def done(task, key):
        return res["tasks"].get(task, {}).get("models", {}).get(key, {}).get("status") == "ok" and not a.force

    for task, classes in TASKS.items():
        td = get_task(task, classes, df, a.smoke)
        t = res["tasks"].setdefault(task, {"models": {}})
        t |= {"classes": classes, "split_counts": td["counts"]}
        print(f"\n=== {task} {td['counts']}", flush=True)
        for key in [k for k in FROZEN + FINETUNED if k in todo]:
            if done(task, key):
                print(f"== {key}: already done, skipping", flush=True)
                continue
            print(f"== {task} / {key}", flush=True)
            t0 = time.time()
            try:
                if key in FROZEN:
                    runs, params = [run_frozen(key, td, feats_for, a.smoke)], None
                    entry = {"family": "frozen_" + ("zero_shot" if "zeroshot" in key else "logreg"), "note": "deterministic (no training seeds): single run, std = 0"}
                else:
                    runs, params = [], None
                    for s in seeds:
                        r, params = finetune_run("convnext_tiny" if key.startswith("convnext") else "vit_b_16", td, imgs, s, False, max_epochs, patience)
                        runs.append(r)
                        print(f"  seed {s}: best_epoch {r['best_epoch']} val_f1 {r['val_macro_f1']} | test acc {r['test']['accuracy']} f1 {r['test']['macro_f1']} | {r['train_seconds']}s", flush=True)
                    entry = {"family": "finetune"}
                t["models"][key] = entry | {"status": "ok", "label": LABELS[key], "params_m": params, "runs": runs, "aggregate": summarise(runs),
                                            "wall_seconds": round(time.time() - t0, 1)}
                ag = t["models"][key]["aggregate"]["test"]
                print(f"  -> test acc {ag['accuracy_mean']}±{ag['accuracy_std']} macroF1 {ag['macro_f1_mean']}±{ag['macro_f1_std']} ECE {ag['ece_mean']}", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"  {key} FAILED: {type(e).__name__}: {str(e)[:300]}", flush=True)
                t["models"][key] = {"label": LABELS[key]} | err_record(e)
                torch.cuda.empty_cache()
            save_results(path, res)

    # ---- T2 ordinal version of the best fine-tuned model (best = highest mean validation macro-F1 of the plain classifier)
    if "ordinal" in todo:
        task = "T2_pothole_severity"
        t = res["tasks"].setdefault(task, {"models": {}})
        cands = {k: v["aggregate"]["val_macro_f1_mean"] for k, v in t["models"].items() if k in FINETUNED and v.get("status") == "ok"}
        if not cands:
            print("ordinal: no fine-tuned T2 model finished, skipping", flush=True)
        else:
            best_key = max(cands, key=cands.get)
            okey = best_key.replace("_ft", "_coral_ordinal")
            if done(task, okey):
                print(f"== {okey}: already done, skipping", flush=True)
            else:
                td = get_task(task, TASKS[task], df, a.smoke)
                arch = "convnext_tiny" if best_key.startswith("convnext") else "vit_b_16"
                print(f"\n== ordinal version of {best_key} (best val macro-F1 {cands[best_key]})", flush=True)
                t0 = time.time()
                try:
                    runs, params = [], None
                    for s in seeds:
                        r, params = finetune_run(arch, td, imgs, s, True, max_epochs, patience)
                        runs.append(r)
                        print(f"  seed {s}: best_epoch {r['best_epoch']} val_f1 {r['val_macro_f1']} | test acc {r['test']['accuracy']} f1 {r['test']['macro_f1']} mae {r['test']['ordinal_mae']}", flush=True)
                    plain = t["models"][best_key]["aggregate"]["test"]
                    ag = agg_metric([r["test"] for r in runs])
                    t["models"][okey] = {"status": "ok", "family": "finetune_ordinal", "label": LABELS[best_key].replace("fine-tuned", "fine-tuned + CORAL ordinal"),
                                         "based_on": best_key, "params_m": params, "runs": runs, "aggregate": summarise(runs), "wall_seconds": round(time.time() - t0, 1),
                                         "vs_plain": {k: round(ag[k] - plain[k], 4) for k in ("accuracy_mean", "macro_f1_mean", "ece_mean")} |
                                                     {"ordinal_mae_mean_ordinal": ag.get("ordinal_mae_mean"), "ordinal_mae_mean_plain": plain.get("ordinal_mae_mean")}}
                    print(f"  -> ordinal acc {ag['accuracy_mean']}±{ag['accuracy_std']} F1 {ag['macro_f1_mean']} MAE {ag.get('ordinal_mae_mean')} | plain acc {plain['accuracy_mean']} F1 {plain['macro_f1_mean']} MAE {plain.get('ordinal_mae_mean')}", flush=True)
                except Exception as e:  # noqa: BLE001
                    print(f"  ordinal FAILED: {type(e).__name__}: {str(e)[:300]}", flush=True)
                    t["models"][okey] = {"label": "ordinal"} | err_record(e)
                save_results(path, res)
    print("wrote", path, flush=True)


if __name__ == "__main__":
    main()
