# 10 — Honest rating

**Overall: 6.5 / 10** as an MTech final project built in about two intense days on top of a month of earlier research work. It is a real, running, tested, deployed system with unusually honest evaluation. It is not yet a trustworthy product, and its AI claims are not yet demonstrated on real data.

## How the score was built (each criterion 0–10; weights reflect what an MTech examiner and a real user would value)
| Criterion | Weight | Score | Evidence for the score |
|---|---|---|---|
| Working product (citizen + officer flows, roles, status, maps, notifications) | 20% | 7.5 | Complete flows, 51 passing tests, lint clean, deployed and reachable; but generic UI, no email/SMS, no admin UI, no end-to-end or load tests |
| AI/ML substance and evaluation rigor | 20% | 7.0 | ~100 models/settings compared on three photo sources, cross-source tests, severity metrics, bootstrap CIs, precision/recall, negative results kept; but no real Bengaluru photos or text, synthetic text, small test sets, and the trained models are not in the app |
| Agentic part | 10% | 6.5 | Bounded tool-using Copilot with scoping, refusals, faithfulness check, human approval, 48-question eval; but rules-first, self-authored questions, LLM mode unevaluated, one tool per question |
| Data engineering and realism | 10% | 6.0 | Real 369-ward map, 4,082 OSM POIs, 766k real BBMP grievances, licences tracked; but real data lacks text/photos/coordinates, only 58% placeable, demo data partly synthetic, "multi-source ingestion" is batch scripts |
| Security and privacy | 10% | 4.5 | Good basics (scrypt, DB-checked roles, scoped visibility, production guard, magic-byte uploads, proxy-aware limits); but no complaint rate limit, open registration, priority gaming, no EXIF stripping/consent/retention, no review |
| Deployment and operations | 10% | 6.0 | Live on three free services with a documented runbook; but live AI is OFF (mock), cold starts, tiny DB, no monitoring or backups |
| Documentation and honesty | 10% | 9.0 | Complete handoff, every metric recorded, mistakes and loopholes disclosed, caveats on every result |
| Originality / fit to the title | 10% | 6.0 | Useful idea with explainable prioritisation and a safety-first copilot; title promises more (multi-source ingestion, agentic LLM) than is delivered; two projects not merged |
Weighted total: 0.20x7.5 + 0.20x7.0 + 0.10x6.5 + 0.10x6.0 + 0.10x4.5 + 0.10x6.0 + 0.10x9.0 + 0.10x6.0 = 1.50 + 1.40 + 0.65 + 0.60 + 0.45 + 0.60 + 0.90 + 0.60 = **6.70**, rounded down to **6.5** because the live deployment currently shows no real AI and the security review is outstanding.

## Split view
- Platform as a product: 6/10 (works and deploys; thin AI in production; not safe for real citizens yet).
- ML evaluation work: 7.5/10 (the strongest part: honest, broad, reproducible; weak on real data).
- Research prototype: 7/10 (rigorous governance and sealed evaluation, honest negative results; document QA weak and EXP02 under-powered).
- Documentation: 9/10.

## What would move it to 8/10
1. Real AI switched on and evaluated on ~500 real local photos and ~300 real complaint texts (the single biggest gain).
2. Security: rate limits, per-user dedupe, EXIF stripping, consent/privacy, an independent review.
3. Integrate the severity model and report urgent recall on local photos.
4. A short pilot or user test with 5–10 real users or an officer.
5. A designed UI (landing page, typography, layout) based on the real Sahaaya screens.
6. Tie the two projects together (policy RAG for the Copilot using the research retrieval stack).

## How to present it
Lead with: a working citizen-to-officer pipeline with explainable priority and a safe Copilot; the evaluation that refuses to cheat (98% pooled vs 38–58% cross-source, 63% exact severity but 100% within one level and 85% urgent recall); and the plan for real data. Own the limitations before the examiner asks.
