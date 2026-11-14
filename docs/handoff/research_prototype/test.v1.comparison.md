# Arm comparison on eval/questions/test.v1.yaml (100 items)

Lenient = value-based (lenient.py), applied identically to every arm. Strict = CivicMind scorer (a cited gold page is required); baselines cannot cite.

| Arm | Answer acc. (lenient) | Precision when answering | Coverage | Abstention | Wrong answers | Strict answer acc. | Strict wrong | Page precision | p50 / p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| LLMl + LLM llama3.2:3b | 0.43 | 0.75 | 0.51 | 0.79 | 11 | 0.42 | 12 | 0.50 | 206 / 34532 |
| LLMq + LLM qwen2.5:3b | 0.43 | 0.80 | 0.51 | 0.92 | 8 | 0.46 | 6 | 0.64 | 217 / 45617 |
| R0 (deterministic) | 0.37 | 0.85 | 0.41 | 0.92 | 5 | 0.37 | 5 | 0.44 | 42 / 299 |
| closed_book (qwen2.5:3b) | 0.00 | - | 0.00 | 1.00 | 0 | - | - | - | 3412 / 3999 |
| plain_rag (qwen2.5:3b) | 0.09 | 0.15 | 0.55 | 0.79 | 40 | - | - | - | 23388 / 32768 |
