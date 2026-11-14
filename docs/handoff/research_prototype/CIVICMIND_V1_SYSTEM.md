# CivicMind 1.0: system design (trusted data + verified retrieval + local LLM)

CivicMind answers questions about Bengaluru water (BWSSB) and Indian road accidents (MoRTH). Every answer is either:
- a figure computed by tested code from a trusted dataset,
- a verbatim quote from an approved report, or
- a refusal that says why.

The optional LLM layer runs on **free, local models only** (Ollama: `qwen2.5:3b`, `llama3.2:3b`). No paid API is used anywhere.

## Pipeline (first applicable step wins)

```
question
  │
  ├─ 1. Deterministic analytics (planner → feasibility → trusted ingest → analytics → evidence)
  │      answer accepted only if intent, domain, metric, period and entity match the question
  │      (acceptance.check_analytics)
  ├─ 2. Protected refusals stand (injection, prediction, untrusted/quarantined data, …)
  ├─ 3. Mixed questions split ("… and what/how …"); each part answered on its own
  ├─ 4. Approved documents: BM25 over chunk v1, edition guards, figure + entity rules,
  │      exact table references
  │
  └─ (optional) LLM layer, only on a refusal it may legitimately resolve
       ├─ 5. Understanding: local LLM rewrites the question into canonical form(s);
       │      grounding rejects any rewrite that adds or drops a year, month, number, place,
       │      category or measure, or keeps a placeholder; the rewrite is answered by steps 1–4
       │      and an analytics answer is re-checked against the ORIGINAL question
       └─ 6. Reading: the LLM picks one of ≤6 passages (BM25 chunks + strict table rows,
              same edition scope as step 4) and copies a quote; code verifies the quote
              is verbatim, the answer's numbers are in the quote, and the entity, period and
              table scope match; the chart and axis rules apply; otherwise the refusal stands
```

**The LLM never computes a number, never chooses a dataset, and never overrides a protected refusal.**

`NEVER_OVERRIDE` (in `orchestrator/llm_router.py`) covers:
- prediction, currency ("latest/now") and prompt injection;
- untrusted or quarantined data, and any ingest failure;
- unavailable editions;
- unresolved or unknown wards;
- a missing period or entity;
- unsupported units (except a roads *report* question about a rate, which the verified reader may quote).

Cross-domain and cross-edition refusals stand unless the question explicitly asks two separate things.

## Data

| Data | Status | Used for |
|---|---|---|
| MoRTH Annexure 47 (million-plus cities × traffic violation), 2019–2024 | trusted | roads analytics |
| BWSSB monthly ward consumption, Jul 2025 – Mar 2026 (8 trusted months) | trusted | water analytics, city and ward |
| MoRTH *Road Accidents in India* 2019, 2023 | approved | document retrieval |
| BWSSB → BBMP-198 ward crosswalk | reviewed 2026-11-11 | ward questions (policy `ward_crosswalk_join@v1`) |
| pdfplumber table artefact `tables@v1.1` | experimental, hash-verified | table rows for the LLM reader |
| BWSSB Apr–Jun 2025, Jan 2026; MoRTH 2024 report; census; waste | quarantined / not trusted | refused |

**Ward crosswalk.** `data/aliases/bwssb_ward_crosswalk.yaml` maps all 202 published rows to the 198 official wards:

| Resolution | Rows | Examples |
|---|---|---|
| exact | 165 | |
| transliteration | 31 | Hebbal → Hebbala |
| abbreviation | 2 | K.R. Puram |
| spelling variant | 2 | Jayangar, Singsandra |
| locality in ward | 1 | sidedahalli under ward 14 |
| unassigned | 1 | "Varthur" published under 85 |

**Ward 85 is refused at ward level** and excluded from ward rankings; its rows still count in city totals. All 197 resolvable wards are checked against independent CSV sums in `tests/test_wards.py`.

## Evaluation protocol

| Set | Items | Role |
|---|---|---|
| `dev.v3.2` | 200 | development: rules and prompts were designed here. Versioned adjudications ADJ-001…006; v3 and v3.1 are kept byte-identical. |
| `test.v1` | 100 | **sealed** 2026-11-11 (SHA-256 `7ef0615a…`, `eval/test/SEAL.json`, committed before any run). 40 document questions written from EXP02-reserved pages; analytics values computed independently from the CSVs. Run once per configuration. |

**Arms compared on the same items:**
- **R0:** deterministic CivicMind, the production default.
- **R0 + LLM** with `qwen2.5:3b`, and with `llama3.2:3b` as a robustness arm.
- **LLM closed-book:** the model answers from memory, with no retrieval.
- **Plain RAG + LLM:** top-4 BM25 passages from all reports, no scoping, no verification.

**Scoring:**
- **Strict** (`eval/dev_metrics_v3.py`): an answer counts only if it cites a gold page or gives the expected value on the expected route.
- **Lenient, value-based** (`eval/v02/lenient.py`): applied identically to every arm, including the baselines that cannot cite.
- **Selective metrics:** coverage, precision when answering, abstention accuracy, wrong-answer count.
- **Latency:** measured on the development laptop (Ryzen 5 5500U, 7.3 GB RAM, CPU only).

## Results on the sealed test set (test.v1, run once, 2026-11-12)

The seal was verified before the run (`build_test_v1.py --check` → True). Each configuration was run exactly once and nothing was tuned afterwards. Full table: `eval/reports/v02/test.v1.comparison.md`.

| Arm | Lenient acc. | Precision when answering | Coverage | Abstention | Wrong (lenient) | Strict acc. | Strict wrong | p50 / p95 latency |
|---|---|---|---|---|---|---|---|---|
| **R0** deterministic | 0.37 | **0.85** | 0.41 | 0.92 | **5** | 0.37 | **5** | 42 ms / 0.3 s |
| R0 + qwen2.5:3b | **0.43** | 0.80 | **0.51** | 0.92 | 8 | **0.46** | 6 | 0.2 s / 45.6 s |
| R0 + llama3.2:3b | 0.43 | 0.75 | 0.51 | 0.79 | 11 | 0.42 | 12 | 0.2 s / 34.5 s |
| Closed-book qwen2.5:3b | 0.00 | – | 0.00 | 1.00 | 0 | – | – | 3.4 s / 4.0 s |
| Plain RAG + qwen2.5:3b | 0.09 | 0.15 | 0.55 | 0.79 | **40** | – | – | 23.4 s / 32.8 s |

**By domain** (R0 → R0 + qwen; correct answers / items expecting an answer):

| Domain | R0 | R0 + qwen |
|---|---|---|
| Water analytics | 15 / 16 | 15 / 16 |
| Roads analytics | 10 / 18 | 12 / 18 |
| Documents | 3 / 41 | 5 / 41 |
| Mixed | 0 / 3 | 1 / 3 |

**Reading the results:**
- **The analytics paths generalise.** On unseen questions, every water and roads answer R0 gave was correct, apart from one roads item (R119). Every ward value was checked against independent CSV sums.
- **Document QA is the weak part.** Most document questions are refused (over-refusal), not answered wrongly.
- **The free local LLM layer** adds coverage (+10 points) and strict accuracy (+9 points). It costs 1–3 extra wrong answers and adds tens of seconds of CPU latency.
- **The baselines show why the verification exists.** Plain RAG with the same model answers 55% of questions but is wrong on 40 of 100. A closed-book model answers nothing.

**R0 wrong answers on test.v1** (recorded as findings, not fixed against the test set):

| Item | Failure |
|---|---|
| T001 | Quoted a share from the wrong table (pedestrian deaths, not registered vehicles). The figure guard does not check the topic. |
| T012 | "Since when …" was routed to the catalogue intent; the catalogue text was returned. |
| T018 | Annexure figure question answered with figure-caption passages instead of the table row. |
| R119 | "Average … per city" should be refused as unsupported; a document passage was quoted instead. |
| G106 | Out-of-corpus question (Karnataka seat-belt fine) answered with seat-belt passages. |

**Known gaps:**
- Comparing two wards (K114) is refused: only one ward per question is supported.
- Questions asking "which State …" without a violation category (T006) are refused by the roads parser before the documents are searched.

## How to run

```
# web app + API v2 for reviewers (see docs/WEB_APP.md)
.venv-py313\Scripts\python.exe scripts/serve.py [--llm qwen2.5:3b] [--lan --access-key KEY]

# deterministic system, one question
python scripts/ask.py "How many over-speeding deaths did Lucknow record in 2024?"

# with the local LLM layer (Ollama running; models pulled once: ollama pull qwen2.5:3b)
python -c "from civicmind.orchestrator.router import Router; from civicmind.orchestrator.llm_router import LLMRouter; from civicmind.llm.client import OllamaClient; from civicmind.rag.tables import TableStore; r=Router(); print(LLMRouter(r, OllamaClient('qwen2.5:3b', root=r.root), tables=TableStore.load(r.root, r.index.corpus)).route('Which State had the most rural fatal accidents in 2023?').text)"

# evaluations
python eval/dev_metrics_v3.py --manifest eval/questions/dev.v3.2.yaml [--llm qwen2.5:3b] --tag NAME
python eval/v02/llm_baselines.py --manifest eval/questions/test.v1.yaml --arm closed_book|plain_rag
python eval/v02/compare_arms.py --manifest eval/questions/test.v1.yaml
python eval/test/build_test_v1.py --check     # verify the sealed test set is unchanged
```

**Reproducing a run.** LLM responses are cached in `data/processed/llm_cache/<model>.jsonl`, keyed by model, messages and options (temperature 0, seed 0). `CIVICMIND_LLM_OFFLINE=1` replays a run from the cache with no model at all.
