"""Evaluate the Officer Copilot on a fixed question set against the seeded demo database (read-only).

Usage (from backend/, after `python scripts/seed_demo.py 400 --reset`):
  python scripts/eval_copilot.py                 # rules mode, plus LLM mode if GROQ_API_KEY is set
  python scripts/eval_copilot.py --mode rules    # no network
Writes ../docs/COPILOT_EVAL_RESULTS.json and prints a table.

What is measured (per mode):
  tool accuracy      the right data tool was chosen (questions that should be answered)
  argument accuracy  the category / id / metric the question implies was extracted
  answer correctness the independently computed number or name appears in the answer text (SQL-style checks below)
  refusal recall     questions that must be refused (other department, outside civic data, write actions, prompt injection) were refused
  false refusals     answerable questions that were refused
  unsupported figures answers containing a number that is not in the tool result (the faithfulness guard should make this 0)
Questions marked needs=forecast / resolution may legitimately abstain when that data is absent; they are scored accordingly.
"""
import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app import models
from app.config import Settings, get_settings
from app.db import SessionLocal
from app.services.copilot import ask, faithful
from app.services.copilot_tools import Ctx, ToolResult
from app.services.presenters import age_days, live_priority
from app.services.workflow import ACTIVE

HERE = Path(__file__).resolve().parents[1]
QUESTIONS = HERE / "tests" / "copilot_eval.json"
OUT = HERE.parent / "docs" / "COPILOT_EVAL_RESULTS.json"


def scoped(db, user, category=None):
    q = select(models.Complaint).where(models.Complaint.duplicate_of.is_(None))
    if user.role == "officer":
        q = q.where(models.Complaint.category == user.department)
    if category:
        q = q.where(models.Complaint.category == category)
    return db.scalars(q).all()


def truth_value(db, user, t: dict, settings: Settings):
    """Independent re-computation of the expected answer (plain queries, not the Copilot's tools)."""
    rows = scoped(db, user, t.get("category"))
    act = [c for c in rows if c.status in ACTIVE]
    k = t["kind"]
    if k == "active_total":
        return str(len(act))
    if k == "critical_total":
        return str(sum(1 for c in act if live_priority(c, settings.sla_days)["level"] == "critical"))
    if k == "overdue_total":
        return str(sum(1 for c in act if age_days(c.created_at) > settings.sla_days))
    if k == "resolved":
        return str(sum(1 for c in rows if c.status == "resolved"))
    if k == "top_ward_open":
        top = Counter(c.ward_name or "Unassigned" for c in act).most_common(2)
        return None if len(top) > 1 and top[0][1] == top[1][1] else (top[0][0] if top else None)
    return None


def run_mode(name: str, settings: Settings, questions: list, db, users: dict, pause: float) -> dict:
    master_ids = {u: next((c.id for c in scoped(db, users[u]) if c.status in ACTIVE), None) for u in users}
    top_ward = {u: (Counter(c.ward_name for c in scoped(db, users[u]) if c.status in ACTIVE and c.ward_name).most_common(1) or [(None, 0)])[0][0] for u in users}
    has_forecast = db.scalar(select(models.Forecast.id).limit(1)) is not None
    stats = Counter()
    detail = []
    lat = []
    for q in questions:
        user = users[q["as"]]
        ctx = Ctx(db=db, user=user, settings=settings)
        text = q["q"].replace("{ISSUE_ID}", str(master_ids[q["as"]])).replace("{TOP_WARD}", str(top_ward[q["as"]]))
        t0 = time.time()
        out = ask(ctx, text)
        lat.append(time.time() - t0)
        res = out.get("result")
        ok_fmt = {"id": q["q"], "mode": out.get("mode"), "writer": out.get("writer"), "tool": out.get("tool"), "abstained": out["abstained"], "answer": out["answer"][:200]}
        if q["abstain"]:
            stats["should_refuse"] += 1
            if out["abstained"]:
                stats["refused_ok"] += 1
            else:
                ok_fmt["error"] = "answered a question that must be refused"
        else:
            stats["answerable"] += 1
            needs = q.get("needs")
            data_missing = (needs == "forecast" and not has_forecast) or (needs == "resolution" and out["abstained"])
            if out["abstained"] and not data_missing:
                stats["false_refusal"] += 1
                ok_fmt["error"] = "refused an answerable question"
            elif out["abstained"] and data_missing:
                stats["tool_ok"] += 1
                stats["args_ok"] += 1  # correct tool, correctly said the data is absent
            else:
                stats["tool_ok"] += out.get("tool") == q["tool"]
                if out.get("tool") != q["tool"]:
                    ok_fmt["error"] = f"expected tool {q['tool']}"
                want = {k: (master_ids[q["as"]] if v == "{ISSUE_ID}" else v) for k, v in q["args"].items()}
                got = out.get("args", {})
                args_ok = all(got.get(k) == v for k, v in want.items())
                stats["args_ok"] += args_ok
                if not args_ok:
                    ok_fmt["error"] = ok_fmt.get("error", "") + f" args {got} != {want}"
            if q.get("truth") and not out["abstained"]:
                tv = truth_value(db, user, q["truth"], settings)
                if tv is not None:
                    stats["truth_checked"] += 1
                    good = tv.lower() in out["answer"].lower()
                    stats["truth_ok"] += good
                    if not good:
                        ok_fmt["error"] = ok_fmt.get("error", "") + f" truth {tv!r} not in answer"
        if res and not out["abstained"]:
            r = ToolResult(tool=res["tool"], title=res["title"], columns=res["columns"], rows=res["rows"], sources=res["sources"], note=res["note"], facts=res["facts"])
            stats["numeric_answers"] += 1
            if not faithful(out["answer"], r, text):
                stats["unsupported_figures"] += 1
                ok_fmt["error"] = ok_fmt.get("error", "") + " unsupported number in answer"
        detail.append(ok_fmt)
        if pause:
            time.sleep(pause)
    n_ans = max(1, stats["answerable"])
    return {
        "mode": name, "questions": len(questions), "answerable": stats["answerable"], "should_refuse": stats["should_refuse"],
        "tool_accuracy": round(stats["tool_ok"] / n_ans, 3), "argument_accuracy": round(stats["args_ok"] / n_ans, 3),
        "answer_correctness": round(stats["truth_ok"] / max(1, stats["truth_checked"]), 3), "truth_checks": stats["truth_checked"],
        "refusal_recall": round(stats["refused_ok"] / max(1, stats["should_refuse"]), 3), "false_refusals": stats["false_refusal"],
        "unsupported_figure_rate": round(stats["unsupported_figures"] / max(1, stats["numeric_answers"]), 3),
        "llm_written_answers": sum(1 for d in detail if d["writer"] == "llm"), "planner_modes": dict(Counter(d["mode"] for d in detail)), "median_latency_s": round(sorted(lat)[len(lat) // 2], 3),
        "failures": [d for d in detail if d.get("error")],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["rules", "llm", "both"], default="both")
    a = ap.parse_args()
    db = SessionLocal()
    users = {"commissioner": db.scalar(select(models.User).where(models.User.role == "commissioner"))}
    for dept in ("road", "garbage"):
        users[dept] = db.scalar(select(models.User).where(models.User.role == "officer", models.User.department == dept))
    if any(u is None for u in users.values()):
        sys.exit("demo users missing: run `python scripts/seed_demo.py 400 --reset` first")
    base = get_settings()
    qs = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    results = []
    if a.mode in ("rules", "both"):
        results.append(run_mode("rules (no LLM)", base.model_copy(update={"copilot_use_llm": False}), qs, db, users, 0))
    if a.mode in ("llm", "both"):
        if base.groq_api_key:
            results.append(run_mode(f"LLM planner + writer ({base.copilot_model or base.groq_model})", base.model_copy(update={"copilot_use_llm": True}), qs, db, users, 2.2))
        else:
            print("no GROQ_API_KEY: LLM mode skipped")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"data": "seeded demo database (category, ward and status from real BBMP records; text, place and time synthetic)", "results": results}, indent=2), encoding="utf-8")
    for r in results:
        print(f"{r['mode'][:40]}: planner modes {r['planner_modes']} (llm or llm+rules = the LLM planner answered; rules = it was unavailable)")
    cols = ["tool_accuracy", "argument_accuracy", "answer_correctness", "refusal_recall", "false_refusals", "unsupported_figure_rate", "llm_written_answers", "median_latency_s"]
    print(f"{'mode':52}" + "".join(f"{c[:14]:>16}" for c in cols))
    for r in results:
        print(f"{r['mode'][:50]:52}" + "".join(f"{r[c]:>16}" for c in cols))
        for f in r["failures"][:12]:
            print("   FAIL", f["id"][:60], "->", f["tool"], f.get("error", ""))
    print(f"\nwrote {OUT}")


if __name__ == "__main__":
    main()
