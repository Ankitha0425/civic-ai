"""Load the batch forecast (a small CSV committed with the app) into the forecasts table.

The forecast is produced offline (scripts/build_forecast.py) and shipped as app/data/forecast_baseline.csv, so a fresh deployment
needs no manual step and no ML libraries: the Copilot just reads the table.
"""
import csv
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .. import models

DEFAULT_CSV = Path(__file__).resolve().parents[1] / "data" / "forecast_baseline.csv"


def load_csv(db: Session, path: Path = DEFAULT_CSV, replace: bool = True) -> int:
    if not path.is_file():
        return 0
    with path.open(encoding="utf-8", newline="") as fh:
        rows = [
            models.Forecast(ward_id=r["ward_id"] or None, ward_name=r["ward_name"], category=r["category"], horizon_weeks=int(r["horizon_weeks"]),
                            expected_total=float(r["expected_total"]), method=r["method"], note=r["note"])
            for r in csv.DictReader(fh)
        ]
    if replace:
        db.execute(delete(models.Forecast))
    db.add_all(rows)
    db.commit()
    return len(rows)


def ensure_loaded(db: Session, path: Path = DEFAULT_CSV) -> int:
    """Load only when the table is empty (safe to call on every start)."""
    if db.scalar(select(func.count()).select_from(models.Forecast)):
        return 0
    return load_csv(db, path, replace=False)
