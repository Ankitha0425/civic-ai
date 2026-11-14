"""Daily briefing: deterministic, generated lazily on the first request of the day and stored (no cron needed, no LLM needed)."""
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .. import models
from .copilot_tools import (
    Ctx,
    forecast,
    overdue_issues,
    queue_summary,
    top_wards,
    trend,
)
from .workflow import CATEGORY_LABEL


def _scope(ctx: Ctx) -> str:
    return ctx.user.department if ctx.user.role == "officer" and ctx.user.department else "all"


def build(ctx: Ctx) -> tuple[dict, str]:
    q = queue_summary(ctx)
    tw = top_wards(ctx, metric="critical", limit=3)
    od = overdue_issues(ctx, limit=3)
    new = trend(ctx, days=1)
    fc = forecast(ctx, limit=3)
    pending = ctx.db.scalars(select(models.CopilotProposal).where(models.CopilotProposal.status == "pending")).all()
    pending = [p for p in pending if ctx.user.role == "commissioner" or (p.kind == "escalate" and p.category == ctx.user.department)]
    content = {
        "active_total": q.facts["active_total"], "critical_total": q.facts["critical_total"], "overdue_total": od.facts["overdue_total"],
        "new_last_24h": new.facts["total_new"], "pending_proposals": len(pending),
        "urgent_wards": [{"ward": r[0], "fix_immediately": r[2], "open": r[1]} for r in tw.rows],
        "forecast": None if fc.abstain else {"rows": fc.rows, "note": fc.note},
    }
    where = CATEGORY_LABEL.get(ctx.user.department or "", "all departments")
    parts = [f"{where}: {content['active_total']} open issues, {content['critical_total']} to fix immediately, {content['overdue_total']} past the {ctx.settings.sla_days:g}-day deadline; {content['new_last_24h']} new in the last 24 hours."]
    if content["urgent_wards"] and content["urgent_wards"][0]["fix_immediately"]:
        parts.append("Most urgent wards: " + ", ".join(f"{w['ward']} ({w['fix_immediately']})" for w in content["urgent_wards"] if w["fix_immediately"]) + ".")
    if content["pending_proposals"]:
        parts.append(f"{content['pending_proposals']} Copilot suggestion(s) are waiting for your decision.")
    if content["forecast"]:
        r = content["forecast"]["rows"][0]
        parts.append(f"Expected to be busiest: {r[0]} ({r[1]}), about {r[2]} complaints in {r[3]} weeks.")
    return content, " ".join(parts)


def get_or_create(ctx: Ctx, refresh: bool = False) -> models.Briefing:
    scope, today = _scope(ctx), datetime.now(UTC).date()
    row = ctx.db.scalar(select(models.Briefing).where(models.Briefing.scope == scope, models.Briefing.day == today))
    if row and not refresh:
        return row
    content, text = build(ctx)
    if row:
        row.content, row.text, row.created_at = content, text, datetime.now(UTC)
    else:
        row = models.Briefing(scope=scope, day=today, content=content, text=text)
        ctx.db.add(row)
    try:
        ctx.db.commit()
    except IntegrityError:  # two first requests of the day raced: keep the winner
        ctx.db.rollback()
        row = ctx.db.scalar(select(models.Briefing).where(models.Briefing.scope == scope, models.Briefing.day == today))
    return row
