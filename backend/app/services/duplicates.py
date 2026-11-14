import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Complaint


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def find_master(db: Session, lat: float, lon: float, category: str, radius_m: float) -> Complaint | None:
    """Nearest open master ticket of the same category within radius_m, else None.

    Skips 'unclear' (never merge things we could not classify).
    Linear scan is fine for the MVP; move to PostGIS ST_DWithin later.
    """
    if category in ("unclear",):
        return None
    rows = db.scalars(
        select(Complaint).where(
            Complaint.category == category,
            Complaint.status.notin_(("resolved", "rejected")),
            Complaint.duplicate_of.is_(None),
        )
    ).all()
    best, best_d = None, radius_m
    for c in rows:
        d = haversine_m(lat, lon, c.lat, c.lon)
        if d <= best_d:
            best, best_d = c, d
    return best
