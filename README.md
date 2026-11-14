# CivicMind Platform

Citizens report civic problems (potholes, dead streetlights, water, drainage, garbage) as text, a photo, or both.
An AI pipeline classifies each report, finds the ward from the map pin, merges duplicate reports, and scores priority.
Municipal officers see the issues by category, ward and priority, and move each one through approval to done.
Citizens follow the progress and get notifications.

## What is in the box
| Part | Detail |
|---|---|
| Citizen app | Register (name, email, mobile, address, pincode), sign in, report with text and/or photo and a map pin, see "forwarded to X department" confirmation, track progress (Submitted > Approved > In progress > Done / Rejected), notifications |
| Officer app | Separate sign-in. Roles: **commissioner** (all departments) and one **officer per department** (roads, street lighting, water, drainage, solid waste). Category tiles, hotspot wards, filters (category, ward, status, priority, search), list and map views, priority labels (Fix immediately / High / Medium / Low), approve / reject / start work / done with notes, commissioner can re-route issues |
| API | FastAPI, JWT auth, role checks on every endpoint, scrypt password hashing, rate-limited login, image type sniffing, Alembic migrations, photos stored in the database |
| Officer Copilot | Ask questions about live issues, daily briefing, suggested actions that need approval. Fixed tools, scoped to the officer, cites its data, refuses instead of guessing, works without an LLM. See [docs/COPILOT.md](docs/COPILOT.md) |
| AI | Groq vision-language model (`qwen/qwen3.8-27b`) for photos and text, a local text model as fallback, explainable priority score. Experiments and results: [ml/README.md](ml/README.md) |
| Real data | 369 GBA wards (OpenCity, Dec 2025), 4,082 hospitals/schools from OpenStreetMap (ODbL), and 766,648 real BBMP grievances 2020-2025 (OpenCity). Demo complaints are drawn from the 2024-25 real records: category, ward and status are real; location, text and time are re-created (no coordinates or text exist in the source). `seed_demo.py --synthetic` gives the old fully synthetic seed |

## Run it (Windows, dev)
```bash
# backend (port 8001)
cd backend
python -m venv .venv && .venv\Scripts\activate
pip install -e ".[dev]"
python scripts/seed_demo.py 400 --reset      # demo accounts + synthetic complaints; passwords go to backend/DEMO_CREDENTIALS.txt
uvicorn app.main:app --port 8001

# frontend (port 5173, proxies /api to 8001)
cd frontend && npm install && npm run dev
```
Open http://localhost:5173. Citizens register themselves. Officer logins are in `backend/DEMO_CREDENTIALS.txt` (git-ignored); use the **Officer** tab on the sign-in page.
Settings live in `.env` (see `.env.example`): `CLASSIFIER=mock|groq|claude`, `GROQ_API_KEY`, `JWT_SECRET`.
`CLASSIFIER=mock` needs no key (keyword match on the text; it never looks at photos).

Tests and lint: `cd backend && pytest && ruff check app tests scripts` (51 tests).

## Deploy
Live setup (free tiers): Vercel (frontend) https://civic-ai-red.vercel.app, Render (API) https://civicmind-api-vaii.onrender.com, Neon (Postgres). Steps and runbook: [docs/handoff/07_DEPLOYMENT_RECORD.md](docs/handoff/07_DEPLOYMENT_RECORD.md) and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) (Railway variant).

**Full documentation for anyone continuing this project: [docs/handoff/00_START_HERE.md](docs/handoff/00_START_HERE.md)** (history, architecture, every metric, mistakes, loopholes, rating).

Local containers:
`docker compose up --build` (needs `JWT_SECRET` and `POSTGRES_PASSWORD` in `.env`; app on http://localhost:8080). CI is in `.github/workflows/ci.yml`; `k8s/base.yaml` is an untested starting point.

## Priority score
`100 x (0.35 severity + 0.25 category weight + 0.15 report count + 0.15 age vs SLA + 0.10 near school/hospital)`.
Recomputed on every read, so open issues rise as they age. "Fix immediately" also requires severity 4+. Officers see the per-term breakdown on every issue.

## Known limits (read before showing this to anyone as "production")
- Citizen identity is not verified (no email/SMS OTP); notifications are in-app only.
- No Redis: rate limiting is per process; classification runs inside the request.
- Ward polygons are the 369-ward Nov/Dec 2025 map. BBMP grievances use the old ward names, so only ~58% of 2024-25 records could be placed (17% dropped for unmatched ward names, the rest outside our five categories).
- Uploaded photos are stored in the database (`PHOTO_STORAGE=db`; move to S3/R2 if it grows); tokens live in sessionStorage.
- The image models only cover potholes and garbage; streetlight, water and drainage photos rely on the vision LLM alone.
- Data licences: wards CC BY-SA 2.5 IN (`backend/app/data/WARDS_ATTRIBUTION.md`), POIs (c) OpenStreetMap contributors (ODbL).
