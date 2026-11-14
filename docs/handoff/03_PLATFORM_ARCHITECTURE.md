# 03 — Platform architecture (exactly what the code does)

Everything here was read from the code on 14 Nov 2026 (`civicmind-platform`, commit `725da7e` plus later doc edits). File paths are relative to `civicmind-platform/`.

## 1. Stack
| Layer | Technology | Why |
|---|---|---|
| Frontend | React 18.3, React Router 6.26, Leaflet 1.9.4 (maps), Vite, plain CSS (`frontend/src/styles.css`, no UI library) | small, fast static build, free hosting on Vercel |
| Backend | Python 3.13, FastAPI >= 0.115, Uvicorn, Pydantic v2 + pydantic-settings, SQLAlchemy 2, Alembic, PyJWT, `hashlib.scrypt`, httpx, shapely (point-in-polygon, nearest POI) | standard, testable, free-host friendly |
| Database | SQLite for dev/tests; Postgres in production (Neon). Photos stored in the DB (`PHOTO_STORAGE=db`) | hosts with ephemeral disks lose files; DB survives redeploys |
| AI | Groq OpenAI-compatible chat API with vision model `qwen/qwen3.8-27b` (setting `GROQ_MODEL`); alternative Anthropic classifier (`claude-haiku-5-5`); `mock` keyword classifier; optional local TF-IDF text model + hybrid | free tier only; the app must keep working with no AI |
| Maps | OpenStreetMap tiles via Leaflet (`VITE_TILE_URL` can point to a keyed provider such as MapTiler) | free; public OSM tiles are for light use only |
| CI | `.github/workflows/ci.yml`: backend (Python 3.13, ruff, pytest), frontend (Node 22, `npm ci`, `npm run build`) | |
| Containers | `backend/Dockerfile` (python:3.13-slim, runs `alembic upgrade head` then uvicorn on `$PORT`), `frontend/Dockerfile` + `nginx.conf`, `docker-compose.yml` (db + api + web; UNTESTED on the owner's machine), `k8s/base.yaml` (UNTESTED starting point) | Render built the backend Dockerfile successfully |

```
 Citizen browser ──►  Vercel (React static site)  ──HTTPS + JWT──►  Render (FastAPI, Docker)  ──►  Neon Postgres
 Officer browser ─┘                                               │  ├─ classifier ──► Groq vision LLM (optional; mock today)
                                                                   │  ├─ wards.geojson (369 wards), pois.json (4,082 hospitals/schools)
                                                                   │  ├─ priority, duplicates, workflow
                                                                   │  └─ Officer Copilot (tools + rules, optional LLM)
```

## 2. The core flow
1. Citizen registers (name, email, phone, address, pincode, password >= 8) and logs in; receives a JWT (HS256, 12 h).
2. `POST /api/v1/complaints` (multipart): `title` (3–120), `text` (<= 2000), `lat`, `lon`, `address_text`, optional `photo`. Photo limit 8 MB; type is decided from the file's bytes (JPEG/PNG/WebP), not the header. Either a photo or >= 10 characters of text is required.
3. The photo is stored (in the DB when `PHOTO_STORAGE=db`).
4. Classifier returns `{category, severity 1–5, description, confidence}`. Categories: road, streetlight, water_supply, drainage, garbage, other, unclear. If the provider fails or the output is unparseable the report is filed as `unclear` (never lost) for manual triage by the commissioner.
5. Ward: point-in-polygon on `app/data/wards.geojson` (369 GBA wards; property `ward_id` like `North-2`, `ward_name`). Outside Bengaluru: no ward.
6. Duplicate merge: nearest OPEN master ticket of the SAME category within 50 m (setting `DUPLICATE_RADIUS_M`); `unclear` never merges. The new report links to the master (`duplicate_of`), the master's `report_count` increases, its severity becomes the max of the two.
7. Priority (see 4). Notification to the citizen. Event "submitted" (or "another citizen reported the same issue").
8. Officers see the issue; status changes follow the workflow; duplicates follow their master; every change creates an event and a notification to each reporter.

## 3. Data model (`backend/app/models.py`; Alembic migration `0001_initial_schema.py` creates all)
- `users`: id, created_at, email (unique), password_hash (`scrypt$salt$digest`, n=2^14, r=8, p=1), full_name, phone, address, pincode, role (`citizen|officer|commissioner`), department (officers: a category), is_active.
- `complaints`: id, created_at, user_id, title, lat, lon, address_text, note (citizen text), image_path (`db:<uuid>.jpg` or file name), image_blob (deferred, LargeBinary), image_type, category, severity, description (model's one line), confidence, ward_id, ward_name, status, duplicate_of, report_count, priority_score/level/explain (snapshots; live value recomputed on read).
- `complaint_events`: complaint_id, created_at, status, note, actor (timeline).
- `notifications`: user_id, complaint_id, message (<= 400), read.
- `copilot_proposals`: kind (`escalate|reroute`), complaint_id, category (owner department, for scoping), reason, payload JSON, status (`pending|approved|rejected`), decided_by, decided_at.
- `briefings`: scope, day, content JSON, text (daily briefing, built lazily).
- `forecasts`: ward_id, ward_name, category, horizon_weeks (4), expected_total, method, note (loaded from `app/data/forecast_baseline.csv`, 604 rows).

## 4. Priority score (`services/priority.py`, pure function)
`score = 100 x (0.35*severity/5 + 0.25*category_weight + 0.15*min(1, log2(1+report_count)/3) + 0.15*min(1, age_days/(2*SLA)) + 0.10*poi_proximity)`
Category weights: road 0.9, drainage 0.9, water_supply 0.8, streetlight 0.7, garbage 0.5, other 0.3, unclear 0.3. SLA = 7 days (`SLA_DAYS`). POI proximity = max(0, 1 - distance_to_nearest_school_or_hospital / 300 m).
Levels: >= 70 critical ("Fix immediately"), >= 55 high, >= 38 medium, else low; "critical" additionally requires severity >= 4 (otherwise it is downgraded to high). The per-term breakdown (`priority_explain`) is shown to officers. The score is recomputed on every read so open issues rise as they age. The weights are hand-chosen, not learned or validated against outcomes.

## 5. Status workflow (`services/workflow.py`)
`submitted -> approved | rejected`; `approved -> in_progress | rejected`; `in_progress -> resolved`. Rejection needs a reason of >= 5 characters. Progress bar values: submitted 10, approved 35, in_progress 65, resolved 100, rejected 0. Only the owning department's officer or the commissioner can act (`can_act`). Re-routing the category is commissioner-only (`PATCH /api/v1/officer/complaints/{id}/category`).

## 6. API (all JSON under `/api/v1`; interactive docs at `/docs`)
| Method and path | Who | Purpose |
|---|---|---|
| `POST /auth/register` (rate-limited) | public | create a CITIZEN account (officers can never be created here) |
| `POST /auth/login` (rate-limited) | public | returns token + user |
| `GET /auth/me` | any user | current user |
| `GET /categories` | any | category list (without `unclear`) |
| `POST /complaints` | citizen | create a report (see 2) |
| `GET /complaints/mine` | citizen | own reports |
| `GET /complaints/{id}` | owner citizen, or officer of that department / commissioner | detail with events; citizens get 404 (not 403) for others' tickets |
| `GET /complaints/{id}/photo` | same visibility rule | image bytes (`Cache-Control: private, max-age=3600`, `nosniff`) |
| `GET /notifications`, `POST /notifications/read-all` | any user | last 50, mark read |
| `GET /officer/categories` | officer | per-department counts |
| `GET /officer/complaints` | officer | filtered list (category, ward, status, priority, search, sort, limit) |
| `GET /officer/wards` | officer | hotspot summary per ward |
| `POST /officer/complaints/{id}/transition` | officer (own dept) / commissioner | status change with note |
| `PATCH /officer/complaints/{id}/category` | commissioner | re-route |
| `GET /officer/copilot/examples`; `POST /officer/copilot/ask` (rate-limited); `GET /officer/copilot/briefing`; `GET /officer/copilot/proposals`; `POST /officer/copilot/proposals/generate` (rate-limited); `POST /officer/copilot/proposals/{id}/decision` | officer | the agentic assistant (see 06) |
| `GET /health`, `GET /health/ready` | public | liveness; readiness with a real DB round trip |

## 7. Security design (what exists)
- Passwords: scrypt with per-user salt; login runs one scrypt verification even for unknown emails (no timing leak of which emails exist).
- JWT HS256 with `sub`, `role`, `iat`, `exp` (12 h). **Role and `is_active` are re-read from the database on every request** (the token's role is not trusted).
- Role guards: `require_citizen`, `require_officer` (officer or commissioner), `require_commissioner`.
- Production guard (`main.py`): `ENV=production` refuses to start without `JWT_SECRET` of >= 32 characters, or with a SQLite URL.
- Rate limit: in-memory per IP, 20 attempts/min (`RATE_LIMIT_PER_MIN`) on register, login, copilot ask, proposals generate. With `TRUST_PROXY=true` it uses the LAST `X-Forwarded-For` hop (the one the proxy appended).
- CORS: only origins in `CORS_ORIGINS` (comma-separated, no trailing slash).
- Input checks: field length limits (Pydantic/Form), lat/lon ranges, image bytes sniffed, 8 MB cap, photos served only to authorised viewers.
- Copilot: fixed tools, no generated SQL, citizen text never shown to the LLM, numbers verified, refusals (see 06).
- The frontend keeps the token in `sessionStorage` (cleared when the tab closes).

## 8. Wards, POIs and forecast
- `app/data/wards.geojson`: 369 GBA wards from OpenCity "GBA Wards Delimitation 2025" (KML, Dec 2025); attribution file `WARDS_ATTRIBUTION.md`. `wards_243_bbmp2022.geojson` (DataMeet, CC BY-SA 2.5 IN) is kept to place old BBMP complaints. `wards_sample.geojson` is a tiny test fixture. Imported by `scripts/import_wards.py` (supports GeoJSON and KML).
- `app/data/pois.json`: 4,082 points (2,092 hospitals/clinics, 1,990 schools/colleges) from OpenStreetMap via Overpass (`scripts/fetch_pois.py`, ODbL).
- `app/data/forecast_baseline.csv`: 8-week-average baseline per ward and department from real BBMP history (`scripts/build_forecast.py`), loaded on startup when `AUTO_LOAD_FORECAST=true` and the table is empty.

## 9. Scripts (`backend/scripts/`)
| Script | Use |
|---|---|
| `seed_demo.py N [--reset] [--synthetic]` | demo accounts and N complaints from real BBMP 2024–25 category/ward/status; **--reset wipes users and complaints**; writes `backend/DEMO_CREDENTIALS.txt` |
| `create_officer.py` | create or reset a real officer/commissioner; password from a hidden prompt (12+ chars) |
| `build_forecast.py [--model-csv ...] [--weeks 4] [--no-db]` | rebuild the forecast baseline CSV |
| `eval_copilot.py [--mode rules|llm|both]` | evaluate the Copilot on 48 questions |
| `import_wards.py`, `fetch_pois.py`, `real_grievances.py` | data preparation |

## 10. Frontend (`frontend/src`)
Routes (`App.jsx`): `/login`, `/officer/login`, `/register`; citizen (guarded): `/app` (my issues), `/app/new` (report, with map pin), `/app/issue/:id` (progress bar, timeline, photo); officer (guarded): `/officer` (dashboard), `/officer/issue/:id`.
Files: `api.js` (API base from `VITE_API_URL`, token in sessionStorage), `auth.jsx`, `maps.jsx` (Leaflet; `VITE_TILE_URL`, `VITE_TILE_ATTRIBUTION`), `ui.jsx` (badges, progress), `pages/Copilot.jsx` (briefing, ask box, example chips, answer with sources, suggestions with Approve/Dismiss, show-all), `pages/OfficerHome.jsx` (category tiles, hotspot wards, filters, list/map, Copilot).
Styling: pastel palette (cream background, soft-yellow header with a kumkum-red line, pastel priority/status pills, rounded buttons), light + dark mode via CSS variables. NOT an official BBMP/GBA palette (none could be verified).

## 11. Environment variables (backend; `backend/app/config.py`)
`ENV` (dev|production), `DATABASE_URL`, `AUTO_CREATE_TABLES`, `UPLOAD_DIR`, `PHOTO_STORAGE` (db|disk), `AUTO_LOAD_FORECAST`, `TRUST_PROXY`, `CLASSIFIER` (mock|groq|claude), `GROQ_API_KEY`, `GROQ_MODEL`, `LOCAL_TEXT_MODEL`, `HYBRID_MODE` (fallback|local_first), `HYBRID_TAU`, `ANTHROPIC_API_KEY`, `CLAUDE_MODEL`, `JWT_SECRET`, `JWT_HOURS` (12), `RATE_LIMIT_PER_MIN` (20), `DUPLICATE_RADIUS_M` (50), `SLA_DAYS` (7), `POIS_JSON`, `WARDS_GEOJSON`, `CORS_ORIGINS`, `COPILOT_USE_LLM`, `COPILOT_MODEL`.
Dockerfile sets: `ENV=production AUTO_CREATE_TABLES=false AUTO_LOAD_FORECAST=true PHOTO_STORAGE=db TRUST_PROXY=true`. Frontend build-time: `VITE_API_URL`, `VITE_TILE_URL`, `VITE_TILE_ATTRIBUTION`.

## 12. Tests (backend, 51 passing, ruff clean)
`test_api.py` 16 (auth, roles, ticket visibility, workflow, duplicates, photo rules), `test_copilot.py` 21 (tools, scoping, refusals, injection, faithfulness, proposals, briefing), `test_hybrid.py` 5, `test_pois.py` 3, `test_priority.py` 6 = 51 collected, 51 pass (about 55 s). The full list is in Appendix E. There are NO frontend tests and no load or security tests.
