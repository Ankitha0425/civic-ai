"""Build the slim REAL Bengaluru table used by the forecasting and rejection experiments.

Input : data/raw/bangalore-extra/grievances/bbmp_grievances_20XX.csv (OpenCity, BBMP grievances 2020-2025)
Output: ml/data/bengaluru_grievances_slim.csv.gz  (date, category, sub, ward, status)

Only the columns the models need are kept. Staff names and staff remarks are dropped on purpose (personal names, and the
remarks are written after the fact so they would leak the outcome). Rows outside our five departments are dropped.
Category mapping is the same one the demo seeder uses (backend/scripts/real_grievances.py).

Usage: python lab/prepare_bengaluru.py        (from ml/)
"""
import sys
from pathlib import Path

import pandas as pd

ML = Path(__file__).resolve().parents[1]
SRC = ML.parent / "data" / "raw" / "bangalore-extra" / "grievances"
DST = ML / "data" / "bengaluru_grievances_slim.csv.gz"

SUB_TO_CAT = {
    "road side drains": "drainage", "water stagnation": "drainage", "maintenance of swd": "drainage",
    "sewerage water left in swd": "drainage", "garbage thrown in storm water drain": "drainage",
    "water related issue": "water_supply", "water leakage on road": "water_supply",
}
CAT_TO_CAT = {
    "electrical": "streetlight", "solid waste (garbage) related": "garbage", "water crisis": "water_supply",
    "road maintenance(engg)": "road", "road infrastructure": "road", "major roads": "road", "storm  water drain(swd)": "drainage",
}
SKIP_SUB = {"footpath encroachment", "debris removal / construction material", "unauthorised constructions", "others"}


def main() -> int:
    files = sorted(SRC.glob("bbmp_grievances_20*.csv"))
    if not files:
        print(f"no grievance CSVs in {SRC}", file=sys.stderr)
        return 1
    parts = []
    for f in files:
        d = pd.read_csv(f, usecols=["Category", "Sub Category", "Grievance Date", "Ward Name", "Grievance Status"], dtype=str)
        sub = d["Sub Category"].str.strip().str.lower()
        cat = sub.map(SUB_TO_CAT).fillna(d["Category"].str.strip().str.lower().map(CAT_TO_CAT))
        cat = cat.where(~sub.isin(SKIP_SUB))
        out = pd.DataFrame({
            "date": pd.to_datetime(d["Grievance Date"], errors="coerce").dt.strftime("%Y-%m-%d %H:%M"),
            "category": cat, "sub": d["Sub Category"].str.strip(), "ward": d["Ward Name"].str.strip(),
            "status": d["Grievance Status"].str.strip().str.lower(),
        }).dropna(subset=["date", "category", "ward"])
        print(f"{f.name}: {len(d)} rows -> {len(out)} kept")
        parts.append(out)
    allr = pd.concat(parts, ignore_index=True)
    allr.to_csv(DST, index=False, compression="gzip")
    print(f"wrote {DST} ({DST.stat().st_size / 2**20:.1f} MB), {len(allr)} rows, {allr['ward'].nunique()} wards, "
          f"{allr['date'].min()} to {allr['date'].max()}")
    print(allr["category"].value_counts().to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
