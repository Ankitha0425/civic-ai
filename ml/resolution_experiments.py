"""Learned delay-risk model on REAL complaint data (NYC 311, 2024), to complement the rule-based priority.

Question: can a model trained on historical complaints predict how long a new complaint will take to be
closed, better than a rule/lookup? That "expected resolution time" can feed an escalation rule
("this issue is likely to breach its SLA, bump it up").

Data: NYC OpenData 311 Service Requests (public, Socrata API). We keep the 5 street-level categories that
correspond to our departments, sample up to 700 closed requests per category per month of 2024.
Split is by TIME (train Jan-Aug, validation Sep-Oct, test Nov-Dec) because that is how it would be used.
Features are only what is known when a report arrives (category, descriptor, borough, hour, weekday, month).

CAVEAT: NYC agencies are not Bengaluru's. This validates the method and the pipeline; the model must be retrained
on BBMP/GBA resolution data before it is used to rank real Bengaluru issues. It is therefore NOT wired into scoring.

Usage: python ml/resolution_experiments.py [--refetch]
"""
import argparse
import json
import time

import httpx
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, median_absolute_error, r2_score, roc_auc_score
from sklearn.preprocessing import OrdinalEncoder

from common import ML, OUT, SEED, seed_everything

DATA = ML / "data"
DATA.mkdir(exist_ok=True)
CACHE = DATA / "nyc311_2024_sample.csv"
API = "https://data.cityofnewyork.us/resource/erm2-nwe9.json"
TYPES = {
    "Street Condition": "road",
    "Street Light Condition": "streetlight",
    "Water System": "water_supply",
    "Sewer": "drainage",
    "Dirty Condition": "garbage",
}
PER_MONTH = 700
SLA_DAYS = 7


def fetch() -> pd.DataFrame:
    rows = []
    with httpx.Client(timeout=120) as c:
        for ctype in TYPES:
            for month in range(1, 13):
                lo = f"2024-{month:02d}-01T00:00:00"
                hi = f"2024-{month + 1:02d}-01T00:00:00" if month < 12 else "2025-01-01T00:00:00"
                where = (f"complaint_type='{ctype}' and created_date >= '{lo}' and created_date < '{hi}' "
                         f"and closed_date is not null and status='Closed'")
                for attempt in range(4):
                    r = c.get(API, params={"$select": "unique_key,created_date,closed_date,complaint_type,descriptor,borough,agency",
                                           "$where": where, "$order": "unique_key", "$limit": PER_MONTH})
                    if r.status_code == 200:
                        rows += r.json()
                        break
                    time.sleep(3 * (attempt + 1))
                print(f"  {ctype:24} 2024-{month:02d} cumulative {len(rows)}", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(CACHE, index=False)
    return df


def prep(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["created"] = pd.to_datetime(df["created_date"])
    df["closed"] = pd.to_datetime(df["closed_date"])
    df["hours"] = (df["closed"] - df["created"]).dt.total_seconds() / 3600
    df = df[(df["hours"] > 0) & (df["hours"] < 24 * 365)].copy()
    df["category"] = df["complaint_type"].map(TYPES)
    df["descriptor"] = df["descriptor"].fillna("none")
    df["borough"] = df["borough"].fillna("Unspecified")
    df["hour"] = df["created"].dt.hour
    df["dow"] = df["created"].dt.dayofweek
    df["month"] = df["created"].dt.month
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refetch", action="store_true")
    args = ap.parse_args()
    seed_everything()
    raw = fetch() if (args.refetch or not CACHE.exists()) else pd.read_csv(CACHE)
    df = prep(raw)
    print(f"{len(df)} usable closed requests; median hours {df['hours'].median():.1f}", flush=True)

    train, val, test = df[df.month <= 8], df[df.month.isin([9, 10])], df[df.month >= 11]
    cat_cols, num_cols = ["category", "descriptor", "borough"], ["hour", "dow", "month"]
    enc = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1).fit(train[cat_cols])

    def X(d):
        return np.hstack([enc.transform(d[cat_cols]), d[num_cols].to_numpy()])

    cat_mask = [True] * len(cat_cols) + [False] * len(num_cols)
    ytr, yva, yte = (np.log1p(d["hours"]) for d in (train, val, test))

    res = {"meta": {"data": "NYC 311 2024 (real)", "n_total": int(len(df)), "n_train": int(len(train)), "n_val": int(len(val)),
                    "n_test": int(len(test)), "split": "time: train Jan-Aug, val Sep-Oct, test Nov-Dec", "sla_days": SLA_DAYS}}

    def reg_metrics(pred_log, d):
        pred_h = np.expm1(pred_log)
        return {"mae_days": round(float(mean_absolute_error(d["hours"], pred_h) / 24), 3),
                "median_abs_error_days": round(float(median_absolute_error(d["hours"], pred_h) / 24), 3),
                "r2_log_hours": round(float(r2_score(np.log1p(d["hours"]), pred_log)), 4)}

    # baselines
    res["baseline_global_median"] = reg_metrics(np.full(len(test), ytr.median()), test)
    med = train.groupby("category")["hours"].apply(lambda s: np.log1p(s).median())
    res["baseline_category_median"] = reg_metrics(test["category"].map(med).fillna(ytr.median()).to_numpy(), test)

    best = None
    for lr in (0.05, 0.1):
        for leaf in (15, 31):
            m = HistGradientBoostingRegressor(learning_rate=lr, max_leaf_nodes=leaf, max_iter=400, early_stopping=True,
                                              validation_fraction=0.15, categorical_features=cat_mask, random_state=SEED)
            m.fit(X(train), ytr)
            mae = mean_absolute_error(yva, m.predict(X(val)))
            if best is None or mae < best[0]:
                best = (mae, lr, leaf, m)
    reg = best[3]
    res["gbm_regressor"] = reg_metrics(reg.predict(X(test)), test) | {"lr": best[1], "max_leaf_nodes": best[2]}

    # SLA-breach classifier: P(takes longer than SLA)
    label = lambda d: (d["hours"] > SLA_DAYS * 24).astype(int)  # noqa: E731
    base_rate = float(label(train).mean())
    clf = HistGradientBoostingClassifier(learning_rate=0.1, max_leaf_nodes=31, max_iter=300, early_stopping=True,
                                         categorical_features=cat_mask, random_state=SEED).fit(X(train), label(train))
    p = clf.predict_proba(X(test))[:, 1]
    cat_rate = train.groupby("category").apply(lambda g: (g["hours"] > SLA_DAYS * 24).mean(), include_groups=False)
    p_base = test["category"].map(cat_rate).fillna(base_rate).to_numpy()
    res["sla_breach"] = {"train_base_rate": round(base_rate, 4), "test_rate": round(float(label(test).mean()), 4),
                         "auc_gbm": round(float(roc_auc_score(label(test), p)), 4),
                         "auc_category_rate_baseline": round(float(roc_auc_score(label(test), p_base)), 4)}
    per = {}
    for cat, g in test.groupby("category"):
        per[cat] = {"n": int(len(g)), "median_days_actual": round(float(g["hours"].median() / 24), 2),
                    "median_days_predicted": round(float(np.median(np.expm1(reg.predict(X(g)))) / 24), 2),
                    "breach_rate": round(float((g["hours"] > SLA_DAYS * 24).mean()), 3)}
    res["per_category_test"] = per
    (OUT / "resolution_results.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "per_category_test"}, indent=2))
    print("wrote", OUT / "resolution_results.json")


if __name__ == "__main__":
    main()
