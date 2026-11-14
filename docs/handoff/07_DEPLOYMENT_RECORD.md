# 07 — Deployment record and operations runbook

## 1. What was deployed (14 Nov 2026), exactly
| Part | Service | Settings that were used |
|---|---|---|
| Database | **Neon** (neon.com), signed in with GitHub. Project `civic-ai`, branch `production`, region AWS Asia Pacific 1 (Singapore), Free plan | Postgres only (declined Better Auth, Object storage, Functions, AI Gateway, Realtime). The address used by the API is the **direct (non-pooled)** connection string ending `?sslmode=require` (pooling toggled OFF in the Connect dialog; the pooled one can break migrations/prepared statements) |
| API | **Render** (render.com), signed in with GitHub. Project `civic-ai`, environment `Production`, Web Service `civicmind-api` | Source repo `lp-0406/civic-ai`, branch `main`; Language **Docker**; **Root Directory `backend`**; Dockerfile Path default `./Dockerfile` (it resolved relative to the root directory; Render's docs disagree, so if the build says Dockerfile not found try `./backend/Dockerfile`); Region Singapore; Instance type **Free** ($0, 0.1 CPU, 512 MB); Advanced > Health Check Path `/health/ready`. Public URL https://civicmind-api-vaii.onrender.com |
| Render environment variables | | `DATABASE_URL` = Neon direct address; `JWT_SECRET` = 48-char random; `CORS_ORIGINS` = `https://civic-ai-red.vercel.app` (was `http://localhost:5173` at first); `CLASSIFIER` = `mock`. `GROQ_API_KEY`/`GROQ_MODEL` NOT set |
| Set by the Dockerfile | | `ENV=production AUTO_CREATE_TABLES=false AUTO_LOAD_FORECAST=true PHOTO_STORAGE=db TRUST_PROXY=true`; start command runs `alembic upgrade head` then `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'` |
| Frontend | **Vercel**, signed in with GitHub, team "lp's projects" (Hobby). Project `civic-ai` | Imported with "Import single project" on the `frontend` row (Vercel detects the repo as a multi-service project: backend FastAPI at /api and frontend Vite at /; ignore that and import only the frontend). Root Directory `frontend`; preset Vite; env var `VITE_API_URL` = `https://civicmind-api-vaii.onrender.com` (no trailing slash, no `/api`). Public URL https://civic-ai-red.vercel.app (the SPA rewrite is in `frontend/vercel.json`). `VITE_TILE_URL` / `VITE_TILE_ATTRIBUTION` NOT set (public OSM tiles in use) |
| Data | seeded from the owner's laptop | PowerShell in `backend/`: `$env:DATABASE_URL="<neon>"; .venv\Scripts\python scripts/seed_demo.py 400 --reset` -> "seeded 6 officers, 3 citizens, 399 REAL BBMP-derived complaints in real wards; forecast rows loaded: 604" |
Verification done: `/health/ready` returned `{"status":"ready"}`; the Vercel login page returns HTTP 200; a CORS preflight from the Vercel origin returned `access-control-allow-origin: https://civic-ai-red.vercel.app`; the owner logged in without errors. The live site was NOT load-tested, and a photo report on the live site was not verified.

## 2. Why these choices (free-tier comparison made on 14 Nov; limits from memory, re-check each pricing page)
- Frontend: Vercel, Netlify and Cloudflare Pages are all free for a static site; Vercel was chosen because the config was already in the repo.
- API: Render free web service runs the Dockerfile unchanged but **sleeps after ~15 min idle (30–60 s wake-up)**; Railway has only trial credit; Fly.io and Google Cloud Run need a card; Azure for Students gives credit without a card (not tried).
- Database: **Render's free Postgres expires after ~30 days and is deleted**, so Neon's free tier was used instead (small, ~0.5 GB; pauses when idle and wakes in about a second).
- Consequence: the first request after idle is slow; photos stored in Postgres will fill 0.5 GB after a few hundred photos.

## 3. Turn on the vision LLM (currently OFF)
1. In the Groq console create a NEW API key (delete the two old keys that were pasted in chat).
2. Check Groq's current model list for a vision-capable model (the code default `qwen/qwen3.8-27b` worked on 13 Nov; models get retired, which is the most likely thing to break).
3. Render > civicmind-api > Environment: set `CLASSIFIER=groq`, `GROQ_API_KEY=<new key>`, `GROQ_MODEL=<model id>`. Save (auto-redeploys, ~1 min).
4. Log in as a citizen on the live site, report an issue with a photo, and check the category is sensible. If classification fails the report is filed as "Pending triage" (never lost).
5. Optional: leave `COPILOT_USE_LLM` at its default `true` to let the Copilot use the LLM for planning and wording; set it to `false` to keep it rules-only (no Groq calls).
Free-tier note: Groq's vision model is limited to about 8,000 tokens/min and a daily token cap; heavy use will rate-limit.

## 4. Operations runbook
| Task | How |
|---|---|
| Wake the API before a demo | open `https://civicmind-api-vaii.onrender.com/health/ready` a few minutes earlier (an UptimeRobot monitor every 5 minutes on that URL mostly prevents sleeping; free Render hours cover one always-on service) |
| Redeploy after code changes | commit and push to `main`; Render and Vercel redeploy automatically. Watch Render > Logs |
| Change a setting | Render > Environment > edit > Save (redeploys). Frontend variables need a Vercel redeploy |
| Change the website address (custom domain / new Vercel URL) | update `CORS_ORIGINS` on Render to the exact new origin |
| Add a real officer | PowerShell in `backend/`: `$env:DATABASE_URL="<neon>"; .venv\Scripts\python scripts/create_officer.py --email x@y --name "Name" --role officer --department road` (hidden password prompt, 12+ chars). Same command resets a password. Departments: road, streetlight, water_supply, drainage, garbage, other |
| Reset everything to demo data | `seed_demo.py 400 --reset` against Neon (WIPES users and complaints) |
| Database schema change | edit `models.py`, run `alembic revision --autogenerate -m "..."` in `backend/` (with `DATABASE_URL` pointing at a scratch DB), commit; the container applies it at start. Never edit tables by hand |
| Backup | `pg_dump "<neon direct address>" > civicmind-YYYY-MM-DD.sql` monthly; test a restore once. Neon free plan has limited point-in-time history; check it |
| Rotate `JWT_SECRET` | generate a new one, set in Render, redeploy; everyone must log in again |
| Local run | see `00_START_HERE.md` section 6 |
| Docker locally | `docker compose up --build` (needs `JWT_SECRET` and `POSTGRES_PASSWORD` in `.env`; app on http://localhost:8080) — never tested on the owner's machine |

## 5. What can break after weeks of no attention (and the fix)
| Symptom | Cause | Fix |
|---|---|---|
| Website loads, API calls fail with a CORS message | frontend URL changed or differs from `CORS_ORIGINS` | update `CORS_ORIGINS`, redeploy |
| First request is very slow / times out | Render free instance asleep; Neon paused | open `/health/ready` and wait 30–60 s; use a monitor |
| Everyone logged out after a restart | `JWT_SECRET` missing (the production guard prevents this) | set it |
| New photos land in "Pending triage" | `CLASSIFIER=mock`, or Groq quota/key/model retired | set Groq variables (3) |
| Copilot answers plain | LLM unavailable | expected and safe |
| Map grey | tile server blocks a deployed site | set `VITE_TILE_URL` to a keyed provider (MapTiler free key, restrict to your domain) and redeploy |
| Deploy fails on `alembic` | schema drift | read the log; add a migration |
| Database full | photos in Postgres (<= 8 MB each) | move photos to object storage (S3/R2), or delete old test photos |
| Render says Dockerfile not found | root-directory/Dockerfile path interpretation | use `./backend/Dockerfile` with root directory empty and context `backend` |
| `/docs` visible publicly | FastAPI default | optional: disable docs in production |

## 6. Things that were NOT done (do before real users)
Monitoring/alerts, a Groq key, a keyed map-tile provider, an independent security review of the auth/role code (a stronger model was promised for one review pass and was never run), email/SMS verification, a privacy policy, backups, a custom domain, photo moderation, an admin UI, rate limits on complaint creation. See `09_LIMITATIONS_AND_LOOPHOLES.md`.

## 7. GitHub
Repository https://github.com/lp-0406/civic-ai , branch `main`. History: `fdb9fd0` (GitHub's initial commit with the MIT LICENSE), `179071f` (platform, Copilot, ML lab results), merge `26fb7be`, `725da7e` (restyle, committed as "modified: frontend"). `.gitignore` excludes secrets, venvs, `node_modules`, `data/raw/`, databases, all `*.zip`, model weights. CI (`.github/workflows/ci.yml`) runs ruff + pytest and the frontend build on every push. The research prototype is NOT in this repo.
