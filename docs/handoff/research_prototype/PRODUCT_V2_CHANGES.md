# Product v2: deliberate design changes (branch `product-v2`)

The paper describes the system tagged `v0.1-paper` (BM25 in production, MiniLM for evaluation
only, no LLM). Everything below is product engineering on `product-v2`. None of it changes
EXP01 or its claims (`scripts/ci_verify_exp01.py` gates that in CI).

## 1. Documents may quote figures (changes an architecture rule)

`docs/architecture.md` says the `rag` layer "must not answer numeric questions". v2 relaxes this:
when analytics refuses, a numeric ("how many", "what share", …) or causal ("why …") question may
be answered from documents **only** when a cited passage has a number within 80 characters of a
query term. The answer is headed "Figures quoted from the report" and carries the caveat that
it is a quoted figure, not a CivicMind value. Analytics keeps priority; protected refusals
still stand. Open: causal questions should become "The report states …" quotes (plan P5.2).

## 2. Target years are not editions

"by 2030", "until 2025", "goal for 2030" no longer restrict or refuse retrieval
(`router.edition_years`). Before, "by 2030" refused a 2019 question as `rag.edition_unavailable`.

## 3. Manifest parsing is cached by file identity

Analytics spent ~90% of a warm request parsing 47 YAML manifests. `catalog/yaml_cache.py`
caches the *parsed data* keyed by (path, size, mtime_ns) and uses the libyaml C loader. Every
call still stats every manifest, so a status change on disk (quarantine, withdrawal) is seen on
the next request. Each caller validates a fresh model from a deep copy; nothing mutable is
shared. Dataset bytes are still hashed on every query (not yet cached).

Measured (this machine, one question, warm): 1,769 ms → 315 ms p50.

## 4. Hybrid retrieval exists but is NOT the default

`retrieve(..., method="hybrid")`: BM25 and dense, each filtered to the allowed editions
*before* ranking, fused with RRF (k = 60), one hit per page. The interim evidence gate passes a
hit when BM25 or cosine clears its stage 2E threshold. On the draft dev set this raises R@5 from
0.71 to 0.90 but lets 3 unsupported answers through, so production stays on BM25 until the
cross-encoder gate replaces the interim one. The API still refuses any gate other than BM25.

## 5. Query parsing

The BM25 match expression adds phrase and alias alternates: Indian-grouped numbers as token
phrases ("4,49,002" → "4 49 002"), hyphen compounds split and joined ("e-DAR"), over-speeding
spellings, and NH/TRW/IRAD/MPC expansions. This changes BM25 scores, so the 21.78 threshold
(fitted on 34 EXP01 items) is now further from calibrated; it is replaced in plan P4.

## Evaluation used for these decisions

`eval/dev_metrics.py` on `eval/questions/dev.v1.draft.yaml` (21 supported, 12 absent; single
labeller, unreviewed; no EXP01 gold page used). Reports in `eval/reports/dev/`. Engineering
guidance only.

## 6. Cross-encoder reranker: built, measured, NOT adopted

`rag/rerank.py`: `cross-encoder/ms-marco-MiniLM-L6-v2` (Apache-2.0), revision `233902d2…`,
`onnx/model.onnx` SHA-256 pinned (matches the Hub's LFS hash; downloaded 2026-11-10 with the
project owner's approval), thread count from `CIVICMIND_ONNX_THREADS` (1 for evaluation).
`retrieve(..., method="hybrid_rerank")` reranks 20 fused candidates.

Finding: on this corpus the ms-marco model saturates. On-topic but non-answering passages
score above 0.99 ("electric vehicle accidents" → 0.999 on generic vehicle pages), so a
probability threshold cannot separate answerable from unanswerable questions. With reranking,
dev R@5 fell from 0.90 (hybrid) to 0.71 and latency rose to ~4 s per query on one thread. The
gate was calibrated anyway (`eval/dev/calibrate_rerank.py`, objective fixed in advance): no
threshold reached 0 unsupported answers; the tie-break gave 0.995. Kept for later work, not used.

## 7. Specific-term coverage guard (hybrid and hybrid_rerank)

A hit is citable only if it contains at least half of the question's *specific* terms: query
terms in ≤ 2% of chunks, excluding years and a fixed list of question words (`QUESTION_WORDS`).
This is what stops "How many electric vehicle accidents…" and "…Silk Board junction…" from being
answered with generic accident pages. Caveat: the question-word list was written after seeing
the draft dev set, so the dev numbers below are optimistic until a fresh set confirms them.

## 8. chunk@v2.1: built, meets its own exit test, NOT adopted

The config `version` is part of the index id, so it must be bumped on any change to
`chunk_structured` (the index build refuses to overwrite an id with different bytes).

`StructuredChunkConfig` (separate type, so the chunk@v1 config, its index id and its bytes are
unchanged; the v1 index `f10ba588d120b144` still verifies). Heading-aware, token-limited by the
MiniLM tokenizer, contents pages and chart-axis lines dropped, `context` (title, edition, page,
section) used for indexing but never quoted. `scripts/chunk_audit.py`: v1 33.3% of chunks over
the 256-token limit (max 731); v2 0% (max 235). Known gap: the 2019 report's contents pages are
not detected (different layout).

Retrieval did not improve on the dev set: hybrid R@5 0.90 (v1) vs 0.76 (v2.1, after fixing a
bug that merged a new section into the previous chunk). Two causes seen: (a) four dev questions ask "which table shows …", whose gold
pages are list-of-tables pages that v2 drops; (b) the BM25 and cosine thresholds were fitted to
v1 chunk scores and pass more wrong hits on v2. R@1 and MRR moved up slightly. All differences
sit inside the 95% intervals of a 21-item set.

## Dev results (draft set: 21 supported, 12 absent; engineering only)

| Configuration | R@5 | Supported answered correctly | Unsupported | Abstention |
|---|---|---|---|---|
| BM25, chunk@v1 (production) | 0.71 | 0.29 | 0 | 1.00 |
| Hybrid + coverage guard, chunk@v1 | **0.90** | **0.52** | 1 | 1.00 |
| Hybrid + rerank (0.995) + guard, chunk@v1 | 0.71 | 0.48 | 3 | 1.00 |
| BM25, chunk@v2.1 | 0.62 | 0.29 | 0 | 1.00 |
| Hybrid + guard, chunk@v2.1 | 0.76 | 0.38 | 4 | 1.00 |

Production default stays BM25 + chunk@v1. Candidate for the next default: hybrid + guard on
chunk@v1, once the dev set is reviewed and enlarged and the one unsupported answer is understood.

## 9. Analytics answers must match the question (production fix, FR-001)

An analytics answer is no longer accepted just because the pipeline returned `answered`.
`orchestrator/acceptance.py` `check_analytics` compares the question with the answer's own record:
- intent: a coverage summary only answers an availability question;
- domain;
- metric (deaths, injuries or accidents);
- edition years, including reference periods in the evidence;
- city names.

A mismatch (`analytics.{intent,domain,metric,period,entity}_mismatch`) is treated as a refusal: documents may then be tried, and the mismatched value is never returned. On the existing question sets this rejects exactly two answered questions: E11, and a water ranking whose reference period is only in its evidence. The rule was widened for the second, so only E11 is now rejected.

## 10. Numeric evidence and excerpts

- **Entity rule.** When a numeric question names an entity (a capitalised word after the first, except scope words such as India or Ministry), a cited passage must have a figure within 80 characters of that entity, as well as near a query term (`figure_supported`).
- **Excerpts.** A sentence longer than 320 characters (often a flattened table) is no longer cut from its start. A window is placed at the best anchor-term position and extended so that it never ends inside a run of figures (at most 480 characters).
- The coverage guard is unchanged, and its fingerprint still equals the freeze.

## 11. Table-reference questions (FR-008, designed on batch 1)

- "Which table …" and "Table 1.4" questions are now document-eligible.
- "Table 1.4" / "Table 2.1(a)" is matched as one phrase. Previously the digits were split into single tokens and dropped.
- A top-k candidate that contains exactly the named reference is admitted as evidence even below the BM25 threshold (`names_reference`). No threshold was changed.

## 12. chunk@v2.2 (experimental; v1 unchanged)

- Contents pages are now also detected by a "Page No(s)" header plus entry lines. This catches the 2019 report's p8–14; 16 contents pages are detected in total, and none is indexed.
- On table pages, the column-header lines are carried in the `context` of later chunks (`table_header`). They are indexed but never quoted.
- `scripts/chunk_audit.py` also reports section-boundary crossings (0) and chunks with headers (2,125).
- The new index is `0613374a6117d41f`. The v1 index `f10ba588d120b144` and its verification are untouched.

## 13. Dev schema v2 and baseline (docs/eval/DEV_SCHEMA_V2.md)

- **Route-aware items.** Each item records its expected route, expected values with tolerance, evidence groups and accepted refusal codes.
- **Outcomes.** Each item gets one outcome: correct, correct refusal, over-refusal, routing failure, wrong value, unsupported answer (with audit subtype) or answered when a refusal was expected.
- **Corrections.** Label corrections are versioned adjudications; dev.v1 files are unchanged.
- **Seed items.** Batch 3 adds 4 analytics and 2 ambiguous items, with values computed directly from the raw CSVs.
- **Baselines.**
  - Pre-correction: `eval/baselines/pre-correction-ca46103.json`.
  - Post-correction: `eval/baselines/post-correction.json`, recorded at the commit that holds these changes.

## 14. Comparison on the same frozen questions (dev.v2.draft; engineering only)

Batch 1 (21 answer, 12 refuse) is calibration data, and the table-reference rule was designed on it. Batch 2 (40 answer, 16 refuse) was audited before these fixes, so it is **not** a clean held-out set: none of these numbers support a research claim. "Before" rows are the committed `ca46103` reports re-scored under v2 rules (`eval/dev/rescore_v1_reports.py`).

| Config | Batch | R@5 [95% CI] | Correct answers [95% CI] | Wrong answers | Abstention | Cited-page precision |
|---|---|---|---|---|---|---|
| BM25 v1, before | 1 | 0.71 [0.52, 0.90] | 0.29 [0.10, 0.48] | 0 | 1.00 | — |
| **BM25 v1, after (production)** | 1 | 0.76 [0.57, 0.95] | 0.48 [0.24, 0.71] | **0** | 1.00 | 0.78 |
| Hybrid v1, before | 1 | 0.90 [0.76, 1.00] | 0.52 [0.33, 0.76] | 1 | 1.00 | — |
| Hybrid v1, after | 1 | 0.90 [0.76, 1.00] | 0.57 [0.38, 0.76] | 1 | 1.00 | 0.41 |
| BM25 v2.2 | 1 | 0.76 [0.57, 0.95] | 0.43 [0.24, 0.67] | 0 | 1.00 | 0.83 |
| Hybrid v2.2 | 1 | 0.86 [0.71, 1.00] | 0.48 [0.29, 0.71] | 4 | 0.92 | 0.34 |
| BM25 v1, before | 2 | 0.83 [0.70, 0.93] | 0.30 [0.18, 0.45] | 2 | 1.00 | — |
| **BM25 v1, after (production)** | 2 | 0.85 [0.73, 0.95] | 0.30 [0.18, 0.45] | **1** | 1.00 | 0.75 |
| Hybrid v1, before | 2 | 0.80 [0.68, 0.93] | 0.48 [0.33, 0.63] | 4 | 0.94 | — |
| Hybrid v1, after | 2 | 0.80 [0.68, 0.93] | 0.50 [0.35, 0.65] | 1 | 1.00 | 0.51 |
| BM25 v2.2 | 2 | 0.75 [0.60, 0.88] | 0.23 [0.10, 0.35] | 1 | 1.00 | 0.71 |
| Hybrid v2.2 | 2 | 0.90 [0.80, 0.98] | 0.43 [0.28, 0.58] | 2 | 0.94 | 0.41 |

Batch 3 (seeds):
- BM25: 4/4 analytics values correct, 2/2 ambiguous questions refused.
- Hybrid v1: 4/4 values correct, but answered the ambiguous Q01 from a document (FR-013).

Latency: route p50 is about 45–57 ms and p95 under 80 ms for document questions. Analytics seeds run at p50 124–243 ms on this machine.

### Acceptance criteria for replacing the production retriever (fixed before this decision)

A replacement must satisfy all of the following on an independent, sealed validation set:
1. No more wrong answers than BM25. The target is 0 unsupported answers.
2. Abstention accuracy ≥ 0.95.
3. Cited-page precision ≥ 0.95 and not below BM25.
4. R@5 not lower than BM25.
5. End-to-end p95 < 1 s.

**Decision:** production stays **BM25 + chunk@v1**.
- No experimental configuration meets criterion 3: hybrid's precision is 0.34–0.51.
- Hybrid v2.2 also fails criteria 1 and 2.
- No independent validation set exists yet.
- Hybrid, the reranker (available, disabled) and chunk@v2.2 remain experimental.

The gains in BM25 on batch 1 (correct answers 0.29 → 0.48) come from FR-008, which was designed on batch 1, so they are in-sample.

## 15. v0.2 Phase 1: metric library and schema v2.1 (docs/eval/SCHEMA_V2_1.md)

- **New package `eval/evalkit/`:**
  - retrieval: Recall@1/3/5/10, MRR@10, nDCG@5 with graded relevance;
  - evidence: evidence precision, evidence sufficiency, citation page precision, citation support rate;
  - report: bootstrap intervals, breakdowns;
  - schema: v2.1 validator and the v2 → v2.1 upgrade view.
- **`eval/dev_metrics_v3.py`** reuses the v2 outcome definition unchanged. It adds the metrics above, breakdowns by domain, question type and difficulty, and the hashes of the manifest, configuration and scorer.
- **No historical file changed.** On dev.v2.draft it reproduces all 95 v2 item outcomes exactly.
- **New finding on R0 (BM25 + chunk v1):** citation support is only 0.27–0.37, and evidence sufficiency 0.46–0.50. Page precision overstates what the quoted evidence shows.

## 16. v0.2 Phase 2: canonical 200-item dev manifest (docs/eval/DEV_V3_MANIFEST.md)

- **EXP02 page reservation** (`eval/dev/reserved_pages.yaml`): 165 of 331 eligible pages, seeded and hash-recorded, made before any new question was written.
- **`eval/questions/dev.v3.yaml`:** 200 items in schema v2.1, 95 carried read-only from dev.v2 and 105 new.
  - Gold spans, source hashes and analytics values (from the raw CSVs) are computed by the builder.
  - Every refusal has a reason; known failures sit in a regression split.
  - The builder rejects reserved pages, unverifiable spans and near-duplicates.
- **Schema change:** `untrusted_period` added to the refusal reasons.
- **R0 baseline on dev.v3:** answer accuracy 0.44, R@5 0.71, abstention 0.98, 4 wrong answers, citation support 0.31. Fresh table questions are much harder (fresh_check R@5 0.44).
- **Deviations** are documented in the manifest doc: composition, mostly table questions, missing number annotations on carried document items, single labeller.

## 17. v0.2 Phase 4: table and chart evidence (experimental; docs/V02_PHASE4_TABLES.md)

- **Structured table artefact `tables@v1.1`** (pdfplumber, from the hash-verified PDFs): about 11.4k rows and 159k cells, each cell with its column header, value, missing flag, unit and period. Production text extraction and indexes are untouched.
- **`NumericEvidenceVerifier`:** chart axis labels and nearby numbers never count as entity-value evidence, and years are not figures. Entity values need a table cell (right row, period, scope and metric) or a linking sentence.
- **`TableRowIndex`:** experimental table-row retrieval. Both options are off unless passed to `Router`.
- **Label correction:** N031 adjudicated (ADJ-003) in a new manifest, `dev.v3.1`; dev.v3 is unchanged.
- **Results on dev.v3.1:**
  - R2c (rules + strict rows) has the best retrieval and accuracy: R@5 0.77 vs 0.70, accuracy 0.49 vs 0.44.
  - It fails the release gate: 12 wrong answers vs 4, abstention 0.93.
  - R2b (loose rows) failed: 19 wrong answers.
  - Production stays on R0.

## 18. v0.2 Phase 3: field-aware BM25 (experimental; docs/V02_PHASE3_FIELDS.md)

- **`rag/index_fields.py`:** the same v1 chunks, ranked over body, title, edition, headings, table captions, column headers and row labels, with weights fixed in advance. Opt-in via `Router(field_index=...)`.
- **Threshold:** recalibrated on the calibration splits only, by a rule fixed before running (`eval/v02/calibrate_fields.py`).
- **Results on dev.v3.1:**
  - page precision 0.62 → 0.83, wrong answers 4 → 2, R@1 0.37 → 0.43;
  - but R@5 0.70 → 0.60 and answer accuracy 0.44 → 0.38;
  - fails the release gate (Recall@5 reduced, precision < 0.95). Production stays on R0.
