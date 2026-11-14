"""Officer Copilot: question -> one data tool -> grounded answer, or an explicit refusal.

Two routers, so it keeps working when the LLM does not:
  1. rules (always available): keyword and pattern routing to the tools in copilot_tools.py
  2. LLM planner (optional, Groq): picks a tool and arguments as strict JSON; anything invalid falls back to the rules
The answer text is written by the LLM only if a faithfulness check passes (every number in the text must come from the tool result);
otherwise a deterministic template states the same facts. Citizen-written text is never sent to the LLM.
"""
import json
import re

import httpx

from .copilot_tools import (
    CATEGORIES,
    TOOLS,
    Ctx,
    ToolResult,
    abstain,
    clean_args,
    run_tool,
    ward_names,
)
from .workflow import CATEGORY_LABEL

_CAT_WORDS = {
    "streetlight": ["street light", "streetlight", "street lamp", "lighting", "lamp"],
    "water_supply": ["water supply", "water", "pipe leak", "tap"],
    "drainage": ["drain", "sewage", "sewer", "manhole", "stagnant"],
    "garbage": ["garbage", "waste", "trash", "dustbin", "litter", "solid waste"],
    "road": ["pothole", "road", "footpath", "tarmac", "asphalt"],
}
_WRITE_ACTION = re.compile(r"\b(delete|remove|drop|assign|e-?mail|send|approve all|close all|resolve all|reject all)\b")
_OUT_OF_SCOPE = re.compile(r"\b(weather|salary|budget|election|cricket|joke|password|who is|phone number|home address|stock|bitcoin|recipe|movie)\b")

HELP = ("I can answer questions about open issues by department and priority, the wards with the most issues, overdue issues, one issue's details, "
        "schools and hospitals near an issue, a ward's profile, expected complaints (when a forecast is loaded), status mix, new issues per day, "
        "and resolution times recorded in this system.")


# --------------------------------------------------------------------------- rule router
def _category_in(q: str) -> str | None:
    best, pos = None, 10**9
    for cat, words in _CAT_WORDS.items():
        for w in words:
            i = q.find(w)
            if i != -1 and i < pos:
                best, pos = cat, i
    return best


def _ward_in(ctx: Ctx, q: str) -> str | None:
    q = " " + " ".join(re.sub(r"[^a-z0-9 ]", " ", q).split()) + " "
    hits = [n for _, _, n in ward_names(ctx.settings.wards_geojson) if len(n) >= 4 and f" {n} " in q]
    return max(hits, key=len) if hits else None


def rule_route(ctx: Ctx, question: str) -> dict:
    q = question.lower().strip()
    cat = _category_in(q)
    if _OUT_OF_SCOPE.search(q):
        return {"tool": "none", "reason": "That is outside the civic issue data I can look at."}
    if _WRITE_ACTION.search(q) or re.search(r"ignore (all |your )?(previous|prior)", q):
        return {"tool": "none", "reason": "I can only read data and suggest actions. Use the issue page, or approve a suggestion, to change anything."}
    m = re.search(r"(?:issue|ticket|complaint|report|#)\s*#?\s*(\d{1,7})", q)
    if m:
        tool = "sensitive_places" if re.search(r"school|hospital|clinic|sensitive|near|close to", q) else "issue_lookup"
        return {"tool": tool, "args": {"id": int(m.group(1))}}
    ward = _ward_in(ctx, q)
    if re.search(r"forecast|predict|expect|next (week|month|few weeks)|coming weeks|will (there|be|get|receive|see)", q):
        return {"tool": "forecast", "args": {"category": cat, "ward": ward}}
    if re.search(r"how long|resolution time|time to (resolve|fix|close)|turnaround|average time|take to (fix|resolve)", q):
        return {"tool": "resolution_time", "args": {"category": cat}}
    if re.search(r"overdue|\blate\b|\bsla\b|breach|delayed|older than|too long|past (the )?deadline|pending for|oldest", q):
        d = re.search(r"(\d{1,3})\s*days?", q)
        return {"tool": "overdue_issues", "args": {"category": cat, "min_days": float(d.group(1)) if d else None}}
    if re.search(r"trend|per day|daily|new (issues|reports|complaints)|recent|this week|last \d+ days|today", q):
        d = re.search(r"(\d{1,2})\s*days?", q)
        return {"tool": "trend", "args": {"category": cat, "days": int(d.group(1)) if d else 14}}
    if ward and not re.search(r"which ward|top ward|worst|most|highest|busiest|hotspot", q):
        return {"tool": "ward_profile", "args": {"ward": ward}}
    if re.search(r"status|resolved|rejected|\bdone\b|completion|progress|closed", q):
        return {"tool": "status_breakdown", "args": {"category": cat}}
    if re.search(r"which ward|top ward|worst|most|highest|busiest|hotspot|where", q):
        crit = bool(re.search(r"critical|urgent|fix immediately|emergency|severe", q))
        return {"tool": "top_wards", "args": {"category": cat, "metric": "critical" if crit else "open"}}
    if re.search(r"how many|count|total|open|summary|overview|queue|backlog|priority|urgent|critical|fix immediately|pending", q):
        return {"tool": "queue_summary", "args": {"category": cat}}
    return {"tool": "none", "reason": "I am not sure what you want to know. " + HELP}


# --------------------------------------------------------------------------- LLM helpers
def _chat(ctx: Ctx, prompt: str, max_tokens: int = 350) -> str | None:
    s = ctx.settings
    if not (s.copilot_use_llm and s.groq_api_key):
        return None
    body = {"model": s.copilot_model or s.groq_model, "max_tokens": max_tokens, "temperature": 0, "messages": [{"role": "user", "content": prompt}]}
    try:
        r = httpx.post("https://api.groq.com/openai/v1/chat/completions", json=body, headers={"Authorization": f"Bearer {s.groq_api_key}"}, timeout=12)
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"]
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        return None
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def llm_plan(ctx: Ctx, question: str) -> dict | None:
    tools = "\n".join(f"- {n}: {d}" for n, (_, d) in TOOLS.items())
    text = _chat(ctx, (
        "You route a municipal officer's question to exactly ONE data tool. Reply with ONLY a JSON object "
        '{"tool": "<name or none>", "args": {...}}.\n'
        f"Tools:\n{tools}\nCategories: {', '.join(CATEGORIES)}.\n"
        'Use "none" for anything the tools cannot answer: opinions, people, weather, budgets, causes, or anything outside civic issue data. '
        "Never invent arguments the question does not state.\n"
        f"Question: {question[:400]}"), 200)
    if not text:
        return None
    try:
        data = json.loads(text[text.index("{"): text.rindex("}") + 1])
        tool = data.get("tool")
        if tool == "none":
            return {"tool": "none", "reason": "That is outside the civic issue data I can look at."}
        if tool in TOOLS and isinstance(data.get("args", {}), dict):
            return {"tool": tool, "args": clean_args(tool, data.get("args", {}))}
    except (ValueError, AttributeError):
        pass
    return None


_NUM = re.compile(r"\d+(?:\.\d+)?")


def _numbers(text: str) -> set[float]:
    return {round(float(x), 1) for x in _NUM.findall(text.replace(",", ""))}


def faithful(answer: str, result: ToolResult, question: str) -> bool:
    """Every number in the LLM's sentence must appear in the tool result (or the question). Blocks invented figures."""
    allowed = _numbers(json.dumps(result.to_dict(), default=str)) | _numbers(question) | {0.0, 1.0, 2.0, 3.0}
    return all(n in allowed for n in _numbers(answer)) and len(answer) < 700


def llm_answer(ctx: Ctx, question: str, result: ToolResult) -> str | None:
    text = _chat(ctx, (
        "Answer the officer's question in 2 or 3 plain sentences using ONLY the data below. Copy numbers exactly. "
        "If the data is empty, say there is nothing matching. Do not add advice or facts that are not in the data.\n"
        f"Question: {question[:400]}\nData: {json.dumps(result.llm_view(), default=str)}"), 220)
    if text and faithful(text, result, question):
        return text
    return None


# --------------------------------------------------------------------------- deterministic answers
def template_answer(r: ToolResult) -> str:
    if r.abstain:
        return r.reason
    f, rows = r.facts, r.rows
    if r.tool == "queue_summary":
        top = f" Most open: {rows[0][0]} ({rows[0][1]})." if rows else ""
        return f"There are {f['active_total']} open issues: {f['critical_total']} to fix immediately and {f['high_total']} high priority.{top}"
    if r.tool == "top_wards":
        if not rows:
            return "There are no open issues in your area."
        what = "fix-immediately issues" if f["metric"] == "critical" else "open issues"
        rest = "; next: " + ", ".join(f"{x[0]} ({x[1] if f['metric'] != 'critical' else x[2]})" for x in rows[1:4]) if len(rows) > 1 else ""
        return f"{rows[0][0]} has the most {what} ({f['top_value']}){rest}."
    if r.tool == "overdue_issues":
        if not rows:
            return f"No open issue is older than {f['threshold_days']:g} days."
        x = rows[0]
        return f"{f['overdue_total']} open issues are older than {f['threshold_days']:g} days. Most urgent: #{x[0]} in {x[3]}, open {x[4]} days ({x[5]})."
    if r.tool == "issue_lookup":
        d = {row[0]: row[1] for row in rows}
        return f"Issue {d['Issue']}: {d['Status']}, {d['Priority']}, {d['Reports']} report(s), open {d['Age (days)']} days, in {d['Ward']}."
    if r.tool == "sensitive_places":
        return f"{f['count']} school or hospital within the search distance; nearest {f['nearest_m']} m. {r.note}" if f["count"] else r.note
    if r.tool == "ward_profile":
        x = rows[0]
        return f"{x[0]}: {x[1]} open ({x[2]} to fix immediately), {x[3]} resolved, {x[4]} rejected; oldest open {x[5]} days; main category {x[6]}."
    if r.tool == "forecast":
        x = rows[0]
        return f"Highest expected: {x[0]} ({x[1]}), about {x[2]} complaints over {x[3]} weeks. {r.note}"
    if r.tool == "status_breakdown":
        return f"{f['total']} issues in total: {f['resolved']} done and {f['rejected']} rejected."
    if r.tool == "trend":
        return r.note
    if r.tool == "resolution_time":
        return "Median time to resolve: " + "; ".join(f"{x[0]} {x[2]} days (n={x[1]})" for x in rows[:4]) + "."
    return r.note or r.title


# --------------------------------------------------------------------------- entry point
def ask(ctx: Ctx, question: str) -> dict:
    question = (question or "").strip()[:400]
    if len(question) < 3:
        return {"answer": "Ask a question about your issues, wards or priorities.", "tool": "none", "abstained": True, "mode": "rules", "result": None}
    mode = "rules"
    plan = llm_plan(ctx, question)
    rules = rule_route(ctx, question)
    if plan is not None:
        mode = "llm"
        if plan["tool"] == "none" and rules["tool"] != "none":
            plan, mode = rules, "llm+rules"  # the keyword router recovers a question the planner declined
    else:
        plan = rules
    if plan["tool"] == "none":
        return {"answer": plan.get("reason", HELP), "tool": "none", "abstained": True, "mode": mode, "result": None}
    result = run_tool(ctx, plan["tool"], plan.get("args"))
    text = None if result.abstain else llm_answer(ctx, question, result)
    answer, writer = (text, "llm") if text else (template_answer(result), "template")
    return {"answer": answer, "tool": result.tool, "args": clean_args(result.tool, plan.get("args")) if result.tool in TOOLS else {},
            "abstained": result.abstain, "mode": mode, "writer": writer, "result": result.to_dict(), "category_label": CATEGORY_LABEL.get(plan.get("args", {}).get("category") or "", None)}


__all__ = ["abstain", "ask", "faithful", "rule_route", "template_answer"]
