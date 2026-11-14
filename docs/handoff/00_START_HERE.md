# CivicMind AI — COMPLETE HANDOFF (read this first)

Written 14 Nov 2026, at the end of the build sessions with Claude Code. Purpose: a person (or another Claude Code session) with NO memory of those sessions
must be able to understand, run, deploy, fix, extend, evaluate and defend this project from these documents alone.

Nothing in this folder contains a secret. Where a secret is needed, the document says where it lives and how to create a new one.

---------------------------------------------------------------------
## 1. What the project is (one paragraph)

**CivicMind AI** has two parts that live in two separate code folders:

1. **The platform (the product)** — folder `civicmind-platform`, GitHub repo `https://github.com/lp-0406/civic-ai`.
   Citizens report municipal problems (potholes, dead streetlights, water, drainage, garbage) with a photo and/or text and a map pin. The system classifies
   the report, finds the ward from the pin, merges duplicate reports, scores a priority, and shows officers a prioritised list. Officers move each issue
   through a status flow. An "Officer Copilot" (a controlled tool-using assistant) answers questions about the live data and suggests actions that a human must approve.
   Built 13–14 Nov 2026.
2. **The research prototype** — folder `civicmind-ef1e56f-transfer-20261025/civicmind-ef1e56f` (a local git repo, branch `product-v2`, NOT on GitHub).
   An evidence-grounded question-answering system over Bengaluru water data (BWSSB) and Indian road-accident data (MoRTH): deterministic analytics, BM25/MiniLM
   document retrieval, refusals ("abstention"), a sealed test set, and a statistical protocol (EXP01/EXP02). Built 25 Oct – 12 Nov 2026. This is the work behind the paper/second review.

The project title given by the owner: **"CivicMind AI: an agentic decision intelligence platform for smart cities and communities using LLM and multi-source urban data ingestion."**
The platform delivers the citizen/officer product; the research prototype delivers the evidence-grounded retrieval research. They are not merged.

---------------------------------------------------------------------
## 2. Live system (as of 14 Nov 2026)

| Part | URL / location | Host | Plan |
|---|---|---|---|
| Website (React) | https://civic-ai-red.vercel.app/login | Vercel, project `civic-ai`, team "lp's projects" | Hobby (free) |
| API (FastAPI) | https://civicmind-api-vaii.onrender.com (health: `/health/ready`, docs: `/docs`) | Render, service `civicmind-api`, project `civic-ai`, environment `Production`, region Singapore | Free web service (sleeps after ~15 min idle) |
| Database | Neon project `civic-ai`, branch `production`, AWS Asia Pacific 1 (Singapore) | Neon | Free plan (about 0.5 GB; verify current limits) |
| Code | https://github.com/lp-0406/civic-ai (branch `main`) | GitHub | public or private (owner chose) |
| Monitoring | none yet (recommended: UptimeRobot on `/health/ready`) | — | — |

**Important state of the live site:** the API runs with `CLASSIFIER=mock` (keyword matching on text; it never looks at photos) because no Groq key has been set in Render.
So the deployed demo does NOT use a vision/language model yet. The Officer Copilot runs in rules mode. See `07_DEPLOYMENT_RECORD.md` to switch real AI on.

The live database holds demo data made by `backend/scripts/seed_demo.py 400 --reset`: 6 officer accounts, 3 citizen accounts, 399 complaints (category, ward and status taken
from real BBMP grievance records; location, text, time and severity generated), plus 604 forecast rows. The demo logins were written to the local file
`backend/DEMO_CREDENTIALS.txt` (git-ignored, exists only on the owner's laptop). If that file is lost, create new officer accounts with `scripts/create_officer.py` (it also resets passwords).

---------------------------------------------------------------------
## 3. Where every secret lives (never paste these into chat or commit them)

| Secret | Where it is | How to replace it |
|---|---|---|
| Neon database address (contains the password) | Render service > Environment > `DATABASE_URL`; also typed by the owner into a local terminal when seeding | Neon console > project > Connect > "reset password"; paste the new direct (non-pooled) address into Render |
| `JWT_SECRET` | Render > Environment | `python -c "import secrets; print(secrets.token_urlsafe(48))"`, paste in Render, redeploy. Everyone is logged out |
| Groq API key | NOT in the live site yet. Two Groq keys were pasted in the Claude chat during development, so they exist in the local Claude transcript files | **Rotate/delete both in the Groq console.** Create a new key, put it only in Render as `GROQ_API_KEY` |
| Demo officer and citizen passwords | `backend/DEMO_CREDENTIALS.txt` on the owner's laptop only | `create_officer.py` resets an officer password |
| Local `.env` | project root, git-ignored | copy `.env.example` |

---------------------------------------------------------------------
## 4. How to read this handoff

| File | What it contains |
|---|---|
| `00_START_HERE.md` | this file: overview, URLs, secrets, quick commands, prompts to resume with a new Claude Code |
| `01_HISTORY_AND_TIMELINE.md` | chronological story of all 7 working sessions, both projects, the pivot, what the owner asked at each step |
| `02_RESEARCH_PROTOTYPE_TRACK.md` | the paper-side project (EXP01/EXP02, retrieval, LLM layer, sealed test) with all its numbers |
| `03_PLATFORM_ARCHITECTURE.md` | exact design of the platform: stack, data model, every endpoint, security model, scoring, wards, duplicates, classifier, frontend |
| `04_DATA_SOURCES.md` | every dataset: source, date, licence, use (merged from `docs/DATA_SOURCES.md`, plus how to re-fetch) |
| `05_ML_EXPERIMENTS.md` | every model, why it was used, how it was run, where, every run (A–D) and what each taught us |
| `06_COPILOT_AND_AGENTIC.md` | the agentic part, its safety design, its evaluation, honest limits, and the RAG question |
| `07_DEPLOYMENT_RECORD.md` | exactly how it was deployed (Neon, Render, Vercel), settings, runbook, how to turn AI on, backups |
| `08_DECISIONS_AND_MISTAKES.md` | every important decision with its reason, and every mistake/bad decision with the fix |
| `09_LIMITATIONS_AND_LOOPHOLES.md` | all disadvantages, security holes, data and ML weaknesses, operational risks, with fixes |
| `10_RATING.md` | the honest rating out of 10 with the rubric |
| `A_..._metrics_*.md`, `B_...` ... | appendices: every metric table from every run, test list, file map, commands |
| `COMPLETE_HANDOFF.md` | ALL of the above merged in one file (paste this into a new Claude Code session) |

---------------------------------------------------------------------
## 5. Repository map (platform)

```
civicmind-platform/
  README.md  CLAUDE.md  LICENSE  .gitignore  .env.example  docker-compose.yml  k8s/base.yaml  .github/workflows/ci.yml
  backend/        FastAPI app (app/), scripts/, alembic/, tests/, Dockerfile, railway.json, pyproject.toml
  frontend/       React + Vite app (src/), vercel.json, netlify.toml, nginx.conf, Dockerfile
  ml/             experiments: image/text/resolution scripts, gpu/ (first GPU scripts), lab/ (final suite), data/, results*/ 
  docs/           COPILOT.md, DATA_SOURCES.md, DEPLOYMENT.md, RESULTS_SUMMARY.md, COPILOT_EVAL_RESULTS.json, handoff/ (this folder)
```
Not in git (by design): `.env`, `backend/DEMO_CREDENTIALS.txt`, `data/raw/` (photos), `ml/.venv`, `backend/.venv`, `frontend/node_modules`, `*.db`, `*.zip`, model weights.
Photos can be re-downloaded: `ml/fetch_images.py` (Hugging Face), `ml/fetch_pune.py` (Mendeley Data).

---------------------------------------------------------------------
## 6. Quick commands (Windows, from the platform folder)

Run locally:
```
cd backend
python -m venv .venv ; .venv\Scripts\activate ; pip install -e ".[dev]"
python scripts/seed_demo.py 400 --reset        # wipes + fills the DB in DATABASE_URL (default: local SQLite). writes backend/DEMO_CREDENTIALS.txt
.venv\Scripts\python -m uvicorn app.main:app --port 8001
cd ..\frontend ; npm install ; npm run dev     # http://localhost:5173 , proxies /api to :8001
```
Tests and lint: `cd backend ; .venv\Scripts\python -m pytest -q` (51 pass) and `.venv\Scripts\python -m ruff check app tests scripts` (clean). Frontend: `npm run build`.
IMPORTANT: use the venv's python (`.venv\Scripts\python`) for scripts. The plain `python` lacks shapely and fails with `ModuleNotFoundError: shapely`.

Seed the LIVE database (wipes it!): open a PowerShell in `backend/`, then
```
$env:DATABASE_URL = "<neon direct address>"
.venv\Scripts\python scripts/seed_demo.py 400 --reset
```
Create/reset a real officer: `$env:DATABASE_URL="..." ; .venv\Scripts\python scripts/create_officer.py --email x@y --name "Name" --role officer --department road` (prompts for a 12+ char password).
Departments: `road, streetlight, water_supply, drainage, garbage, other`; roles: `officer` (one department), `commissioner` (all).

Redeploy: push to GitHub `main`; Vercel and Render redeploy automatically. Render env var changes redeploy on save.

---------------------------------------------------------------------
## 7. Prompts to resume with a NEW Claude Code session

Open the folder `civicmind-platform` in Claude Code, then paste ONE of these. (Attach `docs/handoff/COMPLETE_HANDOFF.md` or tell it to read `docs/handoff/`.)

**General resume:**
> You are inheriting the CivicMind AI platform. Read `docs/handoff/00_START_HERE.md`, then `03_PLATFORM_ARCHITECTURE.md`, `08_DECISIONS_AND_MISTAKES.md` and `09_LIMITATIONS_AND_LOOPHOLES.md`. Verify the claims against the code (run `cd backend && .venv\Scripts\python -m pytest -q`; it should pass 51 tests). Do not change deployed behaviour, rotate nothing and print no secrets. Then tell me the current state and wait for my instruction.

**Turn on real AI in production:**
> Read `docs/handoff/07_DEPLOYMENT_RECORD.md` section "Turn on the vision LLM". Walk me step by step (I am a beginner at Render) to set `CLASSIFIER=groq`, `GROQ_API_KEY` and a currently available vision model in `GROQ_MODEL`. First check Groq's current model list and tell me which vision model to use. Test with one photo report.

**Fix a security gap:**
> Read `docs/handoff/09_LIMITATIONS_AND_LOOPHOLES.md`. Implement the fixes in the section "Priority fix order" one at a time, each with a test, keeping `pytest -q` and `ruff check` green. Show me the diff before I commit.

**Add the best photo model to the app:**
> Read `docs/handoff/05_ML_EXPERIMENTS.md` and `docs/RESULTS_SUMMARY.md`. Export the fine-tuned ConvNeXt-tiny pothole-severity model (re-train with `ml/lab/image_suite.py --only T2_pothole_severity` if weights are missing), add it behind a setting as a severity second opinion in `backend/app/services/classifier.py`, keep the LLM as fallback, add tests. Do not claim accuracy beyond what the results show.

**Write the thesis / report / viva:**
> Read all of `docs/handoff/`. Write the thesis chapter I name using ONLY numbers that appear in the appendices. Keep every caveat in `09_LIMITATIONS_AND_LOOPHOLES.md`. Mark anything you cannot verify.

**Work on the research prototype:** open the other folder (`civicmind-ef1e56f`), read its `README.md`, `docs/CIVICMIND_V1_SYSTEM.md`, `docs/PRODUCT_V2_CHANGES.md` and `docs/FAILURE_REGISTRY.md`, and `02_RESEARCH_PROTOTYPE_TRACK.md` of this handoff. EXP01 files are frozen and hash-protected: never edit them.

Rules any new session must follow (the owner's standing instructions):
- Use FREE services only (the owner is a student and cannot pay for any API). No paid keys.
- Never print, store in source, or send a key/password anywhere. Rotate the Groq keys that were pasted in chat.
- Be honest about results: no tuning on test data, report cross-source and small-sample caveats, never present synthetic or New York data as Bengaluru.
- Do not modify the research prototype's frozen EXP01 artefacts.
- The owner is a beginner at deployment: give literal, one-step-at-a-time instructions.
