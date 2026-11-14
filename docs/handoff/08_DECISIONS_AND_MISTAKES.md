# 08 — Decisions (with reasons) and mistakes / bad decisions (with fixes and lessons)

Be generous with yourself: most of these were found and fixed during the build, which is the process working. They are listed so that nobody repeats them.

## A. Key decisions and why
| # | Decision | Reason | Consequence |
|---|---|---|---|
| D1 | Build a NEW project `civicmind-platform` instead of bending the research prototype | the prototype is an evidence-grounded Q&A system with abstention; the owner wanted citizen reporting + officer prioritisation | two repos; the research repo stays untouched and frozen |
| D2 | FastAPI + SQLAlchemy + React/Vite | fast to build, testable, free hosting | no async worker; classification runs inside the request |
| D3 | The AI must be optional: `mock`/Groq/Claude classifiers, rules-first Copilot, TF-IDF fallback | free tiers die, models get retired; a civic app must keep accepting reports | the live site currently runs the mock classifier |
| D4 | If the classifier fails, file the report as `unclear` ("Pending triage") instead of rejecting it | never lose a citizen's report | the commissioner must triage unclear reports; no UI queue statistic for how many |
| D5 | Role and `is_active` read from the DB on every request, never trusted from the JWT | revoked/demoted users take effect immediately | one extra DB read per request |
| D6 | Officers can only be created by script, never via the public register endpoint | prevents self-promotion | no admin UI; password resets need the script |
| D7 | Priority is an explainable weighted formula, recomputed on read, with a per-term breakdown | officers must see why; no outcome data exists to learn weights | weights are hand-chosen and unvalidated |
| D8 | "Fix immediately" additionally requires severity >= 4 | an old harmless issue must never be labelled urgent | |
| D9 | Duplicate merge: same category, <= 50 m, open master | simple, explainable; `unclear` never merges | linear scan over open tickets (no PostGIS); a user can inflate counts by repeating (see 09) |
| D10 | Photos stored in the database | ephemeral disk on free hosts | DB size limit (0.5 GB on Neon free) |
| D11 | Production guard: refuse to start without a 32+ char `JWT_SECRET` or with SQLite | avoid silent data loss/logout storms | |
| D12 | 369-ward GBA map (Nov 2025) as the primary map; keep the 243-ward map for old BBMP data | the map must be current; old complaints use old ward names | only ~58% of old complaints could be placed |
| D13 | Demo data uses real BBMP category/ward/status with synthetic text/location/time | no text or coordinates exist in the real data | must never be presented as real complaints |
| D14 | Local open vision model on a GPU for experiments instead of the Groq free tier | Groq's 8,000 tokens/min made the image run take hours and die | results come from Qwen2.5-VL-7B 4-bit, not the app's Groq model, so LLM rows are not identical to what the app would do |
| D15 | Third photo source (Pune) + cross-source protocols | one source per class made ~100% meaningless | honest but low cross-source scores |
| D16 | Report macro-F1, per-class precision/recall, within-one-level and urgent recall, not just accuracy | uneven classes; safety cares about missed urgent potholes | |
| D17 | Do not tune for a target accuracy (owner wanted 80–90s) | tuning on test data would be dishonest | the report says the real numbers |
| D18 | Copilot: fixed tools, no generated SQL, citizen text hidden from the LLM, numbers verified, human approval for actions | prompt-injection and hallucination safety | limited flexibility |
| D19 | Neon + Render + Vercel, all free | the owner cannot pay; Render's free DB expires | cold starts, small DB |
| D20 | Keep the `mock` classifier in production until a key exists | no secret available | live demo shows no real AI |
| D21 | Pastel palette with Karnataka-flag accents | the owner asked for Bengaluru/Sahaaya-like colours; official colours could not be verified | not an official palette; owner still found the layout generic |
| D22 | Research track: keep BM25 + chunk v1 in production, hybrid/reranker/chunk v2 experimental | pre-registered release gate was not met (cited-page precision 0.34–0.51 for hybrid) | honest, but headline retrieval numbers stay modest |

## B. Mistakes and bad decisions, with what happened and what to do instead
### Strategy and process
1. **A month on the wrong product.** From 25 Oct to 11 Nov the work went into an abstention/evidence Q&A prototype and a heavy statistical protocol (EXP02), while the title and the owner's intent were a citizen-reporting + decision platform. The mismatch was only discovered on 13 Nov. Lesson: write the product in one paragraph and a demo script on day 1 and re-check it against the title weekly.
2. **EXP02 protocol over-engineered relative to data size.** The planned pool (about 100 answerable + 40 abstention) gave ~45% power; ~209–268 test groups would be needed. Lesson: do the power analysis BEFORE writing code for the statistical machinery.
3. **Rushed deadlines.** The owner had ~3 days of Claude Pro left when the platform was started, so much was built in two days. Lesson: leave a day for security review, polish and documentation.
4. **Plan/time confusion about model usage.** The owner asked repeatedly which model (Opus/Sonnet) to use; Sonnet was used for most platform work; the promised stronger-model security review of auth/roles was never run.

### Data
5. **Text labels leaked.** The first synthetic "other"/"unclear" classes contained pothole text (101 leak rows; regenerated to 39; filtered; 31 removed). Lesson: always run a keyword-leak filter and read samples.
6. **Image split bug.** One group chained all pothole photos, so val/test lacked road photos; results were discarded. Lesson: assert per-class counts per split and that no group spans splits.
7. **Image task T1 was trivial** (classes came from different datasets), giving ~100%. The owner correctly distrusted it. Fix: pooled and cross-source protocols.
8. **Cross-source drop is partly label mismatch** (HF garbage = bins, Pune garbage = litter; HF has almost no no-issue photos). Lesson: align class definitions before comparing sources.
9. **Used a 243-ward map that was out of date**, until the owner downloaded the 369-ward map. Cloudflare blocked automated download (HTTP 403); correctly not bypassed.
10. **Synthetic text only.** No real citizen text exists; every text score is optimistic.
11. **Demo data looks real.** Real category/ward/status plus invented text/location could mislead viewers if not labelled.
12. **Pune near-duplicates across splits are possible** (only 3-photo grouping).

### Engineering
13. **Four copies of the image experiment** shared one Groq quota; background jobs died with their shell; hours lost (found 14 Nov 00:32).
14. **Heredoc/quoting failures** in complex shell commands; fix: write scripts to files.
15. **Windows encoding errors** (cp1252 printing Kannada/arrows). Fix: UTF-8 / avoid special characters in prints.
16. **Wrong Python used for scripts** (`python` instead of `.venv\Scripts\python`): `No module named 'shapely'`. Fix: always use the venv python.
17. **`-I` (isolated) flag broke an import** (`fetch_pune.py` imports `common`). Fix: run without `-I`.
18. **Backspace characters in a regex** (`_WRITE_ACTION`, from `\b` in a non-raw string) left "Delete all rejected issues" unrefused; fixed with `chr(92)+"b"` and a test.
19. **Naive vs aware timestamps** in briefings on SQLite. Fixed by normalising time zones.
20. **mDeBERTa NaN loss** from fp16 weights under transformers 5; models now load float32.
21. **CORAL ordinal head collapsed** twice (argmax decoding; a 30.5% run with zero spread); final version uses the threshold rule and still did not help.
22. **8 epochs under-trained the encoders** (XLM-R 85% vs 95–97.8% at 20). Lesson: check training curves before ranking models.
23. **Smoke test did not cover big models**, so real-run problems (zero-shot prompt crash, run_all wiping caches) appeared late. Lesson: smoke-test every path once on a tiny subset.
24. **Image zero-shot crash** (missing prompts) found in the GPU run; fixed GPU-side.
25. **GPU bundles multiplied** (v1, v2, v2-lite, v3), causing confusion about what to delete. Lesson: one bundle name, version in a file, delete old ones.
26. **Few-shot severity prompt**: the first zero-shot prompt never defined none/low/medium/severe (27%); a rubric + labelled examples fixed part of it (54%).
27. **README drift:** README still says photos are on local disk, Railway is the deploy target; fixed in this documentation pass (see README).

### Evaluation honesty
28. **Reported-but-unreliable rows:** hybrid with confidence gating sending 100% of texts to the LLM (MuRIL), and hybrid IID accuracy with CI [1,1]. Do not quote these.
29. **Copilot LLM evaluation was invalid** (quota exhausted, 0 of 48 handled by the planner); documented rather than hidden.
30. **Self-authored test set and router** (Copilot rules 100%) are optimistic; the sealed research test.v1 shows realistic numbers.
31. **Small test sets**: T2 has 59 test photos (5 "none"), so macro-F1 and class rows are noisy.
32. **Different LLMs in different rows:** Groq `qwen/qwen3.8-27b` (run A text 97%) vs local Qwen2.5-VL-7B 4-bit (86.9%); never compare them.

### Security and secrets
33. **Two Groq API keys were pasted into the chat** (and so sit in the local transcript files). They must be revoked. Lesson: paste keys only into the host's secret field.
34. **Demo credentials file** written to `backend/DEMO_CREDENTIALS.txt` (git-ignored; the owner's laptop only). Do not commit.
35. **The seed script wipes data** (`--reset`); using it on the wrong database would be destructive.
36. **No rate limit on complaint creation or on the whole API** (only auth and Copilot); anyone can register and spam (see 09).

### Git and deployment
37. **`git init` in `civicmind-platform` while the terminal was one folder up**; the owner got "not a git directory". Always `cd civicmind-platform`.
38. **GitHub repo created with README/.gitignore/LICENSE options**, producing a remote-only commit; first push rejected "non-fast-forward"; fixed with `git pull --allow-unrelated-histories`. Lesson: create an EMPTY repo for an existing project.
39. **Restyle was committed under a useless message** ("modified: frontend").
40. **Deployed with the mock classifier**, so the live site demonstrates no AI.
41. **Pasted Neon's "agent setup" prompt into chat** — harmless; it was not executed (it would have installed global tools).
42. **Gitignore initially excluded the earlier result folders** (`results_gpu`, `results_lab_run1`) and caches, which would have made the documentation unreproducible from GitHub; corrected in this pass.

### Design
43. **Restyle changed colours only**; layout, typography and structure stayed generic ("AI slop" verdict). Lesson: design needs layout, type and content, not just a palette; use a real reference (screenshots of the Sahaaya app).
44. **Used a not-verified "Bengaluru official" colour idea**: no source for Sahaaya/GBA colours was found; the palette is from the Karnataka flag.

### Research track
45. **Thresholds fitted on 34 items; question-word list written after seeing dev data** (documented as optimistic).
46. **Dev set partly leaked** (batch 1 calibration data; batch 2 audited before fixes), so dev numbers are not research claims.
47. **Cross-encoder saturated** and chunk v2 did not help; time spent on components that were not adopted (documented as negative results — still valuable for the thesis).
48. **LLM layer with 3B local models adds wrong answers** (+1–3) and tens of seconds of latency on CPU.
