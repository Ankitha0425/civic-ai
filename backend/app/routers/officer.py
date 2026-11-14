from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .. import models, schemas
from ..config import Settings, get_settings
from ..db import get_db
from ..security import require_commissioner, require_officer
from ..services.presenters import live_priority, serialize
from ..services.workflow import (
    ACTIVE,
    CATEGORY_LABEL,
    PRIORITY_LABEL,
    STATUS_LABEL,
    add_event,
    apply_transition,
    can_act,
    notify,
)

router = APIRouter(prefix="/api/v1/officer", tags=["officer"])

PRIORITY_RANK = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def _scoped_masters(db: Session, officer: models.User):
    """Master tickets this officer may see: all for the commissioner, own department otherwise."""
    q = select(models.Complaint).where(models.Complaint.duplicate_of.is_(None))
    if officer.role == "officer":
        q = q.where(models.Complaint.category == officer.department)
    return q


@router.get("/categories", response_model=list[schemas.CategoryCount])
def category_counts(
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    rows = db.scalars(_scoped_masters(db, officer)).all()
    out: dict[str, schemas.CategoryCount] = {}
    for c in rows:
        o = out.setdefault(
            c.category,
            schemas.CategoryCount(category=c.category, label=CATEGORY_LABEL[c.category], total=0, active=0, fix_immediately=0),
        )
        o.total += 1
        if c.status in ACTIVE:
            o.active += 1
            if live_priority(c, settings.sla_days)["level"] == "critical":
                o.fix_immediately += 1
    if officer.role == "officer" and officer.department and officer.department not in out:
        out[officer.department] = schemas.CategoryCount(
            category=officer.department, label=CATEGORY_LABEL[officer.department], total=0, active=0, fix_immediately=0
        )
    return sorted(out.values(), key=lambda x: (-x.fix_immediately, -x.active))


@router.get("/complaints", response_model=list[schemas.ComplaintOut])
def list_complaints(
    category: str | None = None,
    ward_id: str | None = None,
    status: str | None = Query(None, description="a status, or 'active' for submitted/approved/in_progress"),
    priority: str | None = Query(None, description="critical | high | medium | low"),
    q: str | None = Query(None, max_length=100),
    sort: str = Query("priority", pattern="^(priority|newest|oldest)$"),
    limit: int = Query(200, ge=1, le=500),
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    if status and status != "active" and status not in STATUS_LABEL:
        raise HTTPException(422, "unknown status")
    if priority and priority not in PRIORITY_LABEL:
        raise HTTPException(422, "unknown priority")
    stmt = _scoped_masters(db, officer)
    if category:
        stmt = stmt.where(models.Complaint.category == category)
    if ward_id:
        stmt = stmt.where(models.Complaint.ward_id == ward_id)
    if status == "active":
        stmt = stmt.where(models.Complaint.status.in_(ACTIVE))
    elif status:
        stmt = stmt.where(models.Complaint.status == status)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                models.Complaint.title.ilike(like),
                models.Complaint.note.ilike(like),
                models.Complaint.description.ilike(like),
                models.Complaint.ward_name.ilike(like),
                models.Complaint.address_text.ilike(like),
            )
        )
    items = [serialize(db, c, settings.sla_days, with_reporter=True) for c in db.scalars(stmt).all()]
    if priority:  # priority is computed live, so it is filtered after serialising
        items = [i for i in items if i.priority_level == priority]
    if sort == "priority":
        items.sort(key=lambda i: (PRIORITY_RANK[i.priority_level], -i.priority_score))
    else:
        items.sort(key=lambda i: i.created_at, reverse=(sort == "newest"))
    return items[:limit]


@router.get("/wards", response_model=list[schemas.WardSummary])
def ward_summaries(
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    rows = db.scalars(_scoped_masters(db, officer).where(models.Complaint.status.in_(ACTIVE))).all()
    agg: dict[tuple, dict] = {}
    for c in rows:
        p = live_priority(c, settings.sla_days)
        a = agg.setdefault((c.ward_id, c.ward_name), {"n": 0, "cats": {}, "top": 0.0, "lvl": "low"})
        a["n"] += 1
        a["cats"][c.category] = a["cats"].get(c.category, 0) + 1
        if p["score"] >= a["top"]:
            a["top"], a["lvl"] = p["score"], p["level"]
    out = [
        schemas.WardSummary(
            ward_id=k[0], ward_name=k[1], open_issues=a["n"], by_category=a["cats"],
            top_priority_score=a["top"], top_priority_level=a["lvl"], top_priority_label=PRIORITY_LABEL[a["lvl"]],
        )
        for k, a in agg.items()
    ]
    return sorted(out, key=lambda w: (PRIORITY_RANK[w.top_priority_level], -w.top_priority_score))


def _get_master(db: Session, cid: int, officer: models.User) -> models.Complaint:
    c = db.get(models.Complaint, cid)
    if not c:
        raise HTTPException(404, "not found")
    if c.duplicate_of:
        c = db.get(models.Complaint, c.duplicate_of)
    if not can_act(officer, c):
        raise HTTPException(403, "this issue belongs to another department")
    return c


@router.post("/complaints/{cid}/transition", response_model=schemas.ComplaintOut)
def transition(
    cid: int,
    body: schemas.TransitionIn,
    officer: models.User = Depends(require_officer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    master = _get_master(db, cid, officer)
    try:
        apply_transition(db, master, body.status, body.note, officer)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None
    db.commit()
    return serialize(db, master, settings.sla_days, with_events=True, with_reporter=True)


@router.patch("/complaints/{cid}/category", response_model=schemas.ComplaintOut)
def recategorise(
    cid: int,
    body: schemas.CategoryIn,
    officer: models.User = Depends(require_commissioner),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Commissioner re-routes an issue (fixes AI mistakes, triages 'unclear')."""
    if body.category not in CATEGORY_LABEL or body.category == "unclear":
        raise HTTPException(422, "unknown category")
    master = _get_master(db, cid, officer)
    old = master.category
    master.category = body.category
    for d in db.scalars(select(models.Complaint).where(models.Complaint.duplicate_of == master.id)).all():
        d.category = body.category
    add_event(db, master, master.status, f"Re-routed from {CATEGORY_LABEL[old]} to {CATEGORY_LABEL[body.category]}", officer.full_name)
    notify(db, master.user_id, master.id, f"Issue #{master.id} was routed to the {CATEGORY_LABEL[body.category]} department.")
    db.commit()
    return serialize(db, master, settings.sla_days, with_events=True, with_reporter=True)
