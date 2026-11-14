# 02 — The research prototype track (`civicmind-ef1e56f`)

This is the project behind the paper / second review. It is **separate** from the platform and is NOT on GitHub. Location on the owner's laptop:
`C:\Desktop\civic -v3\civicmind-ef1e56f-transfer-20261025\civicmind-ef1e56f` (a git repo, branch `product-v2`, last commit `45af955` on 12 Nov 2026; tag `v0.1-paper` marks the paper system;
branch `main` is the transferred baseline). **BACK THIS UP**: push it to a private GitHub repo, or zip the folder. The older transfer zip (`...-20261025.zip`) does NOT contain the product-v2 work.
Copies of its most important documents are in `docs/handoff/research_prototype/` and are merged into `COMPLETE_HANDOFF.md`.

## 1. What it is
An evidence-grounded municipal Q&A system. Every answer is (a) a figure computed by tested code from a trusted dataset, (b) a verbatim quote from an approved report, or (c) a refusal that says why.
It is **not** the citizen-reporting product; it is the "trustworthy decision intelligence" research core. It is deterministic by default; an optional local free LLM layer exists.
Python 3.13, `src/civicmind/`, tests in `tests/` (about 1045 tests at transfer), evaluation code in `eval/`, data/manifests in `data/`, scripts in `scripts/`, web app in `docs/WEB_APP.md` (served by `scripts/serve.py`).

Data (trusted vs approved vs quarantined) — from `docs/CIVICMIND_V1_SYSTEM.md`:
| Data | Status | Used for |
|---|---|---|
| MoRTH Annexure 47 (million-plus cities x traffic violation), 2019–2024 | trusted | roads analytics |
| BWSSB monthly ward consumption, Jul 2025 – Mar 2026 (8 trusted months) | trusted | water analytics, city and ward |
| MoRTH "Road Accidents in India" 2019 and 2023 | approved | document retrieval |
| BWSSB -> BBMP-198 ward crosswalk | reviewed 2026-11-11 | ward questions (policy `ward_crosswalk_join@v1`) |
| pdfplumber table artefact `tables@v1.1` | experimental, hash-verified | table rows for the LLM reader |
| BWSSB Apr–Jun 2025, Jan 2026; MoRTH 2024 report; census; waste | quarantined / not trusted | refused |
Standing data rules: never commit `tanker_2019.csv` (address column); BWSSB staged data has no licence and the tanker data is CC BY-NC, so neither may be admitted; staged data is never promoted without review.

## 2. Pipeline (first applicable step wins)
1 Deterministic analytics (planner -> feasibility -> trusted ingest -> analytics -> evidence), accepted only if intent, domain, metric, period and entity match the question (`orchestrator/acceptance.py`);
2 protected refusals stand (injection, prediction, untrusted/quarantined data...); 3 mixed questions are split; 4 approved documents: BM25 (SQLite FTS5 `porter unicode61`) over chunk v1 with edition guards, figure + entity rules, exact table references;
5 (optional LLM) understanding: a local LLM rewrites the question; grounding rejects rewrites that add/drop a year, month, number, place, category or measure; 6 (optional LLM) reading: the LLM picks one of at most 6 passages and copies a quote; code verifies the quote is verbatim and every number is in it.
The LLM never computes a number, never chooses a dataset, and never overrides a protected refusal (`NEVER_OVERRIDE`).

## 3. EXP01 (frozen) and EXP02 (prepared, never run on real data as of the last record)
- EXP01: BM25 vs MiniLM (`minilm-l6-v2-256`) on `rag.v1.yaml` (65 items, 38 answerable, SHA-256 `3abd4257…3e85f`). Final run, sensitivity analysis, ledger (5 entries, hash chain) and labels are protected by `scripts/ci_verify_exp01.py` / `_transfer/verify_protected.py` (19 verified, 0 failed, 2 unavailable because the original package ZIPs were not transferred; on `product-v2` it reports 17 verified / 2 unavailable because of source drift — both are accepted).
- EXP02: hybrid BM25 + MiniLM (RRF, k=60) vs each alone. Conditions C0–C5, decision rules D1–D3, gates G1–G8, OPEN-1..OPEN-20 decisions. Approved parameters: `k_rrf=60`, cohort seed 20261108, bootstrap seed 20261109, 10,000 resamples, two-sided exact test alpha 0.05, kappa >= 0.80, cohort shares pilot 0.10 / development 0.25 / calibration 0.15 / test 0.50. Amendments A0–A4 (A3 family+anchor grouping; A4 group-level exact sign test, Option B). Floor `min_test_groups = 40`.
- Code built: cohort assignment, group-cluster bootstrap, grouping diagnostic, group-level test, `rag.v2` annotation schema draft; 168 synthetic tests passing. No real EXP02 questions, cohorts or results existed at the last record.
- Power finding (independent audit, assumptions: 0.084 pooled R@5 difference, 21% non-tied groups, 80% hybrid win rate among non-tied groups): ~45% power at 250 answerable items; ~209 test groups for ~80% power vs one comparator; ~268 vs both. The planned pool (about 100 answerable + 40 abstention) is far too small to confirm H1 — a key honest limitation. Proposed pools of 250–650 were analysed.

## 4. Retrieval measurements (draft/dev sets; engineering only, not research claims)
First review (38 supported questions; hit = gold page in top 5):
| Setup | R@1 | R@5 | MRR |
|---|---|---|---|
| BM25 (API gate) | 0.45 | 0.71 | 0.57 |
| Dense MiniLM | 0.50 | 0.74 | 0.59 |
| Hybrid (RRF k=60) | 0.47 | 0.84 | 0.61 |
| Hybrid + edition filter | 0.53 | 0.89 | 0.66 |
| Hybrid + edition filter + cross-encoder rerank | 0.58 | 0.92 | 0.71 |
Other findings: 34% of chunks exceeded MiniLM's 256-token limit; analytics route p50 about 1.4 s (dataset re-hashing; later 315 ms after YAML caching); end to end only 7 of 38 document questions answered (18%).
Dev comparison (`PRODUCT_V2_CHANGES.md` section 14, same frozen questions; batch 1 = calibration data, batch 2 audited before fixes, so NOT clean held-out):
| Config | Batch | R@5 [95% CI] | Correct answers | Wrong | Abstention | Cited-page precision |
|---|---|---|---|---|---|---|
| BM25 v1 before | 1 | 0.71 [0.52,0.90] | 0.29 | 0 | 1.00 | – |
| BM25 v1 after (production) | 1 | 0.76 [0.57,0.95] | 0.48 | 0 | 1.00 | 0.78 |
| Hybrid v1 after | 1 | 0.90 [0.76,1.00] | 0.57 | 1 | 1.00 | 0.41 |
| Hybrid v2.2 | 1 | 0.86 [0.71,1.00] | 0.48 | 4 | 0.92 | 0.34 |
| BM25 v1 before | 2 | 0.83 [0.70,0.93] | 0.30 | 2 | 1.00 | – |
| BM25 v1 after (production) | 2 | 0.85 [0.73,0.95] | 0.30 | 1 | 1.00 | 0.75 |
| Hybrid v1 after | 2 | 0.80 [0.68,0.93] | 0.50 | 1 | 1.00 | 0.51 |
| Hybrid v2.2 | 2 | 0.90 [0.80,0.98] | 0.43 | 2 | 0.94 | 0.41 |
Release gate (fixed in advance): no more wrong answers than BM25 (target 0), abstention >= 0.95, cited-page precision >= 0.95 and not below BM25, R@5 not lower, end-to-end p95 < 1 s.
**Decision: production stays BM25 + chunk@v1.** No experimental configuration met the precision criterion (hybrid 0.34–0.51).
Cross-encoder reranker (`cross-encoder/ms-marco-MiniLM-L6-v2`, ONNX, Apache-2.0) built and measured but NOT adopted: it saturates (on-topic non-answering passages score > 0.99); dev R@5 fell 0.90 -> 0.71; ~4 s per query on one thread.
chunk@v2.1/v2.2 (heading-aware, token-limited): chunks over 256 tokens 33.3% -> 0%; retrieval did NOT improve (hybrid R@5 0.90 v1 vs 0.76 v2.1; later 0.86–0.90 on v2.2), thresholds fitted to v1 chunk scores let more wrong hits through. Index ids: v1 `f10ba588d120b144` (must stay byte-identical), v2.2 `0613374a6117d41f`.
200-question dev manifest (`dev.v3`, 95 carried + 105 new; `dev.v3.1`, `dev.v3.2` with adjudications ADJ-001..006): R0 baseline answer accuracy 0.44, R@5 0.71, abstention 0.98, 4 wrong answers, citation support 0.31, evidence sufficiency 0.46–0.50.
Phase 4 tables (`tables@v1.1`, about 11.4k rows / 159k cells): best R2c R@5 0.77 vs 0.70, accuracy 0.49 vs 0.44, but 12 wrong vs 4, abstention 0.93 -> fails gate. R2b (loose rows): 19 wrong. Phase 3 field-aware BM25: page precision 0.62 -> 0.83, wrong 4 -> 2, but R@5 0.70 -> 0.60, accuracy 0.44 -> 0.38 -> fails gate.

## 5. Sealed test (test.v1, 100 items, run once on 12 Nov 2026; seal SHA-256 `7ef0615a…`, `eval/test/SEAL.json`)
| Arm | Lenient acc. | Precision when answering | Coverage | Abstention | Wrong (lenient) | Strict acc. | Strict wrong | p50 / p95 latency |
|---|---|---|---|---|---|---|---|---|
| R0 deterministic | 0.37 | 0.85 | 0.41 | 0.92 | 5 | 0.37 | 5 | 42 ms / 0.3 s |
| R0 + qwen2.5:3b | 0.43 | 0.80 | 0.51 | 0.92 | 8 | 0.46 | 6 | 0.2 s / 45.6 s |
| R0 + llama3.2:3b | 0.43 | 0.75 | 0.51 | 0.79 | 11 | 0.42 | 12 | 0.2 s / 34.5 s |
| Closed-book qwen2.5:3b | 0.00 | – | 0.00 | 1.00 | 0 | – | – | 3.4 s / 4.0 s |
| Plain RAG + qwen2.5:3b | 0.09 | 0.15 | 0.55 | 0.79 | 40 | – | – | 23.4 s / 32.8 s |
By domain (correct / expected answers), R0 -> R0+qwen: water analytics 15/16 -> 15/16; roads analytics 10/18 -> 12/18; documents 3/41 -> 5/41; mixed 0/3 -> 1/3.
R0 wrong answers (recorded, not fixed against the test set): T001 (share quoted from the wrong table), T012 ("Since when…" routed to the catalogue), T018 (figure-caption passages instead of the table row), R119 ("average per city" should be refused), G106 (out-of-corpus answered).
Known gaps: comparing two wards (K114) refused; "which State…" without a category (T006) refused by the roads parser.
Hardware for the latency: Ryzen 5 5500U, 7.3 GB RAM, CPU only; about 30 prompt tokens/s and 7–9 generated tokens/s for the 3B models.

## 6. Ward crosswalk (BWSSB -> BBMP 198)
`data/aliases/bbmp_198_wards.csv` (1–129 verbatim from Wikipedia raw wikitext; 130–198 from a summary corroborated by BWSSB names) and `data/aliases/bwssb_ward_crosswalk.yaml`: 202 published rows -> 198 wards: exact 165, transliteration 31 (difflib ratio >= 0.6, high confidence >= 0.8), abbreviation 2 (52, 139), spelling variant 2 (153 Jayangar, 191 Singsandra), locality-in-ward 1 (sidedahalli under 14), unassigned 1 ("Varthur" under 85). Ward 85 is refused at ward level; its rows still count in city totals. 197 resolvable wards checked against independent CSV sums.

## 7. Owner decisions and constraints worth remembering
- "Use all free models. Do not use API keys that cost me any amount of money" (so: Ollama local models; Groq free tier; no paid keys).
- Municipal commissioner/officer verified the question set and ward numbers ("cross verification is done"); sealed test questions may be used.
- The system must never be described as agentic/LLM-powered in the paper's v0.1 description; product-v2 is explicitly separate from paper claims. Do not claim research improvements from dev-set results.
- The question set was exported to an .xlsx for a human validator (11 Nov); a change report (document) was produced as a Claude Doc artifact.
- Open items at last record: OPEN-13 (CPU/GPU decision flips), OPEN-6 margin counts, governance (sealed-test custodian, external hash holder, annotator and adjudicator independence), a larger independent validation set, fix of T001/T012/T018 type errors, OCR of the quarantined 2024 report, adding the Motor Vehicles Act and SLB handbook, water/waste documents.

## 8. How this relates to the platform
- The platform has NO retrieval/RAG code; the research prototype has BM25/MiniLM/hybrid retrieval and could supply a "policy documents" RAG for the Copilot (see `06_COPILOT_AND_AGENTIC.md`).
- Ideas that transfer: refusal/abstention discipline, "every number must appear in the evidence" checks (reused in the Copilot's faithfulness check), sealed evaluation discipline, honest reporting.
- A natural thesis story: Part 1 trustworthy retrieval/analytics (this track), Part 2 citizen-facing platform that applies the same safety principles (the platform).
