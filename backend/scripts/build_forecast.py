"""Build the Copilot's forecast table from the REAL BBMP grievance history (batch job; no ML libraries needed at runtime).

Default method (a baseline, labelled as such in every answer): the average weekly complaints over the last 8 full weeks of the
BBMP history, per ward and department, times the horizon. If a better model's output is available, pass it with --model-csv
(columns: ward_name, category, expected_total, method) and it replaces the baseline.

BBMP records use the old ward names (2020-2025) and end on 2025-06-19. Each old ward is mapped to the current 369-ward map by the
location of its centre, so ward figures are approximate where old and new wards differ. The note on every row says so.

Usage (from backend/):
  python scripts/build_forecast.py [--slim ../ml/data/bengaluru_grievances_slim.csv.gz] [--model-csv path] [--weeks 4] [--no-db]
Writes app/data/forecast_baseline.csv and (unless --no-db) loads it into the database named by DATABASE_URL.
"""
import argparse
import csv
import gzip
import sys
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from real_grievances import _old_polygons, norm

from app.config import get_settings
from app.services.forecast_loader import DEFAULT_CSV
from app.services.wards import load_ward_index

FIELDS = ["ward_id", "ward_name", "category", "horizon_weeks", "expected_total", "method", "note"]


def from_history(slim: Path, weeks: int, window_weeks: int = 8) -> tuple[list[dict], str]:
    counts: dict[tuple[str, str], int] = defaultdict(int)
    dates = []
    with gzip.open(slim, "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            dates.append(r["date"][:10])
    end = datetime.strptime(max(dates), "%Y-%m-%d")
    # last full Monday-to-Sunday weeks before the final (partial) week
    last_monday = end - timedelta(days=end.weekday())
    start = last_monday - timedelta(weeks=window_weeks)
    with gzip.open(slim, "rt", encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            d = datetime.strptime(r["date"][:10], "%Y-%m-%d")
            if start <= d < last_monday:
                counts[(norm(r["ward"]), r["category"])] += 1
    old = _old_polygons()
    new_idx = load_ward_index(get_settings().wards_geojson)
    new_by_name: dict[str, list] = defaultdict(list)
    for g, p in zip(new_idx._geoms, new_idx._props, strict=True):
        import re
        new_by_name[norm(re.sub(r"\s*\([A-Za-z]+\)$", "", p["ward_name"]))].append(p)
    agg: dict[tuple[str, str], list] = {}
    dropped = 0
    for (wkey, cat), n in counts.items():
        props = None
        if wkey in old:
            pt = old[wkey].representative_point()
            props = new_idx.lookup(pt.y, pt.x)
        elif len(new_by_name.get(wkey, [])) == 1:
            props = new_by_name[wkey][0]
        if not props:
            dropped += n
            continue
        cur = agg.setdefault((props["ward_id"], cat), [props["ward_name"], 0.0])
        cur[1] += n / window_weeks * weeks
    method = f"average of the last {window_weeks} weeks of BBMP grievances (a baseline, not a trained model)"
    note = f"History to {end.date()}; old BBMP ward names mapped to the current wards by location, so approximate."
    rows = [{"ward_id": wid, "ward_name": name, "category": cat, "horizon_weeks": weeks, "expected_total": round(v, 2), "method": method, "note": note}
            for (wid, cat), (name, v) in agg.items()]
    return rows, f"{len(rows)} ward-department rows; {dropped} complaints in the window could not be placed on a current ward"


def from_model(path: Path, weeks: int) -> tuple[list[dict], str]:
    names = {p["ward_name"]: p["ward_id"] for p in load_ward_index(get_settings().wards_geojson)._props}
    rows = []
    with path.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append({"ward_id": names.get(r["ward_name"], ""), "ward_name": r["ward_name"], "category": r["category"], "horizon_weeks": weeks,
                         "expected_total": float(r["expected_total"]), "method": r.get("method") or "model forecast", "note": r.get("note", "")})
    return rows, f"{len(rows)} rows from {path.name}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--slim", default="../ml/data/bengaluru_grievances_slim.csv.gz")
    ap.add_argument("--model-csv")
    ap.add_argument("--weeks", type=int, default=4)
    ap.add_argument("--no-db", action="store_true")
    a = ap.parse_args()
    rows, msg = from_model(Path(a.model_csv), a.weeks) if a.model_csv else from_history(Path(a.slim), a.weeks)
    DEFAULT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with DEFAULT_CSV.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: -r["expected_total"]))
    print(f"wrote {DEFAULT_CSV} ({msg})")
    if not a.no_db:
        from app.db import Base, SessionLocal, engine
        from app.services.forecast_loader import load_csv

        Base.metadata.create_all(engine)
        db = SessionLocal()
        print("loaded", load_csv(db), "rows into the database")
        db.close()


if __name__ == "__main__":
    main()
