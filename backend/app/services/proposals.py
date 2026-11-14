"""Copilot proposals: suggested actions that only happen after a human approves them.

Kinds
- escalate: an open issue is past the deadline and high or critical priority -> on approval it is flagged to the commissioner's office
- reroute : an issue is 'unclear' or low-confidence and a keyword check suggests another department -> on approval (commissioner only) it is re-routed
Generation is rule-based and idempotent; nothing here calls an LLM.
"""
from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from .. import models
from .classifier import MockClassifier
from .copilot_tools import Ctx, _masters, _prio
from .presenters import age_days
from .workflow import ACTIVE, CATEGORY_LABEL, PRIORITY_LABEL, add_event, can_act, notify

COOLDOWN = timedelta(days=7)  # do not re-propose the same action on the same issue within a week of a decision


def generate(ctx: Ctx) -> int:
    """Create new proposals in the caller's scope. Returns how many were created."""
    now = datetime.now(UTC)
    made = 0
    existing = ctx.db.scalars(select(models.CopilotProposal)).all()

    def recent(kind: str, cid: int) -> bool:
        for e in existing:
            if e.complaint_id == cid and e.kind == kind:
                if e.status == "pending":
                    return True
                at = e.decided_at.replace(tzinfo=UTC) if e.decided_at and e.decided_at.tzinfo is None else e.decided_at
                if at and now - at < COOLDOWN:
                    return True
        return False

    for c in ctx.db.scalars(_masters(ctx).where(models.Complaint.status.in_(ACTIVE))).all():
        p = _prio(ctx, c)
        a = age_days(c.created_at)
        if a > ctx.settings.sla_days and p["level"] in ("critical", "high") and not recent("escalate", c.id):
            ctx.db.add(models.CopilotProposal(
                kind="escalate", complaint_id=c.id, category=c.category, payload={"priority": p["level"], "age_days": round(a, 1)},
                reason=f"Open {a:.0f} days (deadline {ctx.settings.sla_days:g}), {PRIORITY_LABEL[p['level']]} (score {p['score']}), {c.report_count} report(s).",
            ))
            made += 1
        if ctx.user.role == "commissioner" and c.status == "submitted" and (c.category == "unclear" or c.confidence < 0.4) and not recent("reroute", c.id):
            guess = MockClassifier().classify(None, None, f"{c.title}. {c.note}").category
            if guess not in ("unclear", c.category):
                ctx.db.add(models.CopilotProposal(
                    kind="reroute", complaint_id=c.id, category=c.category, payload={"suggested_category": guess},
                    reason=f"Filed as {CATEGORY_LABEL[c.category]} with low confidence ({c.confidence:.2f}); the wording points to {CATEGORY_LABEL[guess]}.",
                ))
                made += 1
    ctx.db.commit()
    return made


def visible(ctx: Ctx, status: str | None = "pending") -> list[models.CopilotProposal]:
    q = select(models.CopilotProposal).order_by(models.CopilotProposal.created_at.desc(), models.CopilotProposal.id.desc())
    if status:
        q = q.where(models.CopilotProposal.status == status)
    rows = ctx.db.scalars(q).all()
    if ctx.user.role == "officer":
        rows = [r for r in rows if r.kind == "escalate" and r.category == ctx.user.department]
    # most useful first: re-routes, then critical before high, then the oldest
    rows.sort(key=lambda r: (r.kind != "reroute", r.payload.get("priority") != "critical", -float(r.payload.get("age_days", 0))))
    return rows[:100]


def decide(ctx: Ctx, pid: int, approve: bool, note: str = "") -> models.CopilotProposal:
    """Apply or dismiss a proposal. Raises PermissionError / LookupError / ValueError for the router to map to HTTP codes."""
    pr = ctx.db.get(models.CopilotProposal, pid)
    if pr is None:
        raise LookupError("proposal not found")
    c = ctx.db.get(models.Complaint, pr.complaint_id)
    if c is None or not can_act(ctx.user, c):
        raise PermissionError("this proposal belongs to another department")
    if pr.kind == "reroute" and ctx.user.role != "commissioner":
        raise PermissionError("only the commissioner can re-route issues")
    if pr.status != "pending":
        raise ValueError("this proposal was already decided")
    actor = f"{ctx.user.full_name} ({CATEGORY_LABEL.get(ctx.user.department or '', 'Commissioner')})"
    if approve:
        if pr.kind == "escalate":
            add_event(ctx.db, c, c.status, f"Escalated to the commissioner's office (Copilot suggestion approved). {pr.reason} {note}".strip(), actor)
            for boss in ctx.db.scalars(select(models.User).where(models.User.role == "commissioner", models.User.is_active.is_(True))).all():
                notify(ctx.db, boss.id, c.id, f"Escalated: issue #{c.id} \"{c.title}\". {pr.reason}")
            notify(ctx.db, c.user_id, c.id, f"Your issue #{c.id} has been escalated to senior officers because it is taking too long.")
        elif pr.kind == "reroute":
            new = pr.payload.get("suggested_category")
            if new not in CATEGORY_LABEL or new == "unclear":
                raise ValueError("invalid suggested category")
            old = c.category
            c.category = new
            for d in ctx.db.scalars(select(models.Complaint).where(models.Complaint.duplicate_of == c.id)).all():
                d.category = new
            add_event(ctx.db, c, c.status, f"Re-routed from {CATEGORY_LABEL[old]} to {CATEGORY_LABEL[new]} (Copilot suggestion approved)", actor)
            notify(ctx.db, c.user_id, c.id, f"Issue #{c.id} was routed to the {CATEGORY_LABEL[new]} department.")
    pr.status = "approved" if approve else "rejected"
    pr.decided_by = ctx.user.full_name
    pr.decided_at = datetime.now(UTC)
    ctx.db.commit()
    return pr
