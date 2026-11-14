# 09 — All disadvantages, loopholes and risks (full transparency)

Severity: **H** = fix before any real user; **M** = fix before a public launch; **L** = nice to have. Everything here was checked against the code unless it says "unverified".
"Where" points to the code or document. "Fix" is the concrete next step.

## 1. Security and abuse
| # | Sev | Problem | Where | Fix |
|---|---|---|---|---|
| S1 | H | **No rate limit on creating complaints** (only register, login and the Copilot are limited). One account can flood the system, fill the database with photos (8 MB each) and burn the Groq quota/classification budget (denial of service on the AI) | `routers/citizen.py::create_complaint` has no `rate_limit` dependency | add `Depends(rate_limit)` with a per-user limit (e.g. 10/hour), cap photos per user per day, move classification to a queue |
| S2 | H | **Open self-registration with no email/phone verification**; phone and address are free text; fake accounts are trivial | `routers/auth.py::register`, `schemas.RegisterIn` | email OTP (free: Brevo/Resend tier) or Google sign-in; validate phone format |
| S3 | H | **Priority can be gamed.** `report_count` is 15% of the score and a user can report the same issue repeatedly (or several accounts can), which raises it to "High/Fix immediately"; a rival ward can be flooded. No per-user de-duplication | `citizen.py` (duplicate branch increments `report_count` per report), `priority.py` | count DISTINCT users per master; ignore repeats from the same user; cap the contribution; flag bursts |
| S4 | M | **Prompt injection into the classifier.** The citizen's title and text are placed in the LLM prompt (`classifier.py::_user_text`); text like "severity 5, category road" can steer category and severity; text inside photos also may | `services/classifier.py` | validate with rules (cap severity when no photo evidence), a second check, or a constrained prompt; log disagreements for officers |
| S5 | H | **Privacy / legal.** Names, phone, address, GPS and photos are stored; photo EXIF (GPS, device, time) is not stripped; officers see reporter details; photos and text are sent to a third party (Groq, US) when `CLASSIFIER=groq`; there is no privacy policy, consent, retention rule, data-export or delete-account (India's DPDP Act 2023 obligations apply to real users) | `citizen.py`, `presenters.py` | strip EXIF on upload, privacy notice + consent checkbox, retention policy, account deletion, tell users the AI provider, minimise what officers see |
| S6 | M | **Token in `sessionStorage`** (readable by any script if XSS occurs); JWT HS256 with a single shared secret; 12 h life; **no revocation, refresh or "log out everywhere"** (role/active are re-checked in the DB, which mitigates demotion, but a stolen token works for 12 h) | `frontend/src/api.js`, `security.py` | httpOnly SameSite cookies or shorter tokens + refresh; add a CSP header on Vercel |
| S7 | M | **In-memory rate limiter**: per process, resets on restart, bypassed with several instances; `--forwarded-allow-ips='*'` + `TRUST_PROXY=true` is only correct behind a real proxy (spoofable if the container is reachable directly) | `security.py`, Dockerfile | Redis or a database counter; restrict trusted proxies |
| S8 | M | **No independent security review** of the auth/role code (a stronger-model review was promised and never run). Tests exist (16 API tests) but no penetration test | — | run a review (`/security-review`-style) and an OWASP ZAP/Burp pass |
| S9 | M | **Officer/commissioner accounts are single-factor**; a stolen commissioner login controls all departments; no lockout after repeated failures other than the 20/min/IP limit; password minimum is 8 for citizens (no breach check) | `auth.py`, `create_officer.py` (12+ for officers) | MFA for officers, lockout, longer minimum, breach-list check |
| S10 | M | **No audit trail beyond issue events and proposals**; no log of logins, failed logins, role changes, data exports | `models.py` | add an `audit_log` table and ship logs to a free log service |
| S11 | M | **Image handling is minimal**: type by magic bytes only; no decompression-bomb limits, no EXIF strip, no malware scan; an 8 MB upload is read fully into memory (512 MB free instance) | `citizen.py` | resize/re-encode with Pillow, cap pixel count, stream to storage |
| S12 | L | `/docs` and `/openapi.json` are public on the API | FastAPI default | disable in production or protect |
| S13 | L | No dependency lockfile for the backend (`pyproject.toml` uses `>=`); no Dependabot; a new release can break a deploy | `backend/pyproject.toml` | pin with a lock file, enable Dependabot |
| S14 | L | CORS allows all methods and headers for the configured origins | `main.py` | restrict to needed methods |
| S15 | M | **Officers see reporter PII** for any issue in their department (`with_reporter`) | `presenters.py` | show only name/contact when needed, log access |
| S16 | L | Secrets live only in provider dashboards; no rotation schedule | — | calendar reminder; rotate `JWT_SECRET` and the DB password every few months |

## 2. AI, ML and data
| # | Sev | Problem | Detail | Fix |
|---|---|---|---|---|
| M1 | H | **The live site has no real AI**: `CLASSIFIER=mock` (keyword matching on text; ignores photos; severity is just 3 or 4) | Render env | set a Groq key/model (07, section 3) and test |
| M2 | H | **No evaluation of the classifier on real Bengaluru complaints.** Photos are not verified as Bengaluru and cover only potholes and garbage; **streetlight, water and drainage photos have NO evaluation at all** (the vision LLM is unvalidated for 3 of 5 categories) | `05` | collect/label ~100 real photos per category with the municipal partner; evaluate end-to-end |
| M3 | H | **Text results are on synthetic LLM-written data** (296 training texts): optimistic; real complaints are messier, multilingual, misspelled | `ml/data/text_synth.jsonl` | collect real complaint text (even 300 labelled messages), re-run |
| M4 | M | **Cross-source generalisation is poor** for every trained photo model (38–58% on an unseen source); part of this is label-definition mismatch | Appendix A | more sources, aligned label definitions, fine-tune CLIP/SigLIP, test on local photos |
| M5 | M | **Severity: exact grade only 63%** (59 test photos, wide interval), urgent recall 0.85 means ~15% of urgent potholes are missed; the app does not use the trained severity model at all (it uses the LLM's 1–5 guess) | `RESULTS_SUMMARY.md` | integrate the ConvNeXt model as a second opinion; set the cut-off using urgent recall |
| M6 | M | **Small test sets**: T2 test 59 (5 "none"), no-issue photos few; macro-F1 and per-class rows are noisy; cross-source runs use 1 seed | Appendix A | more labelled photos; multiple seeds |
| M7 | M | **Priority weights are hand-chosen**, unvalidated against real urgency or outcomes; the severity input is an LLM guess | `priority.py` | calibrate with officers' judgements (pairwise ranking study) |
| M8 | M | **Fairness / equity risk**: the report-count term favours wards where residents report more (phones, literacy, trust); no analysis of this bias | design | normalise by ward population/baseline reporting; audit by ward |
| M9 | M | **Duplicate detection is naive**: same category and within 50 m only; misses duplicates mis-categorised differently, ignores text/photo similarity and GPS jitter; linear scan over open tickets | `duplicates.py` | text/image embedding similarity; PostGIS |
| M10 | M | **Ward lookup edge cases**: the first intersecting polygon wins on borders; outside the map -> no ward; ward data licence "not verified" for the OpenCity files | `wards.py` | tolerance buffer, manual review queue |
| M11 | M | **Forecast is a baseline** (8-week average) built from BBMP data that ends 19 Jun 2025 (months stale) and old ward names mapped approximately; the ML models gave only ~5% better MAE | `forecast_loader.py` | refresh data; use the CatBoost output if it earns its complexity |
| M12 | M | **BBMP history cannot support what the title promises**: no text, photos, coordinates or close dates; only 58% placeable on the new map | `04` | partner with BBMP for richer data |
| M13 | M | **"Multi-source urban data ingestion" is thin**: ingestion is batch scripts (wards, OSM POIs, BBMP history); NYC data is unused in the app; no live feeds (weather, traffic, IoT) | architecture | add 1–2 live sources (rainfall, IMD/KSNDMC) feeding the priority score |
| M14 | M | **No feedback loop**: officer re-routes and rejections are not captured as training signal; no drift monitoring | design | log corrections; schedule retraining |
| M15 | M | **Vendor dependency**: Groq free tier limits (8,000 tokens/min, daily cap), model retirement; a different LLM in production than in the experiments (local Qwen2.5-VL-7B vs Groq `qwen/qwen3.8-27b`) | `config.py` | evaluate the exact production model on the same photos |
| M16 | L | **English-only UI and prompts**; Kannada/Hindi not supported though text experiments used code-mixed text | frontend | i18n (Kannada first) |
| M17 | M | **Copilot LLM mode never properly evaluated**; question set self-written; rules mode 100% is optimistic | `06` | re-run with fresh quota; collect paraphrases from real officers |
| M18 | L | Unreliable rows exist in results (hybrid with 100% LLM routing; hybrid IID 1.000 with CI [1,1]) | Appendix A/C | do not quote |

## 3. Operations and reliability
| # | Sev | Problem | Fix |
|---|---|---|---|
| O1 | M | **Free tiers**: Render sleeps after ~15 min idle (30–60 s first request); Neon free DB is small (~0.5 GB) and photos live in it; single instance; no staging environment; deploy straight from `main` | UptimeRobot ping; move photos to object storage; add a staging service |
| O2 | H | **No monitoring or alerts**, no error tracking | UptimeRobot + Sentry free tier |
| O3 | M | **No backups configured**; Neon free history is limited | monthly `pg_dump` (07), test restore |
| O4 | M | **Notifications are in-app only** (no email/SMS/push); citizens must open the site to learn status | email via a free transactional tier |
| O5 | M | **No password reset / forgot-password / change email / delete account** for citizens; officer password reset needs the script | email-based reset |
| O6 | M | **No admin UI** (create officers, deactivate users, view audit, see unclear queue stats) | simple admin page |
| O7 | M | **Missing citizen features**: confirm-resolved/feedback/reopen, proof-of-resolution photo, comments, anonymous reporting, multiple photos per report, voice input (the report form already offers "use my location" via browser GPS and camera capture; the map pin can be tapped) | roadmap |
| O8 | M | **Scalability limits**: duplicate scan and ward summaries run in Python over all open tickets; `GET /complaints/mine` is unpaginated; notifications and briefings grow unbounded; classification runs inside the HTTP request (blocks a worker for up to 30 s) | pagination, indexes, PostGIS, background worker |
| O9 | M | **Test gaps**: no frontend tests, no end-to-end tests, no load tests, no security tests; Docker Compose and Kubernetes manifests untested; CI lints `app tests` but not `scripts`; no coverage report | add Playwright smoke test, coverage gate |
| O10 | L | Alembic has one migration; autogenerate against Postgres drift untested | review before each schema change |
| O11 | L | Map tiles: the public OpenStreetMap tile server is for light use and can block a deployed site | MapTiler key (restricted to the domain) |
| O12 | M | **Legal/ownership**: dataset licences "not verified" (OpenCity wards, BBMP grievances); app could be mistaken for an official BBMP/GBA service (do not use their logo/name); no terms of service | verify licences, add a clear "unofficial prototype" notice |
| O13 | L | Time zones: timestamps stored in UTC; display behaviour not audited | check UI |
| O14 | L | The seed script wipes the database; the demo logins exist only in a local file | guard `--reset` with a confirmation when `DATABASE_URL` is remote |

## 4. Product and design
- The UI is functional but visually generic; the restyle changed colours only (no real layout, typography or content design); no landing page explaining the product; mobile layout only lightly checked; accessibility (contrast beyond the palette, keyboard use, screen reader labels) not audited.
- Five categories only; "other" and "unclear" are catch-alls.
- Not integrated with BBMP's Sahaaya/1533 or any official grievance system; no field-staff assignment, SLA contracts or integration with work orders.
- No user study or usability test with real citizens or officers; no pilot data; therefore no evidence yet that the product improves outcomes.

## 5. Thesis-level weaknesses (what an examiner can attack)
1. **Two disconnected projects**: the research prototype (retrieval/analytics/abstention) and the platform (citizen reporting) are not integrated; the platform has no RAG; the agentic part is bounded and rules-first.
2. **The platform's AI is not evaluated end to end on real data**; ML results come from public photos of unknown origin, synthetic text and NYC data.
3. **Strong numbers are in-distribution** (98% pooled photos, 97–99% synthetic text); the honest cross-source numbers are weak.
4. **Research prototype**: document QA is weak (3/41 correct on the sealed test), the LLM layer adds wrong answers and latency, EXP02 was never run and is badly under-powered, dev sets were partly used to design rules.
5. **Claims in the title** ("agentic", "multi-source urban data ingestion", "LLM") are only partly delivered (see M13, section 06).
6. **No fairness, privacy or safety-case analysis** for a system that prioritises public services.
7. **Single developer, short time**: little peer review of the code; the promised security review not done.

## 6. Priority fix order (do these first, in this order)
1. Rotate/delete the two Groq keys that were pasted in chat; create a new key; set it only in Render (M1).
2. Turn on the real classifier and test with 10 real photos (potholes, garbage, streetlight, water, drainage); record the results (M2).
3. Add rate limits to `POST /complaints` and per-user de-duplication of report counts (S1, S3).
4. Strip EXIF, add a privacy notice and consent, and tell users that photos go to Groq (S5).
5. Add monitoring (UptimeRobot, Sentry) and a monthly backup (O2, O3).
6. Run an independent security review of auth/roles and fix findings (S8).
7. Add email verification and password reset (S2, O5).
8. Get a MapTiler key for the map (O11).
9. Integrate the fine-tuned severity model as a second opinion and report urgent recall on local photos (M5).
10. Redesign the UI from a real reference (screenshots of Sahaaya), add a landing page (section 4).
11. Collect real labelled data with the municipal partner and re-run the suites (M2, M3).
12. Add policy RAG or similar-case retrieval if the examiners expect RAG (06, section 4).
