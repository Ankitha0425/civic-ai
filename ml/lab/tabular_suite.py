"""TABULAR SUITE: three experiments with classic ML, boosting and survival models.

A. NYC 311 resolution time (REAL, but New York): days-to-close regression, 7-day deadline-miss classification, survival analysis.
B. BENGALURU weekly complaint forecasting (REAL: 610k BBMP grievances 2020-2025, ml/data/bengaluru_grievances_slim.csv.gz):
   predict next-week and 4-week-ahead complaint counts per ward and category; hotspot hit-rate for officers.
C. BENGALURU rejection prediction (REAL): which complaints end as rejected / "non relevant" (known when the complaint arrives).

Every model family is compared on a time-ordered split (train past -> validate -> test future), with loss curves, learning curves,
feature importance, calibration and gain-vs-baseline graphs. The BBMP data has no text, photos, coordinates or closing dates.

Usage (from ml/):  python lab/tabular_suite.py [--smoke] [--only nyc|forecast|reject]
"""
import argparse
import sys
import time
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
warnings.filterwarnings("ignore")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor, RandomForestRegressor  # noqa: E402
from sklearn.linear_model import LinearRegression, LogisticRegression, PoissonRegressor, Ridge  # noqa: E402
from sklearn.metrics import (average_precision_score, brier_score_loss, mean_absolute_error, mean_poisson_deviance,  # noqa: E402
                             median_absolute_error, precision_recall_curve, r2_score, roc_auc_score)
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import OneHotEncoder, StandardScaler  # noqa: E402

from lab import plots  # noqa: E402
from lab.plots import _save, plt  # noqa: E402
from lab.util import ML, SEED, device_name, ece, log, save_json, seed_all  # noqa: E402

try:
    import lightgbm as lgb
except ImportError:
    lgb = None
try:
    import xgboost as xgb
except ImportError:
    xgb = None
try:
    import catboost as cb
except ImportError:
    cb = None

DATA = ML / "data"


# =============================================================== A. NYC resolution time
def nyc(smoke: bool) -> dict:
    import resolution_experiments as rx
    log("\n########## A. NYC 311 resolution time ##########")
    raw = pd.read_csv(rx.CACHE)
    df = rx.prep(raw)
    cat_cols, num_cols = ["category", "descriptor", "borough"], ["hour", "dow", "month"]
    train, val, test = df[df.month <= 8], df[df.month.isin([9, 10])], df[df.month >= 11]
    if smoke:
        train = train.sample(6000, random_state=SEED)
    y = {k: np.log1p(d["hours"].to_numpy()) for k, d in (("tr", train), ("va", val), ("te", test))}
    log(f"rows: train {len(train)} val {len(val)} test {len(test)} (time split: Jan-Aug / Sep-Oct / Nov-Dec 2024)")

    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(train[cat_cols])
    lin = lambda d: np.hstack([ohe.transform(d[cat_cols]), d[num_cols].to_numpy() / np.array([24, 7, 12])])  # noqa: E731
    cats = {c: pd.CategoricalDtype(sorted(df[c].unique())) for c in cat_cols}
    gbm = lambda d: d[cat_cols + num_cols].astype({c: cats[c] for c in cat_cols})  # noqa: E731

    def rm(pred_log, d):
        h = np.expm1(pred_log)
        return {"mae_days": round(float(mean_absolute_error(d["hours"], h) / 24), 3), "median_abs_error_days": round(float(median_absolute_error(d["hours"], h) / 24), 3),
                "r2_log_hours": round(float(r2_score(np.log1p(d["hours"]), pred_log)), 4), "rmse_log": round(float(np.sqrt(np.mean((np.log1p(d["hours"]) - pred_log) ** 2))), 4)}

    R, hist, preds = {}, {}, {}
    R["global median"] = rm(np.full(len(test), np.median(y["tr"])), test) | {"family": "baseline"}
    med = train.assign(l=y["tr"]).groupby("category")["l"].median()
    R["category median"] = rm(test["category"].map(med).fillna(np.median(y["tr"])).to_numpy(), test) | {"family": "baseline"}

    def fit_eval(name, family, model, Xf, params=None):
        t0 = time.time()
        model.fit(Xf(train), y["tr"])
        s = time.time() - t0
        p = model.predict(Xf(test))
        preds[name] = p
        R[name] = rm(p, test) | {"family": family, "train_seconds": round(s, 1), "val_mae_days": round(float(mean_absolute_error(val["hours"], np.expm1(model.predict(Xf(val)))) / 24), 3)}
        log(f"  {name:26} MAE {R[name]['mae_days']:.3f} days | R2(log) {R[name]['r2_log_hours']:.3f} | {s:.1f}s")
        return model

    fit_eval("linear regression", "linear", LinearRegression(), lin)
    fit_eval("ridge regression", "linear", Ridge(alpha=3.0), lin)
    fit_eval("random forest", "classic", RandomForestRegressor(n_estimators=100 if smoke else 300, min_samples_leaf=5, n_jobs=-1, random_state=SEED), lin)
    mask = [True] * len(cat_cols) + [False] * len(num_cols)
    enc = lambda d: np.hstack([d[cat_cols].apply(lambda s: s.astype(cats[s.name]).cat.codes).to_numpy(), d[num_cols].to_numpy()])  # noqa: E731
    fit_eval("sklearn HistGradientBoosting", "boosting", HistGradientBoostingRegressor(max_iter=300, learning_rate=0.08, categorical_features=mask, random_state=SEED), enc)

    n_iter = 60 if smoke else 600
    if lgb:
        rec = {}
        m = lgb.LGBMRegressor(n_estimators=n_iter, learning_rate=0.05, num_leaves=31, min_child_samples=20, subsample=0.8, subsample_freq=1, colsample_bytree=0.9, random_state=SEED, verbose=-1)
        t0 = time.time()
        m.fit(gbm(train), y["tr"], eval_set=[(gbm(train), y["tr"]), (gbm(val), y["va"])], eval_names=["train", "val"], eval_metric="l2",
              callbacks=[lgb.record_evaluation(rec), lgb.early_stopping(50, verbose=False)])
        s = time.time() - t0
        preds["LightGBM"] = m.predict(gbm(test))
        R["LightGBM"] = rm(preds["LightGBM"], test) | {"family": "boosting", "train_seconds": round(s, 1), "best_iteration": int(m.best_iteration_ or n_iter)}
        hist["LightGBM"] = {"train_loss": rec["train"]["l2"], "val_loss": rec["val"]["l2"]}
        lgb_model = m
        log(f"  {'LightGBM':26} MAE {R['LightGBM']['mae_days']:.3f} days | R2(log) {R['LightGBM']['r2_log_hours']:.3f} | best iter {R['LightGBM']['best_iteration']}")
    if xgb:
        m = xgb.XGBRegressor(n_estimators=n_iter, learning_rate=0.05, max_depth=6, subsample=0.8, colsample_bytree=0.9, enable_categorical=True, tree_method="hist",
                             early_stopping_rounds=50, random_state=SEED)
        t0 = time.time()
        m.fit(gbm(train), y["tr"], eval_set=[(gbm(train), y["tr"]), (gbm(val), y["va"])], verbose=False)
        ev = m.evals_result()
        preds["XGBoost"] = m.predict(gbm(test))
        R["XGBoost"] = rm(preds["XGBoost"], test) | {"family": "boosting", "train_seconds": round(time.time() - t0, 1), "best_iteration": int(m.best_iteration)}
        hist["XGBoost"] = {"train_loss": [v ** 2 for v in ev["validation_0"]["rmse"]], "val_loss": [v ** 2 for v in ev["validation_1"]["rmse"]]}
        log(f"  {'XGBoost':26} MAE {R['XGBoost']['mae_days']:.3f} days | R2(log) {R['XGBoost']['r2_log_hours']:.3f}")
    if cb:
        m = cb.CatBoostRegressor(iterations=n_iter, learning_rate=0.08, depth=6, loss_function="RMSE", random_seed=SEED, verbose=False, allow_writing_files=False, cat_features=cat_cols, early_stopping_rounds=50)
        t0 = time.time()
        m.fit(train[cat_cols + num_cols], y["tr"], eval_set=(val[cat_cols + num_cols], y["va"]))
        ev = m.get_evals_result()
        preds["CatBoost"] = m.predict(test[cat_cols + num_cols])
        R["CatBoost"] = rm(preds["CatBoost"], test) | {"family": "boosting", "train_seconds": round(time.time() - t0, 1), "best_iteration": int(m.get_best_iteration())}
        hist["CatBoost"] = {"train_loss": [v ** 2 for v in ev["learn"]["RMSE"]], "val_loss": [v ** 2 for v in ev["validation"]["RMSE"]]}
        log(f"  {'CatBoost':26} MAE {R['CatBoost']['mae_days']:.3f} days | R2(log) {R['CatBoost']['r2_log_hours']:.3f}")

    figs = []
    rows = [{"name": k, "value": 1 - v["mae_days"] / R["global median"]["mae_days"], "family": v["family"]} for k, v in R.items()]
    figs.append(plots.bars_with_ci(rows, "NYC resolution time: error reduction vs global median (MAE; higher = better)", "nyc_mae_reduction", xlabel="Share of the baseline MAE removed", baseline="category median"))
    figs.append(plots.bars_with_ci([{"name": k, "value": max(v["r2_log_hours"], 0), "family": v["family"]} for k, v in R.items()], "NYC resolution time: R-squared on log hours (test)", "nyc_r2", xlabel="R-squared"))
    figs.append(plots.loss_curves(hist, "NYC resolution time: boosting loss per round (squared error on log hours)", "nyc_loss_curves", metric="val_loss", metric_label="Validation loss"))
    best = min((k for k in preds), key=lambda k: R[k]["mae_days"])
    figs.append(plots.scatter_pred(np.log1p(test["hours"]), preds[best], f"NYC: predicted vs actual (log hours), {best}", "nyc_pred_vs_actual", "Actual log(1 + hours)", "Predicted"))
    if lgb:
        imp = lgb_model.booster_.feature_importance("gain")
        figs.append(plots.importance(list(lgb_model.booster_.feature_name()), imp / imp.sum(), "NYC: what the LightGBM model uses (share of gain)", "nyc_feature_importance"))
    # learning curve: validation MAE vs share of training rows
    fr = (0.1, 0.5, 1.0) if smoke else (0.05, 0.1, 0.2, 0.4, 0.7, 1.0)
    lc = {}
    for nm, mk, Xf in (("ridge regression", lambda: Ridge(alpha=3.0), lin), ("LightGBM", (lambda: lgb.LGBMRegressor(n_estimators=150, learning_rate=0.08, random_state=SEED, verbose=-1)) if lgb else None, gbm)):
        if mk is None:
            continue
        means, stds = [], []
        for f in fr:
            v = []
            for s in range(2 if smoke else 3):
                sub = train.sample(frac=f, random_state=SEED + s)
                mdl = mk().fit(Xf(sub), np.log1p(sub["hours"]))
                v.append(mean_absolute_error(test["hours"], np.expm1(mdl.predict(Xf(test)))) / 24)
            means.append(float(np.mean(v)))
            stds.append(float(np.std(v)))
        lc[nm] = {"frac": list(fr), "mean": means, "std": stds}
    figs.append(plots.learning_curves(lc, "NYC: test error vs amount of training data", "nyc_learning_curve", "Test MAE (days)"))

    # ---- deadline-miss classifier
    SLA = rx.SLA_DAYS
    lab = lambda d: (d["hours"] > SLA * 24).astype(int).to_numpy()  # noqa: E731
    ytr_c, yte_c = lab(train), lab(test)
    cls, probs = {}, {}
    rate = train.assign(b=ytr_c).groupby("category")["b"].mean()
    probs["category rate (baseline)"] = test["category"].map(rate).fillna(ytr_c.mean()).to_numpy()
    probs["logistic regression"] = LogisticRegression(C=1.0, max_iter=3000).fit(lin(train), ytr_c).predict_proba(lin(test))[:, 1]
    probs["sklearn HistGradientBoosting"] = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, categorical_features=mask, random_state=SEED).fit(enc(train), ytr_c).predict_proba(enc(test))[:, 1]
    if lgb:
        probs["LightGBM"] = lgb.LGBMClassifier(n_estimators=300, learning_rate=0.05, random_state=SEED, verbose=-1).fit(gbm(train), ytr_c).predict_proba(gbm(test))[:, 1]
    if xgb:
        probs["XGBoost"] = xgb.XGBClassifier(n_estimators=300, learning_rate=0.05, enable_categorical=True, tree_method="hist", random_state=SEED).fit(gbm(train), ytr_c).predict_proba(gbm(test))[:, 1]
    if cb:
        probs["CatBoost"] = cb.CatBoostClassifier(iterations=300, learning_rate=0.08, random_seed=SEED, verbose=False, allow_writing_files=False, cat_features=cat_cols).fit(train[cat_cols + num_cols], ytr_c).predict_proba(test[cat_cols + num_cols])[:, 1]
    for k, p in probs.items():
        cls[k] = {"roc_auc": round(float(roc_auc_score(yte_c, p)), 4), "pr_auc": round(float(average_precision_score(yte_c, p)), 4), "brier": round(float(brier_score_loss(yte_c, p)), 4),
                  "ece": ece(np.c_[1 - p, p], yte_c)[0]}
        log(f"  deadline-miss | {k:28} AUC {cls[k]['roc_auc']:.3f} | PR-AUC {cls[k]['pr_auc']:.3f} | Brier {cls[k]['brier']:.3f}")
    base_rate = float(yte_c.mean())
    figs.append(plots.bars_with_ci([{"name": k, "value": v["roc_auc"], "family": "baseline" if "baseline" in k else "boosting"} for k, v in cls.items()],
                                   f"NYC: chance of missing the {SLA}-day deadline, ROC-AUC (test base rate {base_rate:.0%})", "nyc_deadline_auc", xlabel="ROC-AUC", baseline="category rate (baseline)", xmin=0.5))
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4))
    for i, (k, p) in enumerate(probs.items()):
        pr, rc, _ = precision_recall_curve(yte_c, p)
        a.plot(rc, pr, label=k, color=plt.get_cmap("tab10")(i % 10))
        e, bins = ece(np.c_[1 - p, p], yte_c)
        if k != "category rate (baseline)":
            b.plot([x["conf"] for x in bins], [x["acc"] for x in bins], marker="o", ms=3, label=f"{k} (ECE {e:.3f})", color=plt.get_cmap("tab10")(i % 10))
    a.axhline(base_rate, color="black", ls=":", lw=0.8)
    a.set_xlabel("Recall")
    a.set_ylabel("Precision")
    a.set_title("Precision-recall (dotted = base rate)")
    b.plot([0, 1], [0, 1], "k--", lw=0.8)
    b.set_xlabel("Confidence (top class)")
    b.set_ylabel("Accuracy")
    b.set_title("Calibration (top-class confidence)")
    a.legend(fontsize=6, frameon=False)
    b.legend(fontsize=6, frameon=False)
    figs.append(_save(fig, "nyc_deadline_pr_calibration"))

    # ---- survival: administrative censoring at 30 days (requests still open then are "censored")
    surv = {}
    H = 30 * 24.0
    try:
        from lifelines import CoxPHFitter
        from lifelines.utils import concordance_index
        t_tr, e_tr = np.minimum(train["hours"], H).to_numpy(), (train["hours"] <= H).astype(int).to_numpy()
        t_te, e_te = np.minimum(test["hours"], H).to_numpy(), (test["hours"] <= H).astype(int).to_numpy()
        Xtr_l, Xte_l = pd.DataFrame(lin(train)), pd.DataFrame(lin(test))
        Xtr_l.columns = Xte_l.columns = [f"f{i}" for i in range(Xtr_l.shape[1])]
        cph = CoxPHFitter(penalizer=0.1).fit(Xtr_l.assign(T=t_tr, E=e_tr), "T", "E")
        surv["Cox proportional hazards"] = round(float(concordance_index(t_te, -cph.predict_partial_hazard(Xte_l).to_numpy(), e_te)), 4)
        if xgb:
            dtr, dte = xgb.DMatrix(gbm(train), enable_categorical=True), xgb.DMatrix(gbm(test), enable_categorical=True)
            dtr.set_float_info("label_lower_bound", t_tr)
            dtr.set_float_info("label_upper_bound", np.where(e_tr == 1, t_tr, np.inf))
            bst = xgb.train({"objective": "survival:aft", "eval_metric": "aft-nloglik", "aft_loss_distribution": "normal", "aft_loss_distribution_scale": 1.2,
                             "tree_method": "hist", "learning_rate": 0.05, "max_depth": 5}, dtr, num_boost_round=60 if smoke else 300)
            surv["XGBoost AFT"] = round(float(concordance_index(t_te, bst.predict(dte), e_te)), 4)
        if lgb:
            naive = lgb.LGBMRegressor(n_estimators=200, learning_rate=0.05, random_state=SEED, verbose=-1).fit(gbm(train), np.log1p(t_tr))
            surv["LightGBM regression, censored rows kept as events (naive)"] = round(float(concordance_index(t_te, naive.predict(gbm(test)), e_te)), 4)
        surv["category median (baseline)"] = round(float(concordance_index(t_te, test["category"].map(train.groupby("category")["hours"].median()).fillna(train["hours"].median()).to_numpy(), e_te)), 4)
        for k, v in surv.items():
            log(f"  survival | {k:60} C-index {v:.3f}")
        figs.append(plots.bars_with_ci([{"name": k, "value": v, "family": "baseline" if "baseline" in k else "boosting"} for k, v in surv.items()],
                                       f"NYC survival: concordance index, time to close with censoring at {int(H / 24)} days (0.5 = random)", "nyc_survival_cindex", xlabel="Concordance index",
                                       baseline="category median (baseline)", xmin=0.5))
    except ImportError as e:
        log(f"  survival skipped: {e}")
    return {"split": "time: Jan-Aug / Sep-Oct / Nov-Dec 2024", "sizes": [len(train), len(val), len(test)], "regression": R, "histories": hist, "deadline_miss": cls,
            "survival_cindex": surv, "survival_note": "censoring at 30 days is simulated (NYC data only has closed requests)", "figures": figs}


# =============================================================== B. Bengaluru weekly forecasting
def load_bengaluru() -> pd.DataFrame:
    p = DATA / "bengaluru_grievances_slim.csv.gz"
    if not p.exists():
        raise SystemExit("missing ml/data/bengaluru_grievances_slim.csv.gz: run `python lab/prepare_bengaluru.py` (needs data/raw/bangalore-extra)")
    d = pd.read_csv(p, parse_dates=["date"])
    d["day"] = d["date"].dt.floor("D")
    return d


def forecast(smoke: bool) -> dict:
    log("\n########## B. Bengaluru weekly complaint forecasting (real BBMP data) ##########")
    d = load_bengaluru()
    d["week"] = d["day"] - pd.to_timedelta(d["day"].dt.weekday, unit="D")
    last_full = d["week"].max() - pd.Timedelta(weeks=1)  # the final week is partial (data ends 19 Jun 2025)
    d = d[d["week"] <= last_full]
    tot = d.groupby(["ward", "category"]).size()
    keep = tot[tot >= (400 if smoke else 150)].index
    if smoke:
        keep = tot[tot >= 400].sort_values(ascending=False).index[:40]
    weeks = pd.date_range(d["week"].min() + pd.Timedelta(weeks=1), last_full, freq="W-MON")  # skip the partial first week
    cnt = d.groupby(["ward", "category", "week"]).size().rename("y").reset_index()
    cnt = cnt.set_index(["ward", "category"]).loc[lambda x: x.index.isin(keep)].reset_index()
    panel = (cnt.pivot_table(index="week", columns=["ward", "category"], values="y", fill_value=0).reindex(weeks, fill_value=0))
    log(f"series (ward x category, >=150 complaints): {panel.shape[1]} | weeks: {panel.shape[0]} | {weeks[0].date()} to {weeks[-1].date()}")
    cities = {c: panel.xs(c, axis=1, level="category").sum(1) for c in panel.columns.get_level_values("category").unique()}
    t_tr_end, t_va_end = pd.Timestamp("2024-06-30"), pd.Timestamp("2024-12-31")

    def build(h: int) -> pd.DataFrame:
        rows = []
        for (ward, cat), s in panel.items():
            f = pd.DataFrame({"y_now": s})
            for k in (0, 1, 2, 3, 7, 11, 25):
                f[f"lag{k + 1}"] = s.shift(k)
            f["roll4"], f["roll12"], f["std4"] = s.rolling(4).mean(), s.rolling(12).mean(), s.rolling(4).std()
            f["seas"] = s.shift(52 - h)
            f["seas_roll"] = s.shift(52 - h).rolling(5, center=True, min_periods=1).mean()
            f["exp_mean"] = s.expanding().mean()
            f["city_lag1"] = cities[cat].shift(0)
            f["target"] = s.shift(-h)
            f["target_week"] = f.index + pd.Timedelta(weeks=h)
            f["ward"], f["category"] = ward, cat
            woy = f["target_week"].dt.isocalendar().week.astype(float)
            f["woy_sin"], f["woy_cos"], f["month"] = np.sin(2 * np.pi * woy / 52), np.cos(2 * np.pi * woy / 52), f["target_week"].dt.month
            rows.append(f)
        out = pd.concat(rows).dropna(subset=["target", "lag1", "roll4"])
        return out.reset_index(names="week")

    FEATS = ["lag1", "lag2", "lag3", "lag4", "lag8", "lag12", "lag26", "roll4", "roll12", "std4", "seas", "seas_roll", "exp_mean", "city_lag1", "woy_sin", "woy_cos", "month"]
    out = {"sizes": {}, "horizons": {}}
    for h in (1, 4):
        D = build(h)
        tr, va, te = D[D.target_week <= t_tr_end], D[(D.target_week > t_tr_end) & (D.target_week <= t_va_end)], D[D.target_week > t_va_end]
        log(f"\n-- horizon {h} week(s): train {len(tr)} val {len(va)} test {len(te)} rows --")
        cat_dt = {"ward": pd.CategoricalDtype(sorted(D.ward.unique())), "category": pd.CategoricalDtype(sorted(D.category.unique()))}
        X_lin = lambda x: pd.concat([x[FEATS].fillna(0), pd.get_dummies(x["category"].astype(cat_dt["category"]), dtype=float)], axis=1).to_numpy()  # noqa: E731
        X_gb = lambda x: pd.concat([x[FEATS], x[["ward", "category"]].astype(cat_dt)], axis=1)  # noqa: E731
        ytr, yva, yte = tr["target"].to_numpy(), va["target"].to_numpy(), te["target"].to_numpy()
        R, preds, hist = {}, {}, {}

        def score(name, fam, p, secs=None, R=R, preds=preds, yte=yte, te=te):
            p = np.clip(np.asarray(p, dtype=float), 1e-3, None)
            preds[name] = p
            R[name] = {"family": fam, "mae": round(float(mean_absolute_error(yte, p)), 4), "rmse": round(float(np.sqrt(np.mean((yte - p) ** 2))), 4),
                       "poisson_deviance": round(float(mean_poisson_deviance(yte, p)), 4), "train_seconds": None if secs is None else round(secs, 1)}
            log(f"  {name:34} MAE {R[name]['mae']:.3f} | RMSE {R[name]['rmse']:.3f} | Poisson dev. {R[name]['poisson_deviance']:.3f}")

        score("last week (naive)", "baseline", te["lag1"].to_numpy())
        score("4-week average (naive)", "baseline", te["roll4"].to_numpy())
        score("same week last year (seasonal naive)", "baseline", te["seas"].fillna(te["roll12"]).to_numpy())
        t0 = time.time()
        score("linear regression", "linear", LinearRegression().fit(X_lin(tr), ytr).predict(X_lin(te)), time.time() - t0)
        t0 = time.time()
        score("ridge regression", "linear", Ridge(alpha=10).fit(X_lin(tr), ytr).predict(X_lin(te)), time.time() - t0)
        t0 = time.time()
        pois = make_pipeline(StandardScaler(), PoissonRegressor(alpha=1e-3, max_iter=1000)).fit(X_lin(tr), ytr)
        score("Poisson regression (GLM)", "linear", pois.predict(X_lin(te)), time.time() - t0)
        t0 = time.time()
        hgb = HistGradientBoostingRegressor(loss="poisson", max_iter=250 if not smoke else 60, learning_rate=0.06, random_state=SEED)
        score("sklearn HistGradientBoosting (Poisson)", "boosting", hgb.fit(X_lin(tr), ytr).predict(X_lin(te)), time.time() - t0)
        n_iter = 60 if smoke else 800
        if lgb:
            rec = {}
            t0 = time.time()
            m = lgb.LGBMRegressor(objective="poisson", n_estimators=n_iter, learning_rate=0.03, num_leaves=31, min_child_samples=30, subsample=0.8, subsample_freq=1,
                                  colsample_bytree=0.8, random_state=SEED, verbose=-1)
            m.fit(X_gb(tr), ytr, eval_set=[(X_gb(tr), ytr), (X_gb(va), yva)], eval_names=["train", "val"], callbacks=[lgb.record_evaluation(rec), lgb.early_stopping(60, verbose=False)])
            score("LightGBM (Poisson)", "boosting", m.predict(X_gb(te)), time.time() - t0)
            R["LightGBM (Poisson)"]["best_iteration"] = int(m.best_iteration_ or n_iter)
            hist["LightGBM"] = {"train_loss": rec["train"]["poisson"], "val_loss": rec["val"]["poisson"]}
            lgb_m = m
        if xgb:
            t0 = time.time()
            m = xgb.XGBRegressor(objective="count:poisson", n_estimators=n_iter, learning_rate=0.03, max_depth=6, subsample=0.8, colsample_bytree=0.8, enable_categorical=True,
                                 tree_method="hist", early_stopping_rounds=60, random_state=SEED)
            m.fit(X_gb(tr), ytr, eval_set=[(X_gb(tr), ytr), (X_gb(va), yva)], verbose=False)
            ev = m.evals_result()
            score("XGBoost (Poisson)", "boosting", m.predict(X_gb(te)), time.time() - t0)
            hist["XGBoost"] = {"train_loss": ev["validation_0"]["poisson-nloglik"], "val_loss": ev["validation_1"]["poisson-nloglik"]}
        if cb and not smoke:
            t0 = time.time()
            Xc = lambda x: pd.concat([x[FEATS], x[["ward", "category"]]], axis=1)  # noqa: E731
            m = cb.CatBoostRegressor(loss_function="Poisson", iterations=n_iter, learning_rate=0.06, depth=6, random_seed=SEED, verbose=False, allow_writing_files=False, cat_features=["ward", "category"], early_stopping_rounds=60)
            m.fit(Xc(tr), ytr, eval_set=(Xc(va), yva))
            ev = m.get_evals_result()
            score("CatBoost (Poisson)", "boosting", m.predict(Xc(te)), time.time() - t0)
            hist["CatBoost"] = {"train_loss": ev["learn"]["Poisson"], "val_loss": ev["validation"]["Poisson"]}

        # hotspot hit-rate: of the 10 busiest wards per category and test week, how many did the model rank in its own top 10?
        hit = {}
        te2 = te.assign(**{f"p::{k}": v for k, v in preds.items()})
        for k in preds:
            hs = []
            for (_, _), g in te2.groupby(["target_week", "category"]):
                if len(g) < 12:
                    continue
                a = set(g.nlargest(10, "target")["ward"])
                b = set(g.nlargest(10, f"p::{k}")["ward"])
                hs.append(len(a & b) / 10)
            hit[k] = round(float(np.mean(hs)), 4) if hs else None
            R[k]["hotspot_hit_rate_top10"] = hit[k]
        figs = []
        tag = f"fc_h{h}"
        figs.append(plots.bars_with_ci([{"name": k, "value": 1 - v["mae"] / R["last week (naive)"]["mae"], "family": v["family"]} for k, v in R.items()],
                                       f"Forecast {h} week(s) ahead: MAE reduction vs 'last week' (higher = better)", f"{tag}_mae_reduction", xlabel="Share of the naive MAE removed", baseline="same week last year (seasonal naive)"))
        figs.append(plots.bars_with_ci([{"name": k, "value": v["hotspot_hit_rate_top10"] or 0, "family": R[k]["family"]} for k, v in R.items()],
                                       f"Forecast {h} week(s) ahead: hotspot hit-rate (share of true top-10 wards found)", f"{tag}_hotspot_hit", xlabel="Hit-rate (top 10 wards per category and week)", xmin=0))
        if hist:
            figs.append(plots.loss_curves(hist, f"Forecast {h} week(s) ahead: boosting loss per round (Poisson)", f"{tag}_loss_curves", metric="val_loss", metric_label="Validation loss"))
        wk = te.groupby("target_week")["target"].sum()
        series = {"Actual": wk.to_numpy()}
        for k in ("same week last year (seasonal naive)", "linear regression", "LightGBM (Poisson)"):
            if k in preds:
                series[k] = te.assign(p=preds[k]).groupby("target_week")["p"].sum().reindex(wk.index).to_numpy()
        figs.append(plots.line_compare(wk.index, series, f"All Bengaluru complaints per week, test period: actual vs forecast ({h}-week horizon)", f"{tag}_city_totals", "Complaints per week (sum of modelled series)"))
        if lgb:
            imp = lgb_m.booster_.feature_importance("gain")
            figs.append(plots.importance(list(lgb_m.booster_.feature_name()), imp / imp.sum(), f"Forecast {h} week(s): what the LightGBM model uses (share of gain)", f"{tag}_feature_importance"))
        # learning curve: use only the most recent N training weeks
        if h == 1 and lgb:
            lc = {"LightGBM": {"frac": [], "mean": [], "std": []}, "ridge regression": {"frac": [], "mean": [], "std": []}}
            wks = sorted(tr["target_week"].unique())
            for f in ((0.25, 1.0) if smoke else (0.1, 0.2, 0.35, 0.5, 0.75, 1.0)):
                sel = tr[tr["target_week"] >= wks[int((1 - f) * len(wks))]]
                p1 = lgb.LGBMRegressor(objective="poisson", n_estimators=200, learning_rate=0.05, random_state=SEED, verbose=-1).fit(X_gb(sel), sel["target"]).predict(X_gb(te))
                p2 = Ridge(alpha=10).fit(X_lin(sel), sel["target"]).predict(X_lin(te))
                for nm, p in (("LightGBM", p1), ("ridge regression", p2)):
                    lc[nm]["frac"].append(f)
                    lc[nm]["mean"].append(float(mean_absolute_error(yte, np.clip(p, 0, None))))
                    lc[nm]["std"].append(0.0)
            figs.append(plots.learning_curves(lc, "Forecast: test MAE vs amount of history used for training", f"{tag}_learning_curve", "Test MAE (complaints per week)"))
        out["horizons"][f"h{h}"] = {"results": R, "histories": hist, "figures": figs, "rows": {"train": len(tr), "val": len(va), "test": len(te)}}
    out["meta"] = {"series": int(panel.shape[1]), "weeks": int(panel.shape[0]), "split": "train <= 2024-06-30 < val <= 2024-12-31 < test (to 2025-06-16)",
                   "note": "water_supply is rare in BBMP data (about 2,700 complaints in 5 years), so its series are sparse"}
    return out


# =============================================================== C. Bengaluru rejection prediction
def reject(smoke: bool) -> dict:
    log("\n########## C. Bengaluru: which complaints end rejected or 'non relevant'? ##########")
    d = load_bengaluru()
    d = d[d["status"].isin(["closed", "resolved", "rejected", "non relevant"])].copy()
    d["y"] = d["status"].isin(["rejected", "non relevant"]).astype(int)
    d["hour"], d["dow"], d["month"] = d["date"].dt.hour, d["date"].dt.dayofweek, d["date"].dt.month
    tr, va, te = d[d.date < "2024-01-01"], d[(d.date >= "2024-01-01") & (d.date < "2024-07-01")], d[d.date >= "2024-07-01"]
    if smoke:
        tr, va, te = tr.sample(30000, random_state=SEED), va.sample(8000, random_state=SEED), te.sample(8000, random_state=SEED)
    log(f"rows: train {len(tr)} val {len(va)} test {len(te)} | rejected share train {tr.y.mean():.1%} test {te.y.mean():.1%}")
    cat_cols, num_cols = ["category", "sub", "ward"], ["hour", "dow", "month"]
    cats = {c: pd.CategoricalDtype(sorted(d[c].unique())) for c in cat_cols}
    gb = lambda x: x[cat_cols + num_cols].astype({c: cats[c] for c in cat_cols})  # noqa: E731
    ohe = OneHotEncoder(handle_unknown="ignore", min_frequency=5).fit(tr[cat_cols])
    from scipy.sparse import csr_matrix, hstack
    lin = lambda x: hstack([ohe.transform(x[cat_cols]), csr_matrix(x[num_cols].to_numpy() / np.array([24, 7, 12]))]).tocsr()  # noqa: E731
    P, hist, R = {}, {}, {}
    rate = tr.groupby("sub")["y"].mean()
    P["sub-category rate (baseline)"] = te["sub"].map(rate).fillna(tr.y.mean()).to_numpy()
    t0 = time.time()
    P["logistic regression"] = LogisticRegression(C=1.0, max_iter=400, class_weight=None).fit(lin(tr), tr.y).predict_proba(lin(te))[:, 1]
    secs = {"logistic regression": time.time() - t0}
    n_iter = 80 if smoke else 600
    if lgb:
        rec = {}
        t0 = time.time()
        m = lgb.LGBMClassifier(n_estimators=n_iter, learning_rate=0.05, num_leaves=63, min_child_samples=40, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=SEED, verbose=-1)
        m.fit(gb(tr), tr.y, eval_set=[(gb(tr), tr.y), (gb(va), va.y)], eval_names=["train", "val"], callbacks=[lgb.record_evaluation(rec), lgb.early_stopping(50, verbose=False)])
        P["LightGBM"] = m.predict_proba(gb(te))[:, 1]
        secs["LightGBM"] = time.time() - t0
        hist["LightGBM"] = {"train_loss": rec["train"]["binary_logloss"], "val_loss": rec["val"]["binary_logloss"]}
        lgb_m = m
    if xgb:
        t0 = time.time()
        m = xgb.XGBClassifier(n_estimators=n_iter, learning_rate=0.05, max_depth=7, subsample=0.8, colsample_bytree=0.8, enable_categorical=True, tree_method="hist",
                              early_stopping_rounds=50, random_state=SEED)
        m.fit(gb(tr), tr.y, eval_set=[(gb(tr), tr.y), (gb(va), va.y)], verbose=False)
        ev = m.evals_result()
        P["XGBoost"] = m.predict_proba(gb(te))[:, 1]
        secs["XGBoost"] = time.time() - t0
        hist["XGBoost"] = {"train_loss": ev["validation_0"]["logloss"], "val_loss": ev["validation_1"]["logloss"]}
    if cb and not smoke:
        t0 = time.time()
        m = cb.CatBoostClassifier(iterations=n_iter, learning_rate=0.08, depth=6, random_seed=SEED, verbose=False, allow_writing_files=False, cat_features=cat_cols, early_stopping_rounds=50)
        m.fit(tr[cat_cols + num_cols], tr.y, eval_set=(va[cat_cols + num_cols], va.y))
        ev = m.get_evals_result()
        P["CatBoost"] = m.predict_proba(te[cat_cols + num_cols])[:, 1]
        secs["CatBoost"] = time.time() - t0
        hist["CatBoost"] = {"train_loss": ev["learn"]["Logloss"], "val_loss": ev["validation"]["Logloss"]}
    yt = te.y.to_numpy()
    for k, p in P.items():
        e, bins = ece(np.c_[1 - p, p], yt)
        R[k] = {"roc_auc": round(float(roc_auc_score(yt, p)), 4), "pr_auc": round(float(average_precision_score(yt, p)), 4), "brier": round(float(brier_score_loss(yt, p)), 4), "ece": e,
                "family": "baseline" if "baseline" in k else ("linear" if "logistic" in k else "boosting"), "train_seconds": None if k not in secs else round(secs[k], 1), "calibration": bins}
        log(f"  {k:30} ROC-AUC {R[k]['roc_auc']:.3f} | PR-AUC {R[k]['pr_auc']:.3f} | Brier {R[k]['brier']:.4f}")
    base = te.y.mean()
    figs = [plots.bars_with_ci([{"name": k, "value": v["pr_auc"], "family": v["family"]} for k, v in R.items()],
                               f"Rejection prediction: PR-AUC (the no-skill level is the rejection rate, {base:.1%})", "rej_pr_auc", xlabel="PR-AUC", baseline="sub-category rate (baseline)", xmin=0),
            plots.bars_with_ci([{"name": k, "value": v["roc_auc"], "family": v["family"]} for k, v in R.items()], "Rejection prediction: ROC-AUC", "rej_roc_auc", xlabel="ROC-AUC", baseline="sub-category rate (baseline)", xmin=0.5)]
    if hist:
        figs.append(plots.loss_curves(hist, "Rejection prediction: boosting log-loss per round", "rej_loss_curves", metric="val_loss", metric_label="Validation loss"))
    fig, (a, b) = plt.subplots(1, 2, figsize=(10, 4))
    for i, (k, p) in enumerate(P.items()):
        pr, rc, _ = precision_recall_curve(yt, p)
        a.plot(rc, pr, label=k, color=plt.get_cmap("tab10")(i % 10))
        if "baseline" not in k:
            b.plot([x["conf"] for x in R[k]["calibration"]], [x["acc"] for x in R[k]["calibration"]], marker="o", ms=3, label=f"{k} (ECE {R[k]['ece']:.3f})", color=plt.get_cmap("tab10")(i % 10))
    a.axhline(base, color="black", ls=":", lw=0.8)
    a.set_xlabel("Recall")
    a.set_ylabel("Precision")
    a.set_title("Precision-recall (dotted = base rate)")
    b.plot([0, 1], [0, 1], "k--", lw=0.8)
    b.set_xlabel("Confidence (top class)")
    b.set_ylabel("Accuracy")
    b.set_title("Calibration")
    a.legend(fontsize=6, frameon=False)
    b.legend(fontsize=6, frameon=False)
    figs.append(_save(fig, "rej_pr_calibration"))
    if lgb:
        imp = lgb_m.booster_.feature_importance("gain")
        figs.append(plots.importance(list(lgb_m.booster_.feature_name()), imp / imp.sum(), "Rejection prediction: what LightGBM uses (share of gain)", "rej_feature_importance"))
    return {"sizes": [len(tr), len(va), len(te)], "rejected_rate_test": round(float(base), 4), "split": "train < 2024, val 2024-H1, test from 2024-07", "results": R, "histories": hist, "figures": figs}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--only", choices=["nyc", "forecast", "reject"], default=None)
    a = ap.parse_args()
    seed_all()
    out = {"meta": {"device": device_name(), "lightgbm": bool(lgb), "xgboost": bool(xgb), "catboost": bool(cb)}}
    for key, fn in (("nyc_resolution", nyc), ("bengaluru_forecast", forecast), ("bengaluru_rejection", reject)):
        if a.only and not key.startswith({"nyc": "nyc", "forecast": "bengaluru_f", "reject": "bengaluru_r"}[a.only]):
            continue
        out[key] = fn(a.smoke)
        save_json("tabular_suite.json", out)
    log("wrote tabular_suite.json")


if __name__ == "__main__":
    main()
