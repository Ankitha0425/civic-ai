"""LightGBM and CatBoost on the NYC 311 resolution-time task: same data, same TIME split, same features and targets as resolution_experiments.py.

Targets: days-to-close (regression on log1p hours, reported as MAE / median abs. error in days and R2 on log hours) and the >7-day SLA breach.
Training rules: max 3000 trees with early stopping (patience 100) on VALIDATION (Sep-Oct), config picked on validation with seed 42, then
seeds 42/43/44 are run with that config (mean and std reported). The reference rows (global median, per-category median, sklearn
HistGradientBoosting) are refit here with the existing code so ECE/Brier are available for them too; they are checked against the existing
resolution_results.json (and the existing file is never modified).

CAVEAT: NYC 311 is real data but NOT Bengaluru; this validates the method only.

Usage (from ml/):  CIVIC_RESULTS_DIR=results_gpu python gpu/resolution_advanced.py [--smoke]
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("CIVIC_RESULTS_DIR", "results_gpu")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    accuracy_score, brier_score_loss, confusion_matrix, f1_score, mean_absolute_error, median_absolute_error, r2_score, roc_auc_score)
from sklearn.preprocessing import OrdinalEncoder  # noqa: E402

import warnings  # noqa: E402

warnings.filterwarnings("ignore", message="The argument 'eval_set' is deprecated")
import resolution_experiments as rx  # noqa: E402
from adv_common import SEEDS, STD_NOTE, _sd, ece, err_record, save_results  # noqa: E402
from common import OUT, SEED, seed_everything  # noqa: E402

CAT_COLS, NUM_COLS = ["category", "descriptor", "borough"], ["hour", "dow", "month"]
CAVEAT = "NYC 311 2024 is real data but not Bengaluru: validates the method only."
MAX_TREES, PATIENCE = 3000, 100


def reg_metrics(pred_log, d):  # identical to resolution_experiments.main()
    pred_h = np.expm1(pred_log)
    return {"mae_days": round(float(mean_absolute_error(d["hours"], pred_h) / 24), 3),
            "median_abs_error_days": round(float(median_absolute_error(d["hours"], pred_h) / 24), 3),
            "r2_log_hours": round(float(r2_score(np.log1p(d["hours"]), pred_log)), 4)}


def sla_metrics(y, p, seed=SEED):
    y, p = np.asarray(y), np.asarray(p)
    pred = (p >= 0.5).astype(int)
    rng = np.random.default_rng(seed)
    boots = [accuracy_score(y[i], pred[i]) for i in (rng.integers(0, len(y), len(y)) for _ in range(1000))]
    return {"n": int(len(y)), "auc": round(float(roc_auc_score(y, p)), 4), "brier": round(float(brier_score_loss(y, p)), 4),
            "ece": round(ece(np.c_[1 - p, p], y), 4), "accuracy_at_0.5": round(float(accuracy_score(y, pred)), 4),
            "accuracy_ci95": [round(float(np.percentile(boots, 2.5)), 4), round(float(np.percentile(boots, 97.5)), 4)],
            "macro_f1_at_0.5": round(float(f1_score(y, pred, average="macro")), 4),
            "per_class_f1": {c: round(float(f), 4) for c, f in zip(["within_sla", "breach"], f1_score(y, pred, average=None, labels=[0, 1]), strict=True)},
            "confusion": confusion_matrix(y, pred, labels=[0, 1]).tolist()}


def agg(ms: list[dict]) -> dict:
    out = {"n_seeds": len(ms)}
    for k in ms[0]:
        if isinstance(ms[0][k], (int, float)) and k != "n":
            v = [m[k] for m in ms]
            out[k + "_mean"], out[k + "_std"] = round(float(np.mean(v)), 4), round(_sd(v), 4)
    out["confusion_sum_over_seeds"] = np.sum([m["confusion"] for m in ms], axis=0).tolist() if "confusion" in ms[0] else None
    if "per_class_f1" in ms[0]:
        out["per_class_f1_mean"] = {c: round(float(np.mean([m["per_class_f1"][c] for m in ms])), 4) for c in ms[0]["per_class_f1"]}
    if out["confusion_sum_over_seeds"] is None:
        del out["confusion_sum_over_seeds"]
    return out


def thin(xs, step=5):
    return [round(float(x), 5) for x in xs[::step]]


def fit_lgbm(kind, params, seed, Xtr, ytr, Xva, yva, max_trees):
    import lightgbm as lgb
    common = dict(n_estimators=max_trees, learning_rate=params["lr"], num_leaves=params["leaves"], subsample=0.8, subsample_freq=1,
                  colsample_bytree=0.8, random_state=seed, verbose=-1, n_jobs=-1)
    m = lgb.LGBMRegressor(**common) if kind == "reg" else lgb.LGBMClassifier(**common)
    metric = "l1" if kind == "reg" else "binary_logloss"
    m.fit(Xtr, ytr, eval_set=[(Xtr, ytr), (Xva, yva)], eval_metric=metric, categorical_feature=[0, 1, 2],
          callbacks=[lgb.early_stopping(PATIENCE, verbose=False), lgb.log_evaluation(0)])
    ev = m.evals_result_
    key = metric
    return m, {"best_iteration": int(m.best_iteration_ or len(ev["valid_1"][key])), "train_curve": thin(ev["training"][key]),
               "val_curve": thin(ev["valid_1"][key]), "curve_metric": key, "curve_step": 5}


def fit_cat(kind, params, seed, Xtr, ytr, Xva, yva, max_trees):
    from catboost import CatBoostClassifier, CatBoostRegressor
    common = dict(iterations=max_trees, learning_rate=params["lr"], depth=params["depth"], random_seed=seed, verbose=0,
                  cat_features=[0, 1, 2], early_stopping_rounds=PATIENCE, use_best_model=True, thread_count=-1)
    if kind == "reg":
        m = CatBoostRegressor(loss_function="RMSE", eval_metric="MAE", **common)
        key = "MAE"
    else:
        m = CatBoostClassifier(loss_function="Logloss", eval_metric="Logloss", **common)
        key = "Logloss"
    cols = CAT_COLS + NUM_COLS
    df = lambda X: pd.DataFrame(X, columns=cols).astype({c: int for c in CAT_COLS})  # noqa: E731
    m.fit(df(Xtr), ytr, eval_set=(df(Xva), yva))
    ev = m.get_evals_result()
    return (m, df), {"best_iteration": int(m.get_best_iteration()), "train_curve": thin(ev["learn"][key]),
                     "val_curve": thin(ev["validation"][key]), "curve_metric": key, "curve_step": 5}


def predict_timed(model, X, kind, is_cat):
    t0 = time.time()
    if is_cat:
        m, df = model
        out = m.predict(df(X)) if kind == "reg" else m.predict_proba(df(X))[:, 1]
    else:
        out = model.predict(X) if kind == "reg" else model.predict_proba(X)[:, 1]
    return np.asarray(out, dtype=float), 1000 * (time.time() - t0) / len(X)


def run_family(name, fit, grid, is_cat, data, smoke):
    """Pick the config on validation with seed 42, then run seeds 42/43/44 with it."""
    Xtr, Xva, Xte, ytr_log, yva_log, test, val, ysla = data
    max_trees = 60 if smoke else MAX_TREES
    out = {}
    for kind in ("reg", "sla"):
        ytr, yva = (ytr_log, yva_log) if kind == "reg" else (ysla["train"], ysla["val"])
        best = None
        for params in grid:
            t0 = time.time()
            m, info = fit(kind, params, SEEDS[0], Xtr, ytr, Xva, yva, max_trees)
            pv, _ = predict_timed(m, Xva, kind, is_cat)
            score = -mean_absolute_error(yva, pv) if kind == "reg" else roc_auc_score(yva, pv)  # higher is better
            print(f"    {name}/{kind} {params} val {'-MAE' if kind == 'reg' else 'AUC'} {score:.4f} best_iter {info['best_iteration']} ({time.time() - t0:.0f}s)", flush=True)
            if best is None or score > best[0]:
                best = (score, params)
        runs = []
        for s in (SEEDS[:1] if smoke else SEEDS):
            t0 = time.time()
            m, info = fit(kind, best[1], s, Xtr, ytr, Xva, yva, max_trees)
            train_s = time.time() - t0
            pv, _ = predict_timed(m, Xva, kind, is_cat)
            pt, ms = predict_timed(m, Xte, kind, is_cat)
            test_m = reg_metrics(pt, test) if kind == "reg" else sla_metrics(ysla["test"], pt)
            val_m = {"val_mae_log_hours": round(float(mean_absolute_error(yva, pv)), 4)} if kind == "reg" else {"val_auc": round(float(roc_auc_score(yva, pv)), 4)}
            runs.append({"seed": s, "train_seconds": round(train_s, 1), "ms_per_item": round(ms, 4), **info, **val_m, "test": test_m})
            print(f"    {name}/{kind} seed {s}: test {({k: v for k, v in test_m.items() if not isinstance(v, (list, dict))})}", flush=True)
        out[kind] = {"config": best[1], "runs": runs, "aggregate": agg([r["test"] for r in runs]) |
                     {"train_seconds_mean": round(float(np.mean([r["train_seconds"] for r in runs])), 1),
                      "best_iteration_mean": round(float(np.mean([r["best_iteration"] for r in runs])), 1)}}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    a = ap.parse_args()
    seed_everything()
    df = rx.prep(pd.read_csv(rx.CACHE))
    train, val, test = df[df.month <= 8], df[df.month.isin([9, 10])], df[df.month >= 11]
    if a.smoke:
        train, val, test = train.sample(2000, random_state=0), val.sample(500, random_state=0), test.sample(500, random_state=0)
    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1).fit(train[CAT_COLS])

    def X(d):
        return np.hstack([enc.transform(d[CAT_COLS]), d[NUM_COLS].to_numpy()])

    ytr, yva, yte = (np.log1p(d["hours"]).to_numpy() for d in (train, val, test))
    lab = lambda d: (d["hours"] > rx.SLA_DAYS * 24).astype(int).to_numpy()  # noqa: E731
    ysla = {"train": lab(train), "val": lab(val), "test": lab(test)}
    print(f"{len(df)} usable | train {len(train)} val {len(val)} test {len(test)} | SLA test rate {ysla['test'].mean():.3f}", flush=True)
    Xtr, Xva, Xte = X(train), X(val), X(test)

    res = {"meta": {"data": "NYC 311 2024 (real)", "caveat": CAVEAT, "split": "time: train Jan-Aug, val Sep-Oct, test Nov-Dec", "sla_days": rx.SLA_DAYS,
                    "n_train": int(len(train)), "n_val": int(len(val)), "n_test": int(len(test)), "seeds": list(SEEDS), "max_trees": MAX_TREES,
                    "early_stopping": f"{PATIENCE} rounds on validation (regression: MAE of log1p hours; SLA: logloss); config picked on validation (regression: MAE, SLA: AUC) with seed 42",
                    "std": STD_NOTE, "smoke": a.smoke, "libs": {}}}
    import catboost
    import lightgbm
    res["meta"]["libs"] = {"lightgbm": lightgbm.__version__, "catboost": catboost.__version__}

    # ---- reference rows, refit with the existing code so ECE/Brier exist for them as well
    ref = {}
    ref["baseline_global_median"] = {"regression": reg_metrics(np.full(len(test), np.median(ytr)), test)}
    med = train.groupby("category")["hours"].apply(lambda s: np.log1p(s).median())
    ref["baseline_category_median"] = {"regression": reg_metrics(test["category"].map(med).fillna(np.median(ytr)).to_numpy(), test)}
    cat_mask = [True] * len(CAT_COLS) + [False] * len(NUM_COLS)
    best = None
    t0 = time.time()
    for lr in (0.05, 0.1):
        for leaf in (15, 31):
            m = HistGradientBoostingRegressor(learning_rate=lr, max_leaf_nodes=leaf, max_iter=400, early_stopping=True, validation_fraction=0.15,
                                              categorical_features=cat_mask, random_state=SEED).fit(Xtr, ytr)
            mae = mean_absolute_error(yva, m.predict(Xva))
            if best is None or mae < best[0]:
                best = (mae, m)
    hgb_reg_s = time.time() - t0
    t1 = time.time()
    clf = HistGradientBoostingClassifier(learning_rate=0.1, max_leaf_nodes=31, max_iter=300, early_stopping=True, categorical_features=cat_mask,
                                         random_state=SEED).fit(Xtr, ysla["train"])
    hgb_clf_s = time.time() - t1
    p_hgb = clf.predict_proba(Xte)[:, 1]
    base_rate = float(ysla["train"].mean())
    cat_rate = train.assign(b=ysla["train"]).groupby("category")["b"].mean()
    p_cat = test["category"].map(cat_rate).fillna(base_rate).to_numpy()
    ref["sklearn_hist_gradient_boosting"] = {"regression": reg_metrics(best[1].predict(Xte), test), "sla": sla_metrics(ysla["test"], p_hgb),
                                             "train_seconds": round(hgb_reg_s + hgb_clf_s, 1)}
    ref["baseline_category_median"]["sla"] = sla_metrics(ysla["test"], p_cat)
    res["reference_rows_refit"] = ref
    old = OUT / "resolution_results.json"
    if old.exists() and not a.smoke:
        o = json.loads(old.read_text())
        res["reference_check_vs_existing_results"] = {
            "existing_gbm_mae_days": o["gbm_regressor"]["mae_days"], "refit_gbm_mae_days": ref["sklearn_hist_gradient_boosting"]["regression"]["mae_days"],
            "existing_auc_gbm": o["sla_breach"]["auc_gbm"], "refit_auc_gbm": ref["sklearn_hist_gradient_boosting"]["sla"]["auc"],
            "existing_auc_category_baseline": o["sla_breach"]["auc_category_rate_baseline"], "refit_auc_category_baseline": ref["baseline_category_median"]["sla"]["auc"]}
        print("reference check", res["reference_check_vs_existing_results"], flush=True)

    data = (Xtr, Xva, Xte, ytr, yva, test, val, ysla)
    grids = {"lightgbm": ([{"lr": lr, "leaves": lv} for lr in (0.05, 0.1) for lv in (15, 31)], False, fit_lgbm),
             "catboost": ([{"lr": lr, "depth": d} for lr in (0.05, 0.1) for d in (6, 8)], True, fit_cat)}
    res["models"] = {}
    for name, (grid, is_cat, fit) in grids.items():
        print(f"== {name}", flush=True)
        t0 = time.time()
        try:
            res["models"][name] = {"status": "ok", **run_family(name, fit, grid[:1] if a.smoke else grid, is_cat, data, a.smoke),
                                   "wall_seconds": round(time.time() - t0, 1)}
        except Exception as e:  # noqa: BLE001
            print(f"  {name} FAILED: {type(e).__name__}: {str(e)[:300]}", flush=True)
            res["models"][name] = err_record(e)
        save_results(OUT / "resolution_advanced_results.json", res)
    print("wrote", OUT / "resolution_advanced_results.json", flush=True)


if __name__ == "__main__":
    main()
