# 01 — History and timeline (everything that happened, in order)

Source: the seven Claude Code working sessions stored on the owner's laptop (`C:\Users\<user>\.claude\projects\C--Desktop-civic--v3\*.jsonl`, about 88 MB; these contain the
full conversations, and ALSO the two Groq keys that were pasted in chat — treat those files as sensitive and rotate the keys), plus the two code repositories and their git logs.
Times below are the owner's local time (IST, UTC+5:30) unless the machine is named.

The owner is an MTech student building a final-review / major project and a paper. They are a beginner at web deployment, have no money for paid APIs (stated twice: "even $1 I can't afford"),
use a Windows laptop (Ryzen 5 5500U, 7.3 GB RAM, CPU only) and, at times, a college machine with an NVIDIA RTX A4000 (16 GB).

## Phase 0 — The research prototype exists (before 25 Oct 2026)
- Project "CivicMind" v0.1: a deterministic, rule-based, trust-aware municipal decision-intelligence prototype (no LLM, no website, no agent).
  It answers questions about Bengaluru ward water consumption (BWSSB) and Indian road accidents (MoRTH) and **refuses** when evidence is missing. A paper (tag `v0.1-paper`) describes it.
- Experiment EXP01 (BM25 vs MiniLM retrieval over the two approved MoRTH reports) was finished and frozen with hashes and a ledger. EXP02 (hybrid retrieval) was in preparation.
- It was developed on the college GPU workstation, then moved to the laptop as `civicmind-ef1e56f-transfer-20261025.zip` (338 files hash-checked; 1045 tests passed, 8 skipped).

## Phase 1 — Session 4d64476d (25 Oct, ~40 min)
Owner pasted a long "reconnaissance and controlled handoff" prompt. Claude did a read-only audit and wrote `docs/experiments/EXP02_DECISION_BRIEF.md` (the open protocol decisions OPEN-7, -9, -15, -17, -20, BM25 None-vs-0, rounding). Owner: "I will review the brief and record decisions myself."

## Phase 2 — Session efb1e71a (7–9 Nov): EXP02 preparation, extremely controlled
Owner ran a strict, approval-by-approval protocol (only "Approve", "Accept recommendations", "Propose a value", "Approve 0.80"). Outputs, all in the research prototype repo:
- Parameters approved: `k_rrf = 60` (Cormack et al. 2009), cohort seed 20261108, bootstrap seed 20261109, 10,000 bootstrap resamples, two-sided exact test at alpha 0.05, Cohen's kappa >= 0.80 on the annotation pilot.
- Amendments A0–A4: A3 = group questions by connected components of same `family_id` + same normalised `anchor` (shared gold pages are NOT a link); A4 = the confirmatory H1 test is a group-level paired exact sign test (Option B), requiring hybrid to beat BOTH BM25 and MiniLM; McNemar and cluster bootstrap are secondary; floor `min_test_groups = 40` (fail-closed).
- Code: cohort assignment, group-cluster bootstrap, grouping diagnostic, group-level exact test, `rag.v2` schema draft; 141 then 168 synthetic tests, all passing.
- A power analysis found the planned pool far too small: about 45% power at 250 answerable items; roughly 209 test groups (one comparator) and 268 (both comparators) needed for ~80% power under the stated assumptions. This was a major finding.
- No real EXP02 questions, cohorts, or results were created in this session. EXP01 stayed untouched (19 verified / 0 failed / 2 unavailable).

## Phase 3 — Session e60cdc91 (9–11 Nov): "product-v2" of the research prototype
Starting point was a review report: only 7 of 38 answerable document questions got an answer end-to-end (18%); 23 of 31 misses were router blocks. Measured retrieval on 38 questions: BM25 R@1 0.45 / R@5 0.71 / MRR 0.57; MiniLM 0.50/0.74/0.59; hybrid RRF 0.47/0.84/0.61; hybrid + edition filter 0.53/0.89/0.66; + cross-encoder rerank 0.58/0.92/0.71.
Work done on branch `product-v2` (details and numbers in `02_RESEARCH_PROTOTYPE_TRACK.md`):
- Router fixes so numeric/causal questions reach documents; query parsing (Indian number grouping, hyphen compounds, acronyms).
- Hybrid retrieval, cross-encoder reranker (built, **not adopted**: it saturates), specific-term coverage guard, chunk v2.1/v2.2 (built, **not adopted**).
- Analytics acceptance check (an analytics answer must match domain, metric, period, entity) — fixed failure E11.
- Evaluation: dev sets grown 33 → 89 → 200 questions, schema v2/v2.1, metric library (Recall@1/3/5/10, MRR@10, nDCG@5, evidence precision/sufficiency, citation precision/support), bootstrap CIs, release gate (no extra wrong answers, abstention >= 0.95, citation page precision >= 0.95, no R@5 loss, p95 < 1 s).
- v0.2 phases: field-aware BM25 (not promoted), table/chart evidence (not promoted), query-aware retrieval.
- Owner asked: "why are our scores like 50%… I need 80–90%" and "can we implement LLMs… will it be too deviating?" Claude gave an honest loophole list; owner said data is fixed, questions are sealed (checked by a municipal officer), build the whole system, **use free models only**.
- Built: BBMP 198-ward crosswalk for BWSSB data, a local free LLM layer (Ollama `qwen2.5:3b`, `llama3.2:3b`; understanding = rewrite + grounding; reading = verbatim quote verified by code), sealed `test.v1` (100 questions, SHA-256 sealed before any run), comparison harness, web app + API v2 for external reviewers.
- Sealed test results (run once, 12 Nov): see `02_...` (R0 deterministic: precision when answering 0.85, 5 wrong; R0+qwen2.5:3b: +10 points coverage, 8 wrong; plain RAG with the same model: 40 wrong of 100).
- Git history of this repo ends at commit `45af955` (12 Nov): "Web app + API v2 for external reviewers".

## Phase 4 — The pivot (13 Nov 16:09): the platform
Owner's first message in the platform sessions (paraphrased): the system they wanted was never the abstention/evidence Q&A. They wanted **a platform where citizens report potholes, dead streetlights, drainage/water issues
by photo or text; the location is set from the pin; issues are segregated into categories; municipal commissioners/agents see which area has which problem and a priority**, matching the title "CivicMind AI: an agentic decision intelligence platform… using LLM and multi-source urban data ingestion".
They also said the second review "went okay", a paper might or might not be published, and their Claude Pro subscription had about 3 days left, asking which model to use.
Claude's verdict: what existed was a different product; the research code is useful as a separate project. Decision: build a NEW project `civicmind-platform` beside it and leave the research repo untouched.

Platform build, 13 Nov (Claude Sonnet for the bulk; a stronger model suggested only for a final auth/role security review, which has NOT happened yet):
- 16:21 scaffold: FastAPI + SQLAlchemy backend, React + Vite frontend; 13 tests.
- 16:25 Groq key tested; the default Llama vision model was unavailable on that key; `qwen/qwen3.8-27b` accepted images, so it became the default.
- 16:27 officer dashboard (ward cards, map, queue, ticket detail with a per-term priority breakdown).
- 16:33 Needed real ward boundaries. OpenCity was behind a Cloudflare bot check (HTTP 403) and Claude refused to bypass it; the owner downloaded files by hand later. Meanwhile DataMeet's 243-ward 2022 map (CC BY-SA 2.5 IN) was imported.
- 16:42–16:45 auth, citizen and officer routers, 21 tests, frontend pages, an end-to-end test in the browser pane.
- 17:00–17:35 ML experiments started with the Groq free tier: image experiment (Hugging Face pothole and garbage photos), text experiment (LLM-written synthetic complaints), NYC 311 resolution-time model. 4,082 hospitals/schools fetched from OpenStreetMap; the 10% POI term of the priority score was wired in. 26 tests.
- The synthetic text first had label leaks ("other"/"unclear" classes contained pothole text): 101 leaks, regenerated to 39, filtered. Later 31 more rows were removed.
- Groq's free tier (8,000 tokens/min for the vision model) throttled everything; background jobs died with the shell; four copies of the image run ended up sharing the quota (found and killed on 14 Nov).

## Phase 5 — 14 Nov (00:30–08:30): data, GPU run 1, lab suite, Copilot, deployment hardening
- 02:21 owner asked how current the data/maps are. Answer: the 243-ward map was the 2022 delimitation; a 369-ward GBA map exists (Nov 2025). Owner downloaded the OpenCity KML/CSV files; they were imported (369 wards, ward_ids like `North-2`; the 243 map kept for placing old BBMP complaints).
- 02:28 owner pasted a SECOND Groq key in chat. 02:46 owner asked for "complete full codes and zip" to run on the college GPU machine; GPU bundle v1 created.
- GPU machine (RTX A4000 16 GB): local `Qwen2.5-VL-7B-Instruct` in 4-bit replaced the throttled Groq calls. First GPU run produced `ml/results_gpu/` (see `05_ML_EXPERIMENTS.md`, run B).
- 03:25 owner asked for a rating of the project (answered). 03:54 data/category document produced as a Claude Doc "CivicMind AI: categories and data sources" (https://claude.ai/artifact/3p9jHCuHHgBLQWiQm1rxio). 03:57 architecture diagram. 04:03 model comparison table. 04:24 "why ResNet?" 04:41 "advanced models to compare?".
- 05:19 Claude wrote the full "lab suite" (`ml/lab`): 7 text-classic families, 3 embedding models, 5 fine-tuned multilingual transformers, LoRA Qwen, zero-shot LLM, hybrids; image frozen/fine-tuned CNNs and transformers, DINOv2, CLIP, SigLIP, ordinal head, ablations; tabular (NYC, Bengaluru forecasting, rejection). GPU bundle v2 / v2-lite.
- 06:19–07:31 owner: "tackle the agentic part… must keep working 2 months untouched". Built: Officer Copilot, proposals, daily briefing, forecast baseline from real BBMP history; production hardening (ENV guard, Postgres normalisation, photos in DB, proxy-aware rate limit, Alembic migration, Dockerfile, railway.json, vercel.json, netlify.toml); 51 tests; Copilot evaluation of 48 questions.
- 07:31 lab-suite results (run C) arrived. They showed: pooled image task was trivial (artifact), severity weak (46–63%), vision LLM 27%, under-trained transformers (8 epochs), a MuRIL hybrid degenerate. Owner: "99/100% is overfit; I want 80–90s; are we using precision/recall/F1?"
- 07:37 owner could not collect own labelled photos, so Claude found a third photo source (Pune "Urban Civic Issues" dataset, Mendeley Data, CC BY 4.0), added cross-source evaluation protocols, severity metrics (within-one-level, urgent recall), a few-shot vision-LLM severity prompt, precision/recall tables, 20-epoch default for transformers. Bundle v3 built.
- 08:11 owner: "Yes, I'll run it" (bundle v3 on the GPU machine).

## Phase 6 — 14 Nov (afternoon): v3 GPU run, GitHub, restyle
- GPU run v3 (GPU clock 13:58 → 16:28, 2 h 30 min): all suites finished, no failed model. Results copied back as `results_lab.zip` and analysed: `docs/RESULTS_SUMMARY.md` (and Appendix A).
- GitHub: owner created `lp-0406/civic-ai` (License MIT chosen on GitHub, which created a remote commit; the first push was rejected "non-fast-forward"; fixed by `git pull --allow-unrelated-histories`). `git init` had been done in `civicmind-platform` while the owner's terminal was one folder up (confusion about "not a git directory").
- UI restyle (pastel palette with Karnataka-flag accents, soft yellow header, rounded pills). Owner's verdict after deploy: "still like AI slop" — colours only, layout and typography unchanged (see 09).

## Phase 7 — 14 Nov (evening): deployment, step by step
Owner had never used any of these services. Chosen: **Neon (database) + Render (API) + Vercel (frontend), all free.** Steps performed (details in `07_DEPLOYMENT_RECORD.md`):
1. Neon project `civic-ai` in Singapore, Postgres only (Better Auth, storage, functions, AI gateway, realtime all declined). The owner pasted Neon's "set up your agent" prompt; it was NOT executed (not needed).
2. Render Web Service `civicmind-api` (Docker, root directory `backend`, Singapore, Free, health check `/health/ready`), env vars `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, `CLASSIFIER=mock`. Deploy succeeded in 1 min 10 s; `/health/ready` returned `{"status":"ready"}`.
3. Demo data seeded into Neon: 6 officers, 3 citizens, 399 complaints (real BBMP-derived category/ward/status), 604 forecast rows. First attempt failed (`No module named 'shapely'`) because plain `python` was used instead of the venv python.
4. Vercel project `civic-ai` (root directory `frontend`, preset Vite, `VITE_API_URL` = the Render URL) → https://civic-ai-red.vercel.app. Vercel first proposed importing the whole repo as a multi-service project; the owner chose "Import single project" on the frontend row.
5. `CORS_ORIGINS` on Render changed to the Vercel URL. Verified by a CORS preflight check (the API returned `access-control-allow-origin: https://civic-ai-red.vercel.app`).
6. Owner could log in; no errors. Remaining: real AI (needs a Groq key), monitoring, the design polish, a security review.

## Phase 8 — This documentation (14 Nov, 15:39 onwards)
Owner requested "full documentation of everything, including bad decisions, every metric, all disadvantages and loopholes, and a rating out of 10", for use without Claude Code, paste-able into a friend's Claude Code. These files are that deliverable.

## Questions the owner asked that shaped decisions (and the short answers given)
- "Is this agentic? Where is RAG? Do we need it?" → The Copilot is a bounded tool-using agent; the platform has no RAG; RAG belongs to the research prototype; optional policy-RAG could be added (see 06).
- "Which models/metrics are in the backend?" → Only the Qwen vision LLM through Groq (currently `mock`) and an optional TF-IDF fallback; experiment models are not wired in.
- "Render or Railway? Anything better?" → free options compared; Render + Neon + Vercel chosen (Render free Postgres expires after ~30 days; Railway has only trial credit).
- "Does the city of the dataset matter?" → No: the app must detect a pothole/garbage regardless of origin and never show a source or city.
