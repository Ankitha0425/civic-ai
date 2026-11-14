# 06 — The agentic part (Officer Copilot), its evaluation, and the RAG question

Code: `backend/app/services/copilot.py` (router, planner, writer, faithfulness check), `copilot_tools.py` (10 tools), `proposals.py`, `briefing.py`, `forecast_loader.py`;
API `backend/app/routers/copilot.py`; UI `frontend/src/pages/Copilot.jsx`; tests `backend/tests/test_copilot.py` (21); evaluation `backend/scripts/eval_copilot.py` with `backend/tests/copilot_eval.json` (48 questions); results `docs/COPILOT_EVAL_RESULTS.json`. The design document is `docs/COPILOT.md` (merged below).

## 1. Why it counts as "agentic" (and why it is deliberately bounded)
| Agentic property | How the Copilot has it |
|---|---|
| Plans | For each question it chooses which tool(s) to call and extracts arguments. Default: a keyword/rule router (`rule_route`). Optional: an LLM planner (`llm_plan`, Groq) when `COPILOT_USE_LLM=true` and a key exists |
| Uses tools | 10 fixed, validated, department-scoped tools: `queue_summary`, `top_wards`, `overdue_issues`, `issue_lookup`, `sensitive_places`, `ward_profile`, `forecast`, `status_breakdown`, `trend`, `resolution_time`. No generated SQL; arguments are clamped (`clean_args`) |
| Observes and verifies | If an LLM writes the answer sentence, every number in it must appear in the tool result (`faithful`), else a deterministic template states the facts |
| Knows its limits | Abstains on out-of-scope questions (weather, people, budgets), requests to change data, prompt injection, and missing data (no forecast loaded, too few resolved issues) and says why |
| Acts proactively | Builds a daily briefing lazily on the first request of the day (no scheduler needed) and generates proposals |
| Takes (proposed) actions | Proposals: escalate an overdue high-priority issue; re-route an unclear issue. They change NOTHING until a human approves; logged on the issue; notify the commissioner and the citizen where relevant; re-route is commissioner-only; a decided proposal is not re-proposed for 7 days |
| Safe by construction | Scoped to the user's department; citizen text (titles, notes) is removed from what the LLM sees (`text_cols`) so complaints cannot inject instructions; works without any LLM |
Honest framing for the viva: it is a constrained tool-using agent with human-in-the-loop approval, not an autonomous agent. For a government tool, safety matters more than freedom. The LLM planner and writer are optional and were NOT properly evaluated (see 3).

## 2. Forecast tool
`forecast_baseline.csv` (604 rows): the average of the last 8 weeks per ward and department from real BBMP history, over a 4-week horizon, always labelled "baseline" in answers. Old BBMP ward names are mapped to the 369 wards by location, so ward figures are approximate. History ends 2025-06-19. The ML lab's CatBoost/LightGBM forecasts were NOT used (gain was about 5% over the baseline); to use a model, export a CSV and run `python scripts/build_forecast.py --model-csv path`.

## 3. Evaluation (48 fixed questions: 34 answerable, 14 that must be refused), run on the seeded demo database
| Mode | Questions | Tool accuracy | Argument accuracy | Answer correctness | Truth checks | Refusal recall | False refusals | Unsupported-figure rate | LLM-written answers | Median latency |
|---|---|---|---|---|---|---|---|---|---|---|
| rules (no LLM) | 48 | 1.0 | 1.0 | 1.0 | 12 | 1.0 | 0 | 0.0 | 0 | 0.005 s |
| "LLM planner + writer (qwen/qwen3.8-27b)" | 48 | 1.0 | 1.0 | 1.0 | 12 | 1.0 | 0 | 0.0 | 3 | 1.151 s |
**How to read it honestly:** the question set and the keyword router were written by the same author, so rules mode scoring 100% is optimistic (it proves the plumbing, not robustness to arbitrary phrasing). In the LLM-mode run the planner answered 0 of 48 questions (`planner_modes`: all 48 fell back to rules) because the Groq daily token quota was exhausted; only 3 answer sentences were LLM-written. So the second row equals the first and says nothing about the LLM. Re-run `python scripts/eval_copilot.py --mode llm` with a fresh quota/key, and add 30–50 paraphrased questions written by other people.
Bugs found while building: the write-action refusal regex contained literal backspace characters (from `\b` in a non-raw string), so "Delete all rejected issues" was not refused (fixed with `chr(92)+"b"`; refusal recall then 100%); briefing timestamps were naive on SQLite (normalised); a leak test used "Pothole" which matched the department label (switched to a unique marker "IGNORE PREVIOUS INSTRUCTIONS").

## 4. RAG: is it used? Do we need it?
- **Platform: no RAG anywhere.** Its questions are about structured live data (counts, wards, statuses, priorities); tools that query the database are exact, RAG would be less accurate.
- **Research prototype: retrieval IS the core** (BM25 + MiniLM + RRF hybrid, cross-encoder reranker, chunking, sealed evaluation) — see 02. (An earlier chat answer said "RAG is not used anywhere"; that was about the platform only.)
- If examiners expect RAG in the platform, the natural, honest additions are: (1) policy/procedure RAG: let the Copilot answer from documents such as BBMP/GBA circulars, SLA rules and department procedures ("what is the procedure for an open manhole?") — it needs real documents; reuse the research prototype's retrieval and its "every number must appear in a cited quote" verifier; (2) similar-case retrieval: embed complaints and retrieve similar past resolved ones to suggest actions and improve duplicate detection (today duplicates use only category and 50 m). Neither exists yet.

## 5. Limits of the agentic part
Keyword router: phrasing outside covered patterns gets a refusal listing what it can answer. It answers only from this app's tables and the loaded forecast (BBMP history has no text/photos/coordinates/close dates, so "how long did BBMP take" is refused). The forecast is a baseline. No multi-step planning beyond one tool call per question in rules mode. No memory across questions. The LLM mode is unevaluated. Rate-limited (20/min/IP) but unauthenticated tool abuse is not possible (officer login required).
