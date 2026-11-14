"""Shared helpers for the lab suites: paths, seeds, metrics, bootstrap CIs, calibration, JSON IO.

Importing this module sets CIVIC_RESULTS_DIR (default results_lab) BEFORE ml/common.py is imported anywhere,
so every suite writes to ml/<CIVIC_RESULTS_DIR>/ and never mixes with the CPU/Groq results.
"""
import json
import os
import random
import sys
import time
from pathlib import Path

os.environ.setdefault("CIVIC_RESULTS_DIR", "results_lab")

import numpy as np  # noqa: E402
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_recall_fscore_support  # noqa: E402

ML = Path(__file__).resolve().parents[1]
ROOT = ML.parent
RAW = ROOT / "data" / "raw"
OUT = ML / os.environ["CIVIC_RESULTS_DIR"]
FIGS = OUT / "figs"
FIGS.mkdir(parents=True, exist_ok=True)
SEED = 42
for p in (str(ML), str(ROOT / "backend")):
    if p not in sys.path:
        sys.path.insert(0, p)


def log(*a) -> None:
    print(*a, flush=True)


def seed_all(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


def device() -> str:
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def device_name() -> str:
    try:
        import torch
        return torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def save_json(name: str, obj) -> Path:
    p = OUT / name
    p.write_text(json.dumps(obj, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)), encoding="utf-8")
    return p


def load_json(name: str, default=None):
    p = OUT / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def boot_ci(y, pred, fn=accuracy_score, n: int = 1000, seed: int = SEED) -> list[float]:
    y, pred = np.asarray(y), np.asarray(pred)
    rng = np.random.default_rng(seed)
    vals = [fn(y[i], pred[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return [round(float(np.percentile(vals, 2.5)), 4), round(float(np.percentile(vals, 97.5)), 4)]


def cls_metrics(y, pred, names: list[str]) -> dict:
    """Accuracy with bootstrap CI, macro-F1, per-class F1 and confusion matrix. `names` index = label id."""
    y, pred = np.asarray(y), np.asarray(pred)
    labels = list(range(len(names)))
    prec, rec, _, _ = precision_recall_fscore_support(y, pred, labels=labels, zero_division=0)
    return {
        "n": int(len(y)), "accuracy": round(float(accuracy_score(y, pred)), 4), "accuracy_ci95": boot_ci(y, pred),
        "macro_f1": round(float(f1_score(y, pred, average="macro", labels=labels, zero_division=0)), 4),
        "per_class_f1": {c: round(float(f), 4) for c, f in zip(names, f1_score(y, pred, average=None, labels=labels, zero_division=0), strict=True)},
        "per_class_precision": {c: round(float(v), 4) for c, v in zip(names, prec, strict=True)},
        "per_class_recall": {c: round(float(v), 4) for c, v in zip(names, rec, strict=True)},
        "macro_precision": round(float(np.mean(prec)), 4), "macro_recall": round(float(np.mean(rec)), 4),
        "confusion": confusion_matrix(y, pred, labels=labels).tolist(),
        "mean_abs_class_error": round(float(np.mean(np.abs(y - pred))), 4),
    }


def ece(probs: np.ndarray, y: np.ndarray, bins: int = 10) -> tuple[float, list[dict]]:
    """Expected calibration error + reliability-diagram bins for the top-class confidence."""
    conf, pred = probs.max(1), probs.argmax(1)
    ok = (pred == np.asarray(y)).astype(float)
    edges = np.linspace(0, 1, bins + 1)
    total, rows = 0.0, []
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        m = (conf > lo) & (conf <= hi) if lo > 0 else (conf >= lo) & (conf <= hi)
        if m.sum():
            gap = abs(ok[m].mean() - conf[m].mean())
            total += gap * m.sum() / len(y)
            rows.append({"lo": float(lo), "hi": float(hi), "n": int(m.sum()), "conf": round(float(conf[m].mean()), 4), "acc": round(float(ok[m].mean()), 4)})
    return round(float(total), 4), rows


def softmax(z: np.ndarray) -> np.ndarray:
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def pick_tau(conf_va, local_va, llm_va, y_va, lo: float = 0.3) -> float:
    """Confidence threshold chosen on VALIDATION: best macro-F1, ties -> fewest LLM calls."""
    best = None
    for tau in np.round(np.arange(lo, 1.001, 0.025), 3):
        use = conf_va >= tau
        f1 = f1_score(y_va, np.where(use, local_va, llm_va), average="macro", zero_division=0)
        key = (round(float(f1), 3), -(1 - use.mean()))
        if best is None or key > best[0]:
            best = (key, float(tau))
    return best[1]


def hybrid_eval(p_te, llm_te, y_te, p_va, llm_va, y_va, names: list[str]) -> dict:
    tau = pick_tau(p_va.max(1), p_va.argmax(1), llm_va, y_va)
    use = p_te.max(1) >= tau
    res = cls_metrics(y_te, np.where(use, p_te.argmax(1), llm_te), names) | {"tau_chosen_on_val": tau, "llm_call_rate": round(float(1 - use.mean()), 3)}
    res["sweep"] = [{"tau": float(t), "llm_call_rate": round(float(1 - (p_te.max(1) >= t).mean()), 3),
                     "accuracy": round(float(accuracy_score(y_te, np.where(p_te.max(1) >= t, p_te.argmax(1), llm_te))), 4)}
                    for t in np.round(np.arange(0.3, 1.001, 0.05), 2)]
    return res


class Timer:
    def __enter__(self):
        self.t0 = time.time()
        return self

    def __exit__(self, *a):
        self.s = time.time() - self.t0


def mean_std(vals) -> dict:
    v = np.asarray(vals, dtype=float)
    return {"mean": round(float(v.mean()), 4), "std": round(float(v.std(ddof=1)) if len(v) > 1 else 0.0, 4), "n": int(len(v))}


def errors_dump(name: str, texts_or_paths, y, pred, names: list[str], limit: int = 40) -> None:
    """Write the first `limit` misclassified items so a human can review them (labels may be wrong, items ambiguous)."""
    rows = [{"item": str(t)[:300], "true": names[int(a)], "pred": names[int(b)]}
            for t, a, b in zip(texts_or_paths, y, pred, strict=True) if int(a) != int(b)]
    d = OUT / "errors"
    d.mkdir(exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps(rows[:limit], indent=1, ensure_ascii=False), encoding="utf-8")


def ordinal_extras(y, pred, urgent_from: int = 2) -> dict:
    """For ordered labels (none < low < medium < severe): triage-friendly numbers.
    within_one = prediction off by at most one level; urgent = the class at or above `urgent_from` (medium and severe),
    scored as a two-way problem where RECALL is what matters (a missed dangerous pothole costs more than a false alarm)."""
    y, pred = np.asarray(y), np.asarray(pred)
    yu, pu = y >= urgent_from, pred >= urgent_from
    tp = int((yu & pu).sum())
    prec = tp / max(1, int(pu.sum()))
    rec = tp / max(1, int(yu.sum()))
    top = int(y.max())
    return {"within_one_accuracy": round(float((np.abs(y - pred) <= 1).mean()), 4), "urgent_precision": round(prec, 4), "urgent_recall": round(rec, 4),
            "urgent_f1": round(2 * prec * rec / (prec + rec), 4) if prec + rec else 0.0,
            "top_class_recall": round(float(((pred == top) & (y == top)).sum() / max(1, int((y == top).sum()))), 4)}
