"""Helpers shared by gpu/text_advanced.py, gpu/image_advanced.py and gpu/resolution_advanced.py.

Everything here is additive: it only wraps the metric functions of text_experiments.py / image_experiments.py (so every new row uses
the SAME accuracy, bootstrap CI, macro-F1, per-class F1 and confusion code as the old rows) and adds ECE, early stopping and
multi-seed aggregation. Nothing in the existing results, labels, seeds, prompt or split is touched.
"""
import json
import sys
import traceback
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # ml/

SEEDS = (42, 43, 44)
STD_NOTE = "std = sample standard deviation (ddof=1) over the 3 seeds 42/43/44"


def ece(probs, y, bins: int = 15, pred=None) -> float:
    """Expected calibration error on the confidence of the predicted class (equal-width bins).
    `pred` overrides argmax (used by the ordinal model, whose class comes from the CORAL threshold rule)."""
    probs, y = np.asarray(probs, dtype=float), np.asarray(y)
    pred = probs.argmax(1) if pred is None else np.asarray(pred)
    conf = probs[np.arange(len(y)), pred]
    edges, total = np.linspace(0, 1, bins + 1), 0.0
    for lo, hi in zip(edges[:-1], edges[1:], strict=True):
        m = (conf > lo) & (conf <= hi) if lo > 0 else (conf >= lo) & (conf <= hi)
        if m.any():
            total += m.mean() * abs((pred[m] == y[m]).mean() - conf[m].mean())
    return float(total)


def nll(probs, y) -> float:
    probs = np.clip(np.asarray(probs, dtype=float), 1e-12, 1)
    return float(-np.log(probs[np.arange(len(y)), np.asarray(y)]).mean())


def run_metrics(metric_fn, y, probs, pred=None) -> dict:
    """metric_fn(y, pred) is the experiment script's own metrics(); ECE/NLL are added on top."""
    probs = np.asarray(probs, dtype=float)
    pred = probs.argmax(1) if pred is None else np.asarray(pred)
    return metric_fn(y, pred) | {"ece": round(ece(probs, y, pred=pred), 4), "nll": round(nll(probs, y), 4)}


def _sd(v) -> float:
    return float(np.std(v, ddof=1)) if len(v) > 1 else 0.0


def agg_metric(ms: list[dict]) -> dict:
    """Aggregate per-seed metric dicts: mean/std of accuracy, macro-F1, ECE; mean per-class F1; confusion summed over seeds."""
    acc, f1, e = [m["accuracy"] for m in ms], [m["macro_f1"] for m in ms], [m["ece"] for m in ms]
    out = {"n": ms[0]["n"], "n_seeds": len(ms),
           "accuracy_mean": round(float(np.mean(acc)), 4), "accuracy_std": round(_sd(acc), 4),
           "macro_f1_mean": round(float(np.mean(f1)), 4), "macro_f1_std": round(_sd(f1), 4),
           "ece_mean": round(float(np.mean(e)), 4), "ece_std": round(_sd(e), 4),
           "accuracy_ci95_mean_of_seeds": [round(float(np.mean([m["accuracy_ci95"][0] for m in ms])), 4),
                                            round(float(np.mean([m["accuracy_ci95"][1] for m in ms])), 4)],
           "per_class_f1_mean": {c: round(float(np.mean([m["per_class_f1"][c] for m in ms])), 4) for c in ms[0]["per_class_f1"]},
           "confusion_sum_over_seeds": np.sum([m["confusion"] for m in ms], axis=0).tolist()}
    for extra in ("ordinal_mae",):
        if extra in ms[0]:
            vals = [m[extra] for m in ms]
            out[extra + "_mean"], out[extra + "_std"] = round(float(np.mean(vals)), 4), round(_sd(vals), 4)
    return out


class EarlyStopper:
    """Stops when the validation score has not improved for `patience` epochs; keeps the best weights (on CPU)."""

    def __init__(self, patience: int):
        self.patience, self.best, self.best_epoch, self.state, self.bad = patience, -1.0, 0, None, 0

    def step(self, score: float, epoch: int, model) -> bool:
        if score > self.best:
            self.best, self.best_epoch, self.bad = float(score), epoch, 0
            self.state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            self.bad += 1
        return self.bad >= self.patience

    def restore(self, model) -> None:
        model.load_state_dict(self.state)


def err_record(e: Exception) -> dict:
    return {"status": "error", "error": f"{type(e).__name__}: {str(e)[:400]}", "traceback_tail": traceback.format_exc()[-600:]}


def load_results(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_results(path: Path, res: dict) -> None:
    path.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
