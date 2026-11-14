# Officer Copilot

An assistant inside the officer dashboard. It answers questions about the live issue data, shows a daily briefing, and
**suggests** actions that an officer must approve. It is deliberately small and checkable.

## What it can do
| Tool | Answers |
|---|---|
| `queue_summary` | open issues by department and priority level |
| `top_wards` | wards with the most open or most urgent issues |
| `overdue_issues` | open issues older than the deadline (default 7 days) |
| `issue_lookup` | one issue's status, priority and why |
| `sensitive_places` | schools and hospitals near one issue (OpenStreetMap) |
| `ward_profile` | open, urgent, resolved, rejected counts for a ward |
| `forecast` | expected complaints per ward and department (a loaded baseline, see below) |
| `status_breakdown`, `trend`, `resolution_time` | status mix, new issues per day, time to resolve as recorded in this system |

## Why it is safe to leave running
1. **Fixed tools, no generated SQL.** The model never writes a query. Arguments are validated and clamped (`clean_args`).
2. **Scoped to the user.** A department officer only ever sees their own department; asking about another one is refused with a reason. The commissioner sees all.
3. **Cites its data.** Every answer lists the issue numbers or wards it used, with the table.
4. **Refuses instead of guessing.** Out-of-scope questions (weather, people, budgets), requests to change data, prompt-injection attempts and missing data (no forecast loaded, too few resolved issues) all return an explicit refusal.
5. **Citizen text never reaches the LLM.** Titles are shown to the officer but removed from what the model sees, so a citizen cannot plant instructions in a complaint.
6. **Numbers are checked.** If an LLM writes the sentence, every number in it must appear in the tool result, otherwise a deterministic template states the facts instead.
7. **Works without the LLM.** A keyword router and templates answer when the LLM is down, rate-limited or retired. `COPILOT_USE_LLM=false` turns it off.
8. **Humans decide.** Suggestions (escalate an overdue high-priority issue; re-route an unclear issue) change nothing until approved, are logged on the issue, and notify the commissioner and the citizen where relevant. Re-routing is commissioner-only. A decided suggestion is not re-proposed for 7 days.
9. **Daily briefing without a scheduler.** Built on the first request of the day and stored; deterministic.

## Forecast
`scripts/build_forecast.py` builds `app/data/forecast_baseline.csv` from the real BBMP history: the average of the last 8 weeks, per ward and department. It is a **baseline, labelled as one in every answer**.
Old BBMP ward names are mapped to the current 369 wards by location, so ward figures are approximate. The history ends 2025-06-19. If the ML lab produces a better model, export its output as a CSV and run
`python scripts/build_forecast.py --model-csv path`.

## Evaluation
`python scripts/eval_copilot.py` runs 48 fixed questions (`backend/tests/copilot_eval.json`: 34 answerable, 14 that must be refused) against the seeded demo database and checks, with independent plain queries,
tool choice, extracted arguments, the correctness of the numbers and names in answers, refusal of what must be refused, false refusals and unsupported figures. Results: `docs/COPILOT_EVAL_RESULTS.json`.

Read the results with these caveats:
- The question set and the keyword router were written by the same author, so the **rules mode score is optimistic** (it reached 100% on every measure). It shows the plumbing is correct, not that arbitrary phrasing works.
- In **LLM mode** the LLM planner answered **none** of the 48 questions in the recorded run (`planner_modes` shows all 48 fell back to the rules) because the shared Groq daily quota was exhausted; only 3 answer sentences were written by the LLM. So the LLM-mode row equals the rules row and says nothing about the LLM yet. Re-run `python scripts/eval_copilot.py --mode llm` with a fresh quota (or point `GROQ_API_KEY` and `COPILOT_MODEL` at another provider) for a real comparison.
- A fair test needs paraphrases written by other people. Collect 30 to 50 real questions from a few users and add them to the JSON.

## Limits
- It answers only from this app's tables and the loaded forecast. BBMP history has no text, photos, coordinates or closing dates, so questions such as "how long did BBMP take" are refused.
- The forecast is a baseline.
- Free-text phrasing outside the covered patterns gets a refusal with the list of what it can answer.
