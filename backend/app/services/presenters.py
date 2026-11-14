from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import get_settings
from .pois import load_pois
from .priority import compute_priority
from .workflow import (
    CATEGORY_LABEL,
    PRIORITY_LABEL,
    STATUS_LABEL,
    STATUS_PROGRESS,
    root_of,
)


def age_days(created: datetime | None) -> float:
    if created is None:
        return 0.0
    if created.tzinfo is None:
        created = created.replace(tzinfo=UTC)
    return (datetime.now(UTC) - created).total_seconds() / 86400


def live_priority(root: models.Complaint, sla_days: float) -> dict:
    """Priority is recomputed on read so it keeps rising as an open issue ages."""
    poi = load_pois(get_settings().pois_json).proximity(root.lat, root.lon)
    return compute_priority(root.category, root.severity, root.report_count, age_days(root.created_at), sla_days, poi)


def serialize(
    db: Session,
    c: models.Complaint,
    sla_days: float,
    *,
    with_events: bool = False,
    with_reporter: bool = False,
) -> schemas.ComplaintOut:
    r = root_of(db, c)
    p = live_priority(r, sla_days)
    events = None
    if with_events:
        rows = db.scalars(
            select(models.ComplaintEvent)
            .where(models.ComplaintEvent.complaint_id == r.id)
            .order_by(models.ComplaintEvent.created_at, models.ComplaintEvent.id)
        ).all()
        events = [
            schemas.EventOut(
                status=e.status, status_label=STATUS_LABEL.get(e.status, e.status),
                note=e.note, actor=e.actor, created_at=e.created_at,
            )
            for e in rows
        ]
    reporter = None
    if with_reporter and c.user_id:
        u = db.get(models.User, c.user_id)
        reporter = u.full_name if u else None
    return schemas.ComplaintOut(
        id=c.id, created_at=c.created_at, title=c.title, note=c.note, address_text=c.address_text,
        lat=c.lat, lon=c.lon,
        category=r.category, category_label=CATEGORY_LABEL.get(r.category, r.category),
        severity=r.severity, description=r.description, confidence=r.confidence,
        ward_id=c.ward_id, ward_name=c.ward_name,
        status=r.status, status_label=STATUS_LABEL[r.status], progress=STATUS_PROGRESS[r.status],
        duplicate_of=c.duplicate_of, report_count=r.report_count,
        priority_score=p["score"], priority_level=p["level"], priority_label=PRIORITY_LABEL[p["level"]],
        priority_explain=p["explain"], has_photo=bool(c.image_path),
        reporter=reporter, events=events,
    )


def user_out(u: models.User) -> schemas.UserOut:
    return schemas.UserOut(
        id=u.id, full_name=u.full_name, email=u.email, phone=u.phone, address=u.address,
        pincode=u.pincode, role=u.role, department=u.department,
        department_label=CATEGORY_LABEL.get(u.department) if u.department else None,
    )
