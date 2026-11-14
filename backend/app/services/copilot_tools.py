"""Deterministic data tools for the Officer Copilot.

Design rules (why this is safe to leave running unattended):
- No free-form SQL and no LLM-written queries. Each tool is a fixed, parameterised function over our own tables.
- Every tool is scoped to the signed-in officer: a department officer can only see their own department, the commissioner sees all.
- Every result lists its sources (issue ids, wards) so an answer can always be checked.
- A tool that cannot answer returns an explicit abstention with a reason; it never guesses.
- Citizen-written text (titles) is flagged in `text_cols` so it is shown to the officer but never sent to an LLM (prompt-injection guard).
"""
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import models
from ..config import Settings
from .duplicates import haversine_m
from .pois import load_pois
from .presenters import age_days, live_priority
from .workflow import ACTIVE, CATEGORY_LABEL, PRIORITY_LABEL, STATUS_LABEL, can_act

CATEGORIES = [c for c in CATEGORY_LABEL if c != "unclear"]
LEVELS = ("critical", "high", "medium", "low")


class ScopeError(Exception):
    """The question is outside what this officer may see."""


@dataclass
class Ctx:
    db: Session
    user: models.User
    settings: Settings


@dataclass
class ToolResult:
    tool: str
    title: str = ""
    columns: list[str] = field(default_factory=list)
    rows: list[list] = field(default_factory=list)
    text_cols: list[str] = field(default_factory=list)  # columns that hold citizen-written text
    sources: list[dict] = field(default_factory=list)
    note: str = ""
    abstain: bool = False
    reason: str = ""
    facts: dict = field(default_factory=dict)  # small structured summary used by the answer writer and the eval

    def to_dict(self) -> dict:
        return {
            "tool": self.tool, "title": self.title, "columns": self.columns, "rows": self.rows, "sources": self.sources,
            "note": self.note, "abstain": self.abstain, "reason": self.reason, "facts": self.facts,
        }

    def llm_view(self) -> dict:
        """What an LLM may see: structured fields only, never citizen-written text."""
        keep = [i for i, c in enumerate(self.columns) if c not in self.text_cols]
        return {
            "tool": self.tool, "title": self.title, "columns": [self.columns[i] for i in keep],
            "rows": [[r[i] for i in keep] for r in self.rows[:15]], "note": self.note, "facts": self.facts,
        }


def abstain(tool: str, reason: str) -> ToolResult:
    return ToolResult(tool=tool, title="Cannot answer", abstain=True, reason=reason)


# --------------------------------------------------------------------------- helpers
def _masters(ctx: Ctx, category: str | None = None):
    q = select(models.Complaint).where(models.Complaint.duplicate_of.is_(None))
    if ctx.user.role == "officer":
        q = q.where(models.Complaint.category == ctx.user.department)
    if category:
        q = q.where(models.Complaint.category == category)
    return q


def _check_category(ctx: Ctx, category: str | None) -> str | None:
    if category in (None, "", "all"):
        return None
    if category not in CATEGORY_LABEL:
        raise ScopeError(f"I do not know a category called '{category}'. Categories: " + ", ".join(CATEGORY_LABEL[c] for c in CATEGORIES) + ".")
    if ctx.user.role == "officer" and category != ctx.user.department:
        raise ScopeError(f"You are signed in to the {CATEGORY_LABEL.get(ctx.user.department or '', 'your')} department, so I can only answer about that department.")
    return category


def _prio(ctx: Ctx, c: models.Complaint) -> dict:
    return live_priority(c, ctx.settings.sla_days)


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt


def _norm_name(s: str) -> str:
    import re
    return re.sub(r"[^a-z0-9 ]", "", re.sub(r"\([^)]*\)", "", s.lower())).strip()


@lru_cache
def ward_names(path: str) -> list[tuple[str | None, str, str]]:
    """(ward_id, ward_name, normalised name without the corporation suffix) for every ward in the loaded map (cached)."""
    import json
    from pathlib import Path

    feats = json.loads(Path(path).read_text(encoding="utf-8"))["features"]
    return [(f["properties"]["ward_id"], f["properties"]["ward_name"], _norm_name(f["properties"]["ward_name"])) for f in feats]


def _ward_matches(ctx: Ctx, text: str) -> list[tuple[str | None, str]]:
    """Wards (id, name) whose name contains the query, among wards that exist in the loaded ward map."""
    q = _norm_name(text)
    if len(q) < 3:
        return []
    hits = [(i, n) for i, n, nn in ward_names(ctx.settings.wards_geojson) if q in nn]
    exact = [h for h in hits if _norm_name(h[1]) == q]
    return (exact or hits)[:3]


# --------------------------------------------------------------------------- tools
def queue_summary(ctx: Ctx, category: str | None = None) -> ToolResult:
    category = _check_category(ctx, category)
    per: dict[str, Counter] = defaultdict(Counter)
    for c in ctx.db.scalars(_masters(ctx, category).where(models.Complaint.status.in_(ACTIVE))).all():
        lvl = _prio(ctx, c)["level"]
        per[c.category][lvl] += 1
        per[c.category]["active"] += 1
    rows = [[CATEGORY_LABEL[k], v["active"], v["critical"], v["high"], v["medium"], v["low"]] for k, v in per.items()]
    rows.sort(key=lambda r: (-r[2], -r[1]))
    tot = Counter()
    for v in per.values():
        tot.update(v)
    return ToolResult("queue_summary", "Open issues by department and priority", ["Department", "Open", "Fix immediately", "High", "Medium", "Low"], rows,
                      sources=[{"type": "category", "id": k} for k in per],
                      facts={"active_total": tot["active"], "critical_total": tot["critical"], "high_total": tot["high"]})


def top_wards(ctx: Ctx, category: str | None = None, metric: str = "open", limit: int = 5) -> ToolResult:
    category = _check_category(ctx, category)
    agg: dict[tuple, Counter] = defaultdict(Counter)
    top: dict[tuple, float] = defaultdict(float)
    for c in ctx.db.scalars(_masters(ctx, category).where(models.Complaint.status.in_(ACTIVE))).all():
        p = _prio(ctx, c)
        k = (c.ward_id, c.ward_name or "Unassigned")
        agg[k]["open"] += 1
        agg[k][p["level"]] += 1
        top[k] = max(top[k], p["score"])
    key = (lambda kv: (-kv[1]["critical"], -kv[1]["open"])) if metric == "critical" else (lambda kv: (-kv[1]["open"], -kv[1]["critical"]))
    ranked = sorted(agg.items(), key=key)[:limit]
    rows = [[k[1], v["open"], v["critical"], v["high"], round(top[k], 1)] for k, v in ranked]
    return ToolResult("top_wards", f"Wards with the most {'urgent' if metric == 'critical' else 'open'} issues", ["Ward", "Open", "Fix immediately", "High", "Top score"], rows,
                      sources=[{"type": "ward", "id": k[0], "name": k[1]} for k, _ in ranked],
                      facts={"top_ward": ranked[0][0][1] if ranked else None, "top_value": (ranked[0][1]["critical"] if metric == "critical" else ranked[0][1]["open"]) if ranked else 0,
                             "metric": metric, "wards_with_open_issues": len(agg)})


def overdue_issues(ctx: Ctx, category: str | None = None, min_days: float | None = None, limit: int = 10) -> ToolResult:
    category = _check_category(ctx, category)
    thr = ctx.settings.sla_days if min_days is None else min_days
    items = []
    for c in ctx.db.scalars(_masters(ctx, category).where(models.Complaint.status.in_(ACTIVE))).all():
        a = age_days(c.created_at)
        if a > thr:
            p = _prio(ctx, c)
            items.append((LEVELS.index(p["level"]), -a, c, p))
    items.sort(key=lambda t: (t[0], t[1]))
    rows = [[c.id, c.title, CATEGORY_LABEL[c.category], c.ward_name or "-", round(-neg, 1), PRIORITY_LABEL[p["level"]], c.report_count] for _, neg, c, p in items[:limit]]
    return ToolResult("overdue_issues", f"Open issues older than {thr:g} days", ["Issue", "Title", "Department", "Ward", "Age (days)", "Priority", "Reports"], rows, text_cols=["Title"],
                      sources=[{"type": "complaint", "id": r[0]} for r in rows], facts={"overdue_total": len(items), "threshold_days": thr},
                      note=f"{len(items)} open issue(s) are older than {thr:g} days; showing {len(rows)}.")


def issue_lookup(ctx: Ctx, id: int) -> ToolResult:
    c = ctx.db.get(models.Complaint, id)
    if c is None:
        return abstain("issue_lookup", f"There is no issue #{id}.")
    root = ctx.db.get(models.Complaint, c.duplicate_of) if c.duplicate_of else c
    if not can_act(ctx.user, root):
        raise ScopeError("That issue belongs to another department.")
    p = _prio(ctx, root)
    rows = [["Issue", f"#{root.id}"], ["Title", root.title], ["Department", CATEGORY_LABEL[root.category]], ["Status", STATUS_LABEL[root.status]],
            ["Ward", root.ward_name or "-"], ["Reports", root.report_count], ["Severity (1-5)", root.severity], ["Age (days)", round(age_days(root.created_at), 1)],
            ["Priority", f"{PRIORITY_LABEL[p['level']]} ({p['score']})"]]
    rows += [[f"Priority term: {k}", v] for k, v in p["explain"].items()]
    return ToolResult("issue_lookup", f"Issue #{root.id}", ["Field", "Value"], rows, text_cols=["Value"], sources=[{"type": "complaint", "id": root.id}],
                      facts={"id": root.id, "status": root.status, "priority": p["level"], "score": p["score"], "reports": root.report_count})


def sensitive_places(ctx: Ctx, id: int, radius_m: float = 500.0) -> ToolResult:
    c = ctx.db.get(models.Complaint, id)
    if c is None:
        return abstain("sensitive_places", f"There is no issue #{id}.")
    root = ctx.db.get(models.Complaint, c.duplicate_of) if c.duplicate_of else c
    if not can_act(ctx.user, root):
        raise ScopeError("That issue belongs to another department.")
    idx = load_pois(ctx.settings.pois_json)
    near = sorted(((haversine_m(root.lat, root.lon, la, lo), kind) for la, lo, kind in idx.pois), key=lambda t: t[0])
    near = [(d, k) for d, k in near if d <= radius_m][:8]
    rows = [[k, round(d)] for d, k in near]
    return ToolResult("sensitive_places", f"Schools and hospitals within {radius_m:.0f} m of issue #{root.id}", ["Type", "Distance (m)"], rows,
                      sources=[{"type": "complaint", "id": root.id}], facts={"count": len(rows), "nearest_m": rows[0][1] if rows else None},
                      note="Source: OpenStreetMap (may be incomplete)." if rows else "None found in OpenStreetMap within that distance (the map may be incomplete).")


def ward_profile(ctx: Ctx, ward: str) -> ToolResult:
    hits = _ward_matches(ctx, ward or "")
    if not hits:
        return abstain("ward_profile", f"I could not find a ward matching '{ward}'.")
    rows, srcs = [], []
    for wid, wname in hits:
        ms = ctx.db.scalars(_masters(ctx).where(models.Complaint.ward_id == wid)).all()
        act = [c for c in ms if c.status in ACTIVE]
        crit = sum(1 for c in act if _prio(ctx, c)["level"] == "critical")
        oldest = max((age_days(c.created_at) for c in act), default=0.0)
        topcat = Counter(CATEGORY_LABEL[c.category] for c in act).most_common(1)
        rows.append([wname, len(act), crit, sum(1 for c in ms if c.status == "resolved"), sum(1 for c in ms if c.status == "rejected"), round(oldest, 1), topcat[0][0] if topcat else "-"])
        srcs.append({"type": "ward", "id": wid, "name": wname})
    return ToolResult("ward_profile", "Ward profile", ["Ward", "Open", "Fix immediately", "Resolved", "Rejected", "Oldest open (days)", "Main category"], rows, sources=srcs,
                      facts={"wards": [r[0] for r in rows], "open": rows[0][1], "critical": rows[0][2]})


def forecast(ctx: Ctx, category: str | None = None, ward: str | None = None, limit: int = 5) -> ToolResult:
    category = _check_category(ctx, category)
    q = select(models.Forecast)
    if ctx.user.role == "officer":
        q = q.where(models.Forecast.category == ctx.user.department)
    if category:
        q = q.where(models.Forecast.category == category)
    rows_db = ctx.db.scalars(q).all()
    if ward:
        ids = {w[0] for w in _ward_matches(ctx, ward)}
        rows_db = [r for r in rows_db if r.ward_id in ids]
        if not ids:
            return abstain("forecast", f"I could not find a ward matching '{ward}'.")
    if not rows_db:
        return abstain("forecast", "No forecast has been loaded for this selection. An administrator must run scripts/build_forecast.py.")
    rows_db.sort(key=lambda r: -r.expected_total)
    top = rows_db[:limit]
    rows = [[r.ward_name, CATEGORY_LABEL.get(r.category, r.category), round(r.expected_total, 1), r.horizon_weeks] for r in top]
    return ToolResult("forecast", "Expected new complaints", ["Ward", "Department", "Expected complaints", "Weeks ahead"], rows,
                      sources=[{"type": "ward", "id": r.ward_id, "name": r.ward_name} for r in top],
                      note=f"Method: {top[0].method}. {top[0].note}", facts={"top_ward": top[0].ward_name, "method": top[0].method})


def status_breakdown(ctx: Ctx, category: str | None = None) -> ToolResult:
    category = _check_category(ctx, category)
    cnt = Counter(c.status for c in ctx.db.scalars(_masters(ctx, category)).all())
    total = sum(cnt.values())
    rows = [[STATUS_LABEL[s], cnt[s], f"{(100 * cnt[s] / total):.0f}%" if total else "0%"] for s in ("submitted", "approved", "in_progress", "resolved", "rejected")]
    closed = cnt["resolved"] + cnt["rejected"]
    return ToolResult("status_breakdown", "Issues by status", ["Status", "Issues", "Share"], rows, sources=[{"type": "category", "id": category or "all"}],
                      facts={"total": total, "resolved": cnt["resolved"], "rejected": cnt["rejected"], "resolved_share_of_closed": round(cnt["resolved"] / closed, 2) if closed else None})


def trend(ctx: Ctx, days: int = 14, category: str | None = None) -> ToolResult:
    category = _check_category(ctx, category)
    since = datetime.now(UTC) - timedelta(days=days)
    per: Counter = Counter()
    for c in ctx.db.scalars(_masters(ctx, category)).all():
        if _utc(c.created_at) >= since:
            per[_utc(c.created_at).date().isoformat()] += 1
    rows = [[d, per[d]] for d in sorted(per)]
    return ToolResult("trend", f"New issues per day, last {days} days", ["Date", "New issues"], rows, sources=[{"type": "category", "id": category or "all"}],
                      facts={"total_new": sum(per.values()), "days": days}, note=f"{sum(per.values())} new issue(s) in the last {days} days.")


def resolution_time(ctx: Ctx, category: str | None = None) -> ToolResult:
    category = _check_category(ctx, category)
    per: dict[str, list[float]] = defaultdict(list)
    for c in ctx.db.scalars(_masters(ctx, category).where(models.Complaint.status == "resolved")).all():
        ev = ctx.db.scalars(select(models.ComplaintEvent).where(models.ComplaintEvent.complaint_id == c.id)).all()
        start = min((_utc(e.created_at) for e in ev if e.status == "submitted"), default=None)
        end = max((_utc(e.created_at) for e in ev if e.status == "resolved"), default=None)
        if start and end and end >= start:
            per[c.category].append((end - start).total_seconds() / 86400)
    n = sum(len(v) for v in per.values())
    if n < 5:
        return abstain("resolution_time", f"Only {n} resolved issue(s) have recorded start and finish times, which is too few to give a reliable figure.")
    rows = [[CATEGORY_LABEL[k], len(v), round(statistics.median(v), 1), round(sorted(v)[int(0.9 * (len(v) - 1))], 1)] for k, v in per.items() if len(v) >= 1]
    rows.sort(key=lambda r: -r[1])
    return ToolResult("resolution_time", "Time from report to resolution in this system", ["Department", "Resolved issues", "Median days", "90th percentile days"], rows,
                      sources=[{"type": "category", "id": category or "all"}], facts={"resolved_with_times": n})


# --------------------------------------------------------------------------- registry
TOOLS = {
    "queue_summary": (queue_summary, "How many open issues exist, by department and priority level. args: category (optional)."),
    "top_wards": (top_wards, "Wards with the most open or most urgent issues. args: category (optional), metric ('open' or 'critical'), limit (1-10)."),
    "overdue_issues": (overdue_issues, "Open issues older than the deadline. args: category (optional), min_days (optional number), limit (1-10)."),
    "issue_lookup": (issue_lookup, "Details and priority breakdown of one issue. args: id (issue number, required)."),
    "sensitive_places": (sensitive_places, "Schools and hospitals near one issue. args: id (issue number, required)."),
    "ward_profile": (ward_profile, "Open, urgent, resolved and rejected counts for one ward. args: ward (ward name, required)."),
    "forecast": (forecast, "Expected new complaints in coming weeks (from a loaded forecast table). args: category (optional), ward (optional), limit (1-10)."),
    "status_breakdown": (status_breakdown, "Issues by status (submitted, approved, in progress, done, rejected). args: category (optional)."),
    "trend": (trend, "New issues per day over the last days. args: days (1-60), category (optional)."),
    "resolution_time": (resolution_time, "Typical time from report to resolution recorded in this system. args: category (optional)."),
}
_ALLOWED = {
    "queue_summary": {"category"}, "top_wards": {"category", "metric", "limit"}, "overdue_issues": {"category", "min_days", "limit"},
    "issue_lookup": {"id"}, "sensitive_places": {"id"}, "ward_profile": {"ward"}, "forecast": {"category", "ward", "limit"},
    "status_breakdown": {"category"}, "trend": {"days", "category"}, "resolution_time": {"category"},
}


def clean_args(name: str, args: dict | None) -> dict:
    """Keep only known args and coerce/clamp them: model-supplied or rule-extracted values are never trusted as given."""
    out: dict = {}
    for k, v in (args or {}).items():
        if k not in _ALLOWED[name] or v in (None, ""):
            continue
        try:
            if k == "category":
                out[k] = str(v).strip().lower()
            elif k == "metric":
                out[k] = "critical" if str(v).strip().lower() == "critical" else "open"
            elif k == "limit":
                out[k] = max(1, min(10, int(v)))
            elif k == "days":
                out[k] = max(1, min(60, int(v)))
            elif k == "id":
                out[k] = int(v)
            elif k == "min_days":
                out[k] = max(0.0, min(365.0, float(v)))
            elif k == "ward":
                out[k] = str(v).strip()[:60]
        except (TypeError, ValueError):
            continue
    return out


def run_tool(ctx: Ctx, name: str, args: dict | None) -> ToolResult:
    if name not in TOOLS:
        return abstain(name, "That is not something I can look up.")
    a = clean_args(name, args)
    if name in ("issue_lookup", "sensitive_places") and "id" not in a:
        return abstain(name, "Tell me the issue number, for example 'issue 42'.")
    if name == "ward_profile" and "ward" not in a:
        return abstain(name, "Tell me which ward.")
    try:
        return TOOLS[name][0](ctx, **a)
    except ScopeError as e:
        return abstain(name, str(e))
