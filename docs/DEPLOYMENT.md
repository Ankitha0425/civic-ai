# Deploying CivicMind (frontend on Vercel or Netlify, backend + Postgres on Railway)

Plans and prices change; check each provider's current free-tier limits before relying on them for months. Everything below
is configuration, not code changes.

## What runs where
| Part | Where | Notes |
|---|---|---|
| React app | Vercel or Netlify (static) | built from `frontend/` |
| API | Railway service built from `backend/Dockerfile` | runs `alembic upgrade head`, then uvicorn |
| Database | Railway Postgres | also stores citizen photos (`PHOTO_STORAGE=db`), so redeploys never lose them |
| AI | Groq API (optional) | the app works without it: photos go to "Pending triage", the Copilot answers from fixed rules |

## 1. Backend on Railway
1. New project -> add a **PostgreSQL** database.
2. Add a service from your repo, **root directory `backend`** (it has a Dockerfile and `railway.json`).
3. Variables on the API service:

| Variable | Value |
|---|---|
| `DATABASE_URL` | reference the Postgres service's URL (a `postgres://` URL is fine, it is rewritten) |
| `JWT_SECRET` | 48+ random characters: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `CORS_ORIGINS` | your frontend origin, e.g. `https://civicmind.vercel.app` (comma-separate several; no trailing slash) |
| `CLASSIFIER` | `groq` (or `mock` if you have no key) |
| `GROQ_API_KEY` | a **new** key (rotate the one that was shared in chat) |
| `GROQ_MODEL` | a current vision model from Groq's model list; this is the setting most likely to need changing later |

   Already set by the Dockerfile: `ENV=production`, `AUTO_CREATE_TABLES=false`, `PHOTO_STORAGE=db`, `TRUST_PROXY=true`, `AUTO_LOAD_FORECAST=true`.
   With `ENV=production` the app **refuses to start** without a 32+ character `JWT_SECRET` or with SQLite, on purpose.
4. Deploy. Railway checks `/health/ready` (which touches the database). Open `https://<api-domain>/health/ready`: `{"status":"ready"}`.
5. Create the real officer accounts (from your laptop, pointing at the Railway database's **public** URL):
   ```bash
   cd backend
   DATABASE_URL="<railway public postgres url>" python scripts/create_officer.py --email boss@city.example --name "Commissioner" --role commissioner
   DATABASE_URL="<railway public postgres url>" python scripts/create_officer.py --email roads@city.example --name "Roads Officer" --role officer --department road
   ```
   (repeat for `streetlight`, `water_supply`, `drainage`, `garbage`). Citizens register themselves.
6. Optional demo data (synthetic text and places on real categories, wards and statuses): `DATABASE_URL=... python scripts/seed_demo.py 400 --reset`.
   **That script wipes users and complaints and prints random passwords to `backend/DEMO_CREDENTIALS.txt`: never run it on a database with real data.**

## 2. Frontend on Vercel or Netlify
- Root directory `frontend`, build command `npm run build`, output `dist` (both providers detect Vite; `vercel.json` / `netlify.toml` add the single-page-app rewrite).
- Build-time environment variables:

| Variable | Value |
|---|---|
| `VITE_API_URL` | the API origin, e.g. `https://civicmind-api.up.railway.app` (no trailing slash, no `/api`) |
| `VITE_TILE_URL` | a **keyed** tile URL, e.g. MapTiler: `https://api.maptiler.com/maps/streets-v2/256/{z}/{x}/{y}.png?key=YOUR_KEY` |
| `VITE_TILE_ATTRIBUTION` | the provider's required attribution text |

  The public OpenStreetMap tile server is for light use only and can block a deployed site. Keep the key restricted to your domain in the provider's dashboard.
- Set `CORS_ORIGINS` on the API to the exact frontend URL once you know it (and again if you add a custom domain).

## 3. Leaving it for two months: what can break, and the fix
| Symptom | Likely cause | Fix |
|---|---|---|
| Site loads, API calls fail with a CORS message | frontend URL changed or differs from `CORS_ORIGINS` | update `CORS_ORIGINS`, redeploy API |
| First request after weeks is very slow or times out | free-tier service or database was paused/asleep | open `/health/ready` to wake it; consider a paid minimum plan before a demo |
| Everyone is logged out after each restart | `JWT_SECRET` missing (the production guard prevents this) | set it |
| New photos land in "Pending triage" | Groq quota, retired model, or an expired key | check Groq's model list, set `GROQ_MODEL`; the app keeps accepting reports meanwhile |
| Copilot answers look plain (no AI sentences) | LLM unavailable | expected and safe; it answers with rules. Set `COPILOT_USE_LLM=false` to stop trying |
| Map is grey | tile key expired or domain-restricted wrongly | fix `VITE_TILE_URL` and rebuild the frontend |
| `alembic` error at start | schema drifted | read the log; never edit tables by hand. Add a migration (`alembic revision --autogenerate -m ...`) and redeploy |

Set up an uptime monitor (UptimeRobot, Better Stack or similar) on `https://<api-domain>/health/ready`, with email alerts.

## 4. Backups and growth
- Photos are stored in Postgres (up to 8 MB each). 1,000 photos is roughly 1 to 4 GB: watch the database size on your plan. Move photos to object storage (S3, R2) if it grows.
- Back up with `pg_dump "<public postgres url>" > civicmind-$(date +%F).sql` monthly, and test a restore once.
- Railway's own backup options depend on the plan; check them.

## 5. Known limits of this deployment (be honest about them)
- No email or SMS verification: anyone can register. Rate limits are per process (fine for one instance; use Redis for several).
- Notifications are in-app only.
- Ward data: current 369-ward map; historical BBMP complaints use old ward names (see `docs/DATA_SOURCES.md`).
- The text classifier and the photo severity model have not been tested on real Bengaluru complaints (see `ml/README.md`).
- The auth and permission code has had tests but no independent security review. Do not expose real citizen data publicly before one.
