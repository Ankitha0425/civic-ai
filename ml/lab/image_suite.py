"""IMAGE SUITE on the pothole + garbage photos (Hugging Face datasets, see docs/DATA_SOURCES.md; NOT verified as Bengaluru).

Tasks: T1 = issue type (road_damage / garbage / no_issue) under THREE protocols (pooled sources, train Hugging Face -> test Pune, train Pune -> test
Hugging Face; see lab/imgdata.py: the cross-source ones are the honest generalisation tests); T2 = pothole severity (none / low / medium / severe, ordered),
reported with within-one-level accuracy and recall of urgent (medium or severe) potholes as well as accuracy and macro-F1.
Models, all on the SAME group-aware split (near-duplicate photos never straddle train/test):
  frozen features + logistic regression : ResNet18, MobileNetV3-small, EfficientNetV2-S, ConvNeXt-tiny, DINOv2 small/base, CLIP ViT-B/32, SigLIP-base
  zero-shot                             : CLIP, SigLIP (text prompts), vision-LLM (read from cache filled by gpu/local_llm.py)
  fine-tuned (several seeds)            : MobileNetV3-small, ResNet18, EfficientNetV2-S, ConvNeXt-tiny, ViT-B/16, Swin-T
  ordinal severity head (CORAL-style)   : ConvNeXt-tiny, compared with plain cross-entropy on T2
  ablations on T2                       : input size, loss type, augmentation on/off
  hybrid                                : best local model when confident, else vision-LLM (threshold chosen on validation)
Outputs: results_lab/image_suite.json + figures (accuracy with CI, gain vs baseline, loss curves, confusion, calibration, cost, hybrid, per-class F1).

Usage (from ml/):  python lab/image_suite.py [--smoke] [--seeds 3] [--epochs 20]
"""
import argparse
import hashlib
import json
import sys
import time
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
import torch  # noqa: E402
import torch.nn as nn  # noqa: E402
import torchvision  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import f1_score, log_loss  # noqa: E402
from torchvision import transforms as T  # noqa: E402

from lab import imgdata, plots  # noqa: E402
from lab.util import (OUT, RAW, SEED, Timer, cls_metrics, device, device_name, ece, errors_dump, hybrid_eval, log,  # noqa: E402
                      mean_std, ordinal_extras, save_json, seed_all)

import image_experiments as ie  # noqa: E402  (build_frame, load_pil, VLM mapping)

DEV = device()
BF16 = DEV == "cuda" and torch.cuda.is_bf16_supported()
NORM = T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
PROMPTS = {
    "T1_issue_type": ["a photo of a road with potholes or damaged tarmac", "a photo of overflowing garbage bins or garbage piled on a street",
                      "a photo of an ordinary street with no problem"],
    "T2_pothole_severity": ["a photo of a smooth road with no pothole", "a photo of a small shallow pothole", "a photo of a medium sized pothole",
                            "a photo of a large deep dangerous pothole"],
}


# ------------------------------------------------------------------ frozen features
def _tensor(x):
    """transformers 4.x returns a tensor from get_*_features; 5.x returns an output object. Accept both."""
    if torch.is_tensor(x):
        return x
    for k in ("image_embeds", "text_embeds", "pooler_output"):
        v = getattr(x, k, None)
        if v is not None:
            return v
    return x[0]


def _hf_extractor(mid: str):
    from transformers import AutoImageProcessor, AutoModel
    proc, model = AutoImageProcessor.from_pretrained(mid), AutoModel.from_pretrained(mid).to(DEV).eval()
    name = mid.lower()

    def feats(batch):
        x = proc(images=batch, return_tensors="pt")["pixel_values"].to(DEV)
        if "clip" in name or "siglip" in name:
            return _tensor(model.get_image_features(pixel_values=x))
        out = model(pixel_values=x)
        return out.pooler_output if getattr(out, "pooler_output", None) is not None else out.last_hidden_state[:, 0]
    return feats, model, proc


def _tv_extractor(arch: str, size: int):
    m = getattr(torchvision.models, arch)(weights="DEFAULT")
    if arch == "resnet18":
        m.fc = nn.Identity()
    elif arch in ("mobilenet_v3_small",):
        m.classifier = nn.Identity()
    elif arch == "efficientnet_v2_s":
        m.classifier = nn.Identity()
    elif arch == "convnext_tiny":
        m.classifier[2] = nn.Identity()
    m = m.to(DEV).eval()
    tf = T.Compose([T.Resize(int(size * 1.14)), T.CenterCrop(size), T.ToTensor(), NORM])
    return (lambda batch: m(torch.stack([tf(i) for i in batch]).to(DEV))), m


def extract(kind: str, imgs: list, size: int = 224, bs: int = 32) -> tuple[np.ndarray, float]:
    """Returns (features, milliseconds per image)."""
    if kind.startswith(("dinov2", "clip", "siglip")):
        mid = {"dinov2_small": "facebook/dinov2-small", "dinov2_base": "facebook/dinov2-base", "clip_vit_b32": "openai/clip-vit-base-patch32",
               "siglip_base": "google/siglip-base-patch16-224"}[kind]
        fn, _, _ = _hf_extractor(mid)
    else:
        fn, _ = _tv_extractor(kind, size)
    out = []
    t0 = time.time()
    with torch.no_grad():
        for i in range(0, len(imgs), bs):
            out.append(fn(imgs[i:i + bs]).float().cpu().numpy())
    if DEV == "cuda":
        torch.cuda.synchronize()
    return np.concatenate(out), 1000 * (time.time() - t0) / len(imgs)


def zero_shot_probs(kind: str, imgs: list, prompts: list[str], bs: int = 32) -> np.ndarray:
    from transformers import AutoModel, AutoProcessor
    mid = {"clip_vit_b32": "openai/clip-vit-base-patch32", "siglip_base": "google/siglip-base-patch16-224"}[kind]
    proc, model = AutoProcessor.from_pretrained(mid), AutoModel.from_pretrained(mid).to(DEV).eval()
    with torch.no_grad():
        ti = proc(text=prompts, padding="max_length" if "siglip" in kind else True, return_tensors="pt").to(DEV)
        t = _tensor(model.get_text_features(**ti))
        t = t / t.norm(dim=-1, keepdim=True)
        out = []
        for i in range(0, len(imgs), bs):
            v = _tensor(model.get_image_features(pixel_values=proc(images=imgs[i:i + bs], return_tensors="pt")["pixel_values"].to(DEV)))
            v = v / v.norm(dim=-1, keepdim=True)
            out.append(torch.softmax(100.0 * v @ t.T, -1).float().cpu().numpy())
    return np.concatenate(out)


def fit_lr(Xtr, ytr, Xva, yva):
    best = None
    for c in (0.05, 0.2, 1.0, 5.0, 20.0):
        m = LogisticRegression(C=c, max_iter=5000, class_weight="balanced").fit(Xtr, ytr)
        f1 = f1_score(yva, m.predict(Xva), average="macro")
        if best is None or f1 > best[0]:
            best = (f1, c, m)
    return best[2], best[1]


# ------------------------------------------------------------------ fine-tuning
def _replace_head(arch: str, m: nn.Module, n_out: int) -> nn.Module:
    if arch == "resnet18":
        m.fc = nn.Linear(m.fc.in_features, n_out)
    elif arch == "mobilenet_v3_small":
        m.classifier[3] = nn.Linear(m.classifier[3].in_features, n_out)
    elif arch == "efficientnet_v2_s":
        m.classifier[1] = nn.Linear(m.classifier[1].in_features, n_out)
    elif arch == "convnext_tiny":
        m.classifier[2] = nn.Linear(m.classifier[2].in_features, n_out)
    elif arch == "vit_b_16":
        m.heads.head = nn.Linear(m.heads.head.in_features, n_out)
    elif arch == "swin_t":
        m.head = nn.Linear(m.head.in_features, n_out)
    return m


def ordinal_to_probs(logits: np.ndarray) -> np.ndarray:
    """CORAL: logits[k] = P(y > k). Predicted class = number of thresholds with P(y > k) > 0.5 (the correct CORAL rule).
    The probabilities returned are approximate (used for calibration and the hybrid) and are forced to peak at that class:
    taking argmax of the naively derived class probabilities collapses to the extreme classes (seen on the first GPU run)."""
    s = np.minimum.accumulate(1 / (1 + np.exp(-logits)), axis=1)
    k = (s > 0.5).sum(1)
    p = _derive_probs(s)
    p[np.arange(len(p)), k] = p.max(1) + 1e-3
    return p / p.sum(1, keepdims=True)


def _derive_probs(s: np.ndarray) -> np.ndarray:
    p = np.concatenate([1 - s[:, :1], s[:, :-1] - s[:, 1:], s[:, -1:]], axis=1)
    p = np.clip(p, 1e-6, None)
    return p / p.sum(1, keepdims=True)


def finetune_img(arch, tr, ytr, va, yva, n_classes, epochs, lr, seed, loss_kind="ce", aug="strong", size=224, bs=32, collect=True):
    seed_all(seed)
    m = _replace_head(arch, getattr(torchvision.models, arch)(weights="DEFAULT"), n_classes - 1 if loss_kind == "ordinal" else n_classes).to(DEV)
    if aug == "strong":
        train_tf = T.Compose([T.RandomResizedCrop(size, scale=(0.6, 1.0)), T.RandomHorizontalFlip(), T.ColorJitter(0.25, 0.25, 0.25), T.ToTensor(), NORM])
    else:
        train_tf = T.Compose([T.Resize(int(size * 1.14)), T.CenterCrop(size), T.ToTensor(), NORM])
    ev = T.Compose([T.Resize(int(size * 1.14)), T.CenterCrop(size), T.ToTensor(), NORM])
    counts = np.bincount(ytr, minlength=n_classes).astype(float)
    cw = torch.tensor(counts.sum() / (n_classes * np.maximum(counts, 1)), dtype=torch.float32, device=DEV)
    ce = nn.CrossEntropyLoss(weight=cw if loss_kind == "wce" else None, label_smoothing=0.05 if loss_kind == "ce" else 0.0)
    head_names = ("fc.", "classifier.", "heads.", "head.")
    heads = [p for n, p in m.named_parameters() if n.startswith(head_names) and p.shape[0] in (n_classes, n_classes - 1)]
    rest = [p for p in m.parameters() if all(p is not h for h in heads)]
    opt = torch.optim.AdamW([{"params": rest, "lr": lr}, {"params": heads, "lr": lr * 5}], weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)

    def loss_fn(out, y):
        if loss_kind == "ordinal":
            tgt = (y.unsqueeze(1) > torch.arange(n_classes - 1, device=y.device).unsqueeze(0)).float()
            return nn.functional.binary_cross_entropy_with_logits(out, tgt)
        return ce(out, y)

    def probs(imgs):
        m.eval()
        res = []
        with torch.no_grad():
            for i in range(0, len(imgs), 64):
                x = torch.stack([ev(im) for im in imgs[i:i + 64]]).to(DEV)
                with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=BF16):
                    res.append(m(x).float().cpu().numpy())
        z = np.concatenate(res)
        return ordinal_to_probs(z) if loss_kind == "ordinal" else np.exp(z - z.max(1, keepdims=True)) / np.exp(z - z.max(1, keepdims=True)).sum(1, keepdims=True)

    hist = {"train_loss": [], "val_loss": [], "val_acc": [], "val_f1": []}
    best, state = -1.0, None
    t_train = time.time()
    for ep in range(epochs):
        m.train()
        idx = np.random.default_rng(seed * 100 + ep).permutation(len(tr))
        tot = 0.0
        for i in range(0, len(idx), bs):
            b = idx[i:i + bs]
            if len(b) < 2:
                continue
            x = torch.stack([train_tf(tr[j]) for j in b]).to(DEV)
            y = torch.tensor(ytr[b]).to(DEV)
            opt.zero_grad()
            with torch.autocast(device_type="cuda", dtype=torch.bfloat16, enabled=BF16):
                out = m(x)
            loss = loss_fn(out.float(), y)
            loss.backward()
            opt.step()
            tot += float(loss.item()) * len(b)
        sched.step()
        pv = probs(va)
        f1 = float(f1_score(yva, pv.argmax(1), average="macro"))
        hist["train_loss"].append(tot / len(idx))
        hist["val_loss"].append(float(log_loss(yva, pv, labels=range(n_classes))))
        hist["val_acc"].append(float((pv.argmax(1) == yva).mean()))
        hist["val_f1"].append(f1)
        if ep % 5 == 0 or ep == epochs - 1:
            log(f"    [{arch} {loss_kind} seed{seed}] epoch {ep + 1}/{epochs} train {hist['train_loss'][-1]:.3f} val {hist['val_loss'][-1]:.3f} acc {hist['val_acc'][-1]:.3f}")
        if f1 > best:
            best, state = f1, {k: v.detach().cpu().clone() for k, v in m.state_dict().items()}
    train_s = time.time() - t_train
    m.load_state_dict(state)
    return m, probs, hist, train_s


# ------------------------------------------------------------------ task runner
class Board:
    def __init__(self, classes, y, idx, ordinal=False):
        self.classes, self.y, self.idx, self.ordinal = classes, y, idx, ordinal
        self.R, self.P, self.hist = {}, {}, {}

    def add(self, name, family, pv, pt, ms, train_s=None, extra=None):
        yv, yt = self.y[self.idx["val"]], self.y[self.idx["test"]]
        e, bins = ece(pt, yt)
        self.R[name] = {"family": family, "val_macro_f1": round(float(f1_score(yv, pv.argmax(1), average="macro")), 4), "test": cls_metrics(yt, pt.argmax(1), self.classes),
                        "ms_per_image": round(float(ms), 2), "train_seconds": None if train_s is None else round(float(train_s), 1),
                        "ece": e, "calibration": bins} | (extra or {})
        tail = ""
        if self.ordinal:
            self.R[name]["ordinal"] = ordinal_extras(yt, pt.argmax(1))
            tail = f" | within-1 {self.R[name]['ordinal']['within_one_accuracy']:.3f} | urgent recall {self.R[name]['ordinal']['urgent_recall']:.3f}"
        self.P[name] = (pv, pt)
        t = self.R[name]["test"]
        log(f"  {name:42} test acc {t['accuracy']:.3f} | macro-F1 {t['macro_f1']:.3f} | macro-recall {t['macro_recall']:.3f} | class-MAE {t['mean_abs_class_error']:.2f}{tail}")


def run_task(tname, classes, df, imgs, a, vlm_cache, fs_cache=None):
    log(f"\n=========== {tname} ===========")
    is_t1 = tname.startswith("T1")
    col = "t1" if is_t1 else "sev"
    sub = df[df[col].notna()].copy()  # T2: only the source that has severity labels
    n_seeds = a.seeds if tname in ("T1_pooled", "T2_pothole_severity") else a.xseeds
    ids = {c: i for i, c in enumerate(classes)}
    y = sub[col].map(ids).to_numpy()
    sp = sub["split"].to_numpy()
    idx = {s: np.where(sp == s)[0] for s in ("train", "val", "test")}
    si = sub.index.to_numpy()
    sub_imgs = [imgs[i] for i in si]
    part = lambda k: [sub_imgs[i] for i in idx[k]]  # noqa: E731
    log({s: dict(zip(classes, np.bincount(y[i], minlength=len(classes)).tolist(), strict=True)) for s, i in idx.items()})
    B = Board(classes, y, idx, ordinal=not is_t1)
    ytr, yva, yte = y[idx["train"]], y[idx["val"]], y[idx["test"]]

    # frozen features + logistic regression
    log("\n-- frozen features + logistic regression --")
    kinds = ["resnet18", "mobilenet_v3_small"] if a.smoke else ["resnet18", "mobilenet_v3_small", "efficientnet_v2_s", "convnext_tiny",
                                                               "dinov2_small", "dinov2_base", "clip_vit_b32", "siglip_base"]
    label = {"resnet18": "ResNet18", "mobilenet_v3_small": "MobileNetV3-small", "efficientnet_v2_s": "EfficientNetV2-S", "convnext_tiny": "ConvNeXt-tiny",
             "dinov2_small": "DINOv2-small", "dinov2_base": "DINOv2-base", "clip_vit_b32": "CLIP ViT-B/32", "siglip_base": "SigLIP-base"}
    for k in kinds:
        try:
            X, ms = extract(k, sub_imgs)
            clf, c = fit_lr(X[idx["train"]], ytr, X[idx["val"]], yva)
            B.add(f"{label[k]} frozen + LR", "frozen", clf.predict_proba(X[idx["val"]]), clf.predict_proba(X[idx["test"]]), ms, extra={"C": c, "dim": int(X.shape[1])})
        except Exception as e:  # noqa: BLE001
            log(f"  {k} FAILED: {type(e).__name__}: {str(e)[:150]}")
            B.R.setdefault("_failed", {})[k] = f"{type(e).__name__}: {str(e)[:150]}"

    # zero-shot CLIP / SigLIP
    if not a.smoke:
        for k in ("clip_vit_b32", "siglip_base"):
            try:
                t0 = time.time()
                pv, pt = zero_shot_probs(k, part("val"), PROMPTS["T1_issue_type" if is_t1 else "T2_pothole_severity"]), zero_shot_probs(k, part("test"), PROMPTS["T1_issue_type" if is_t1 else "T2_pothole_severity"])
                B.add(f"{label[k]} zero-shot", "zeroshot", pv, pt, 1000 * (time.time() - t0) / (len(idx["val"]) + len(idx["test"])))
            except Exception as e:  # noqa: BLE001
                log(f"  {k} zero-shot FAILED: {type(e).__name__}: {str(e)[:150]}")
                B.R.setdefault("_failed", {})[f"{k}_zeroshot"] = f"{type(e).__name__}: {str(e)[:150]}"

    # fine-tuned
    log("\n-- fine-tuned --")
    archs = [("mobilenet_v3_small", 3e-4, "MobileNetV3-small")] if a.smoke else [
        ("mobilenet_v3_small", 3e-4, "MobileNetV3-small"), ("resnet18", 2e-4, "ResNet18"), ("efficientnet_v2_s", 2e-4, "EfficientNetV2-S"),
        ("convnext_tiny", 1e-4, "ConvNeXt-tiny"), ("vit_b_16", 5e-5, "ViT-B/16"), ("swin_t", 1e-4, "Swin-T")]
    if tname == "T2_pothole_severity":
        archs = archs + [("convnext_tiny:ordinal", 1e-4, "ConvNeXt-tiny ordinal")]
    for spec, lr, lab in archs:
        arch, _, kind = spec.partition(":")
        kind = kind or "ce"
        runs = []
        try:
            for s in range(n_seeds):
                m, probs, hist, tr_s = finetune_img(arch, part("train"), ytr, part("val"), yva, len(classes), a.epochs, lr, s, loss_kind=kind)
                t0 = time.time()
                pv, pt = probs(part("val")), probs(part("test"))
                runs.append({"pv": pv, "pt": pt, "hist": hist, "train_s": tr_s, "ms": 1000 * (time.time() - t0) / (len(idx["val"]) + len(idx["test"]))})
                del m
                if DEV == "cuda":
                    torch.cuda.empty_cache()
        except Exception as e:  # noqa: BLE001
            log(f"  {lab} FAILED: {type(e).__name__}: {str(e)[:200]}")
            B.R.setdefault("_failed", {})[lab] = f"{type(e).__name__}: {str(e)[:200]}"
            continue
        r0 = runs[0]
        acc = [float((r["pt"].argmax(1) == yte).mean()) for r in runs]
        f1s = [float(f1_score(yte, r["pt"].argmax(1), average="macro")) for r in runs]
        B.add(f"{lab} fine-tuned", "finetuned", r0["pv"], r0["pt"], r0["ms"], r0["train_s"], extra={"lr": lr, "epochs": a.epochs, "loss": kind,
                                                                                                    "seeds": {"test_acc": mean_std(acc), "test_macro_f1": mean_std(f1s)}})
        B.hist[lab] = r0["hist"]

    # vision-LLM from cache + hybrid
    paths = sub["path"].to_numpy()
    hashes = {p: hashlib.sha256((RAW / p).read_bytes()).hexdigest() for p in paths[np.concatenate([idx["val"], idx["test"]])]}
    ok = all(h in vlm_cache and not vlm_cache[h].get("error") for h in hashes.values())
    log(f"\n-- vision LLM (cache complete: {ok}) --")
    if ok:
        mp = ie.vlm_to_t1 if is_t1 else ie.vlm_to_t2
        vl = lambda split: np.array([ids[mp(vlm_cache[hashes[paths[i]]])] for i in idx[split]])  # noqa: E731
        vv, vt = vl("val"), vl("test")
        oh = lambda a_: np.eye(len(classes))[a_]  # noqa: E731
        lat = [vlm_cache[hashes[paths[i]]]["latency"] for i in idx["test"] if vlm_cache[hashes[paths[i]]].get("latency")]
        B.add("Vision LLM zero-shot", "llm", oh(vv), oh(vt), 1000 * float(np.mean(lat)) if lat else 0.0)
        cands = sorted((k for k, v in B.R.items() if isinstance(v, dict) and v["family"] in ("frozen", "finetuned")), key=lambda k: -B.R[k]["val_macro_f1"])[:3]
        for k in cands:
            pv, pt = B.P[k]
            h = hybrid_eval(pt, vt, yte, pv, vv, yva, classes)
            B.R[f"hybrid | {k}"] = {"family": "hybrid", "val_macro_f1": None, "test": h, "local": k,
                                   "ms_per_image": round(B.R[k]["ms_per_image"] + h["llm_call_rate"] * B.R["Vision LLM zero-shot"]["ms_per_image"], 2)}
            log(f"  hybrid | {k:36} acc {h['accuracy']:.3f} with {h['llm_call_rate']:.0%} LLM calls")
        B.llm = (vv, vt)

    # vision-LLM with a rubric and labelled example photos (few-shot): the zero-shot prompt never told it what none/low/medium/severe mean
    if not is_t1 and fs_cache:
        fs_ok = all(hashes[p_] in fs_cache and not fs_cache[hashes[p_]].get("error") for p_ in paths[np.concatenate([idx["val"], idx["test"]])])
        log(f"\n-- vision LLM few-shot (cache complete: {fs_ok}) --")
        if fs_ok:
            fv = np.array([ids.get(fs_cache[hashes[paths[i]]]["answer"], 0) for i in idx["val"]])
            ft = np.array([ids.get(fs_cache[hashes[paths[i]]]["answer"], 0) for i in idx["test"]])
            flat = [fs_cache[hashes[paths[i]]]["latency"] for i in idx["test"] if fs_cache[hashes[paths[i]]].get("latency")]
            ohf = lambda a_: np.eye(len(classes))[a_]  # noqa: E731
            B.add("Vision LLM few-shot", "llm", ohf(fv), ohf(ft), 1000 * float(np.mean(flat)) if flat else 0.0, extra={"note": "rubric + 2 labelled example photos per class"})

    # ablations (T2 only: the hardest task)
    abl = {}
    if tname == "T2_pothole_severity" and not a.smoke:
        log("\n-- ablations on T2 --")
        for size in (112, 168, 224, 320):
            try:
                X, _ = extract("resnet18", sub_imgs, size=size)
                clf, _ = fit_lr(X[idx["train"]], ytr, X[idx["val"]], yva)
                abl[f"input size {size}px (ResNet18 frozen + LR)"] = round(float((clf.predict(X[idx["test"]]) == yte).mean()), 4)
            except Exception as e:  # noqa: BLE001
                log(f"  size {size} FAILED: {e}")
        for kind, aug in (("ce", "strong"), ("wce", "strong"), ("ordinal", "strong"), ("ce", "none")):
            try:
                m, probs, _, _ = finetune_img("convnext_tiny", part("train"), ytr, part("val"), yva, len(classes), a.epochs, 1e-4, 0, loss_kind=kind, aug=aug)
                abl[f"ConvNeXt-tiny fine-tuned: loss={kind}, augmentation={aug}"] = round(float((probs(part("test")).argmax(1) == yte).mean()), 4)
                del m
            except Exception as e:  # noqa: BLE001
                log(f"  ablation {kind}/{aug} FAILED: {e}")
    return B, abl, sub


TAGS = {
    "T1_pooled": ("t1_pooled", "issue type, all sources mixed"),
    "T1_HF_to_Pune": ("t1_hf_to_pune", "issue type, trained on Hugging Face photos and tested on a different source (Pune)"),
    "T1_Pune_to_HF": ("t1_pune_to_hf", "issue type, trained on Pune photos and tested on a different source (Hugging Face)"),
    "T2_pothole_severity": ("t2", "pothole severity"),
}


def make_figs(tname: str, B: Board, abl: dict) -> list[str]:
    R = {k: v for k, v in B.R.items() if isinstance(v, dict) and "test" in v}
    tag, title = TAGS[tname]
    figs = []
    rows = [{"name": k, "value": R[k]["test"]["accuracy"], "lo": R[k]["test"]["accuracy_ci95"][0], "hi": R[k]["test"]["accuracy_ci95"][1], "family": R[k]["family"]} for k in R]
    base = "ResNet18 frozen + LR"
    figs.append(plots.bars_with_ci(rows, f"Images, {title}: test accuracy", f"img_{tag}_accuracy", baseline=base, xmin=0.3))
    if base in R:
        figs.append(plots.gain_chart([{"name": k, "value": R[k]["test"]["accuracy"]} for k in R], base, f"Images, {title}: gain or loss vs {base}", f"img_{tag}_gain"))
    figs.append(plots.grouped_bars({k: {"accuracy": R[k]["test"]["accuracy"], "macro-F1": R[k]["test"]["macro_f1"]} for k in R}, f"Images, {title}: accuracy vs macro-F1", f"img_{tag}_acc_vs_f1", ylim=(0, 1.02)))
    if B.hist:
        figs.append(plots.loss_curves(B.hist, f"Images, {title}: fine-tuning curves (seed 0)", f"img_{tag}_loss_curves"))
    best = sorted(R, key=lambda k: -R[k]["test"]["accuracy"])[:6]
    figs.append(plots.confusion_grid({k: R[k]["test"]["confusion"] for k in best}, B.classes, f"Images, {title}: confusion matrices (6 best)", f"img_{tag}_confusion"))
    figs.append(plots.grouped_bars({k: R[k]["test"]["per_class_f1"] for k in best}, f"Images, {title}: F1 per class (6 best)", f"img_{tag}_per_class_f1", ylabel="F1", ylim=(0, 1.02)))
    figs.append(plots.grouped_bars({k: R[k]["test"]["per_class_recall"] for k in best}, f"Images, {title}: recall per class (6 best)", f"img_{tag}_per_class_recall", ylabel="Recall", ylim=(0, 1.02)))
    figs.append(plots.grouped_bars({k: R[k]["test"]["per_class_precision"] for k in best}, f"Images, {title}: precision per class (6 best)", f"img_{tag}_per_class_precision", ylabel="Precision", ylim=(0, 1.02)))
    cal = {k: {"ece": R[k]["ece"], "bins": R[k]["calibration"]} for k in best[:5] if R[k].get("calibration")}
    if cal:
        figs.append(plots.calibration_plot(cal, f"Images, {title}: calibration (closer to the diagonal = better)", f"img_{tag}_calibration"))
    figs.append(plots.pareto([{"name": k, "x": max(R[k]["ms_per_image"], 0.05), "y": R[k]["test"]["accuracy"], "family": R[k]["family"]} for k in R],
                             f"Images, {title}: accuracy vs cost per image", f"img_{tag}_cost_vs_accuracy", xlabel="Milliseconds per image (log scale)"))
    sw = {R[k]["local"]: {"points": R[k]["test"]["sweep"], "local": R[R[k]["local"]]["test"]["accuracy"], "llm": R["Vision LLM zero-shot"]["test"]["accuracy"]} for k in R if k.startswith("hybrid | ")}
    if sw:
        figs.append(plots.hybrid_sweep(sw, f"Images, {title}: accuracy vs share of photos sent to the vision LLM", f"img_{tag}_hybrid"))
    if abl:
        figs.append(plots.bars_with_ci([{"name": k, "value": v, "family": "finetuned" if "ConvNeXt" in k else "frozen"} for k, v in abl.items()],
                                       "Ablations on pothole severity (test accuracy, single run)", "img_t2_ablations", xmin=0.3))
    if tag == "t2":
        figs.append(plots.bars_with_ci([{"name": k, "value": R[k]["ordinal"]["urgent_recall"], "family": R[k]["family"]} for k in R if "ordinal" in R[k]],
                                       "Pothole severity: recall of urgent potholes (medium or severe), the miss that costs most", "img_t2_urgent_recall", xlabel="Recall of urgent potholes", xmin=0))
        figs.append(plots.bars_with_ci([{"name": k, "value": R[k]["ordinal"]["within_one_accuracy"], "family": R[k]["family"]} for k in R if "ordinal" in R[k]],
                                       "Pothole severity: right or off by one level", "img_t2_within_one", xlabel="Within-one-level accuracy", xmin=0.3))
        ordk = {k: R[k]["test"]["mean_abs_class_error"] for k in R}
        figs.append(plots.bars_with_ci([{"name": k, "value": 1 - v / 3, "family": R[k]["family"]} for k, v in ordk.items()],
                                       "Pothole severity: ordinal score (1 - mean class error / 3; higher = fewer big mistakes)", "img_t2_ordinal_score", xlabel="Ordinal score"))
    return figs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=20)
    ap.add_argument("--xseeds", type=int, default=1, help="seeds for the cross-source protocols (1 keeps the run short)")
    ap.add_argument("--only", nargs="*", default=None, help="run only these tasks, e.g. T1_pooled T2_pothole_severity")
    ap.add_argument("--vlm-cache", default=str(OUT / "vlm_image_cache.json"))
    ap.add_argument("--fewshot-cache", default=str(OUT / "vlm_severity_fewshot_cache.json"))
    a = ap.parse_args()
    if a.smoke:
        a.seeds, a.epochs = 1, 1
    seed_all()
    df = imgdata.build_multi()
    if a.smoke:  # tiny subset that keeps every source, class and split
        df = df.groupby(["source", "t1", "sev", "split"], dropna=False, group_keys=False).head(4).reset_index(drop=True)
    frames = imgdata.protocols(df)
    frames["T2_pothole_severity"] = df
    log(f"image suite on {device_name()} | {imgdata.summary(df)}")
    imgs = [ie.load_pil(p, short=256) for p in df["path"]]
    vc = Path(a.vlm_cache)
    vlm_cache = json.loads(vc.read_text(encoding="utf-8")) if vc.exists() else {}
    fc = Path(a.fewshot_cache)
    fs_cache = json.loads(fc.read_text(encoding="utf-8")) if fc.exists() else {}
    out = {"meta": {"device": device_name(), "seeds": a.seeds, "cross_source_seeds": a.xseeds, "epochs": a.epochs, "n_images": len(df), "data_summary": imgdata.summary(df),
                    "data": "Hugging Face pothole (MIT) + garbage-bin (CC BY 4.0) photos, plus a sample of the Pune civic-issues dataset (CC BY 4.0, Mendeley Data); none is verified as Bengaluru"},
           "tasks": {}}
    for tname, classes in (("T1_pooled", ie.T1_CLASSES), ("T1_HF_to_Pune", ie.T1_CLASSES), ("T1_Pune_to_HF", ie.T1_CLASSES), ("T2_pothole_severity", ie.T2_CLASSES)):
        if tname not in frames or (a.only and tname not in a.only):
            continue
        B, abl, sub = run_task(tname, classes, frames[tname], imgs, a, vlm_cache, fs_cache)
        figs = make_figs(tname, B, abl)
        best = max((k for k, v in B.R.items() if isinstance(v, dict) and v["family"] in ("frozen", "finetuned", "zeroshot")), key=lambda k: B.R[k]["test"]["accuracy"])
        pt = B.P[best][1]
        te_idx = np.where(sub["split"].to_numpy() == "test")[0]
        errors_dump(f"img_{tname}_best_model", sub["path"].to_numpy()[te_idx], B.y[te_idx], pt.argmax(1), classes)
        out["tasks"][tname] = {"classes": classes, "results": B.R, "histories": B.hist, "ablations": abl, "figures": figs, "best_local_model": best}
        save_json("image_suite.json", out)
    log(f"\nwrote {OUT / 'image_suite.json'}")


if __name__ == "__main__":
    main()
