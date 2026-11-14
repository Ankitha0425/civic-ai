"""Status workflow, labels, events and in-app notifications."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models

CATEGORY_LABEL = {
    "road": "Roads & Potholes",
    "streetlight": "Street Lighting",
    "water_supply": "Water Supply",
    "drainage": "Drainage & Sewage",
    "garbage": "Solid Waste",
    "other": "General",
    "unclear": "Pending triage",
}
STATUS_LABEL = {
    "submitted": "Submitted",
    "approved": "Approved",
    "in_progress": "Work in progress",
    "resolved": "Done",
    "rejected": "Rejected",
}
STATUS_PROGRESS = {"submitted": 10, "approved": 35, "in_progress": 65, "resolved": 100, "rejected": 0}
PRIORITY_LABEL = {
    "critical": "Fix immediately",
    "high": "High priority",
    "medium": "Medium priority",
    "low": "Low priority",
}
TRANSITIONS = {
    "submitted": {"approved", "rejected"},
    "approved": {"in_progress", "rejected"},
    "in_progress": {"resolved"},
}
ACTIVE = ("submitted", "approved", "in_progress")
CLOSED = ("resolved", "rejected")


def root_of(db: Session, c: models.Complaint) -> models.Complaint:
    return db.get(models.Complaint, c.duplicate_of) if c.duplicate_of else c


def add_event(db: Session, c: models.Complaint, status: str, note: str, actor: str = "System") -> None:
    db.add(models.ComplaintEvent(complaint_id=c.id, status=status, note=note, actor=actor))


def notify(db: Session, user_id: int | None, complaint_id: int | None, message: str) -> None:
    if user_id:
        db.add(models.Notification(user_id=user_id, complaint_id=complaint_id, message=message[:400]))


def can_act(officer: models.User, c: models.Complaint) -> bool:
    return officer.role == "commissioner" or (officer.role == "officer" and officer.department == c.category)


def apply_transition(
    db: Session, master: models.Complaint, new_status: str, note: str, actor: models.User
) -> None:
    """Move a master ticket to new_status; linked duplicate reports follow it. Raises ValueError."""
    if new_status not in TRANSITIONS.get(master.status, set()):
        raise ValueError(f"cannot move from '{master.status}' to '{new_status}'")
    note = (note or "").strip()
    if new_status == "rejected" and len(note) < 5:
        raise ValueError("a reason (at least 5 characters) is required to reject")

    dups = db.scalars(select(models.Complaint).where(models.Complaint.duplicate_of == master.id)).all()
    master.status = new_status
    for d in dups:
        d.status = new_status
    add_event(db, master, new_status, note, f"{actor.full_name} ({CATEGORY_LABEL.get(actor.department or '', 'Commissioner')})")

    msg = f"Issue #{master.id} \"{master.title}\": {STATUS_LABEL[new_status]}."
    if note:
        msg += f" {note}"
    for target in [master, *dups]:
        notify(db, target.user_id, target.id, msg)
