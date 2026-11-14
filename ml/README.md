# CivicMind ML experiments

What was trained, what was compared, what the numbers say, and what they do not say. Full tables: [results_gpu/RESULTS.md](results_gpu/RESULTS.md)
(auto-generated from the JSON files next to it). Figures: `results_gpu/fig_*.png`.

## Read this first: what these results are not
- **Text data is synthetic.** No labelled Bengaluru complaint text was obtainable, so an LLM (`openai/gpt-oss-20b`) wrote 766 complaints (after filtering) in six styles.
  Only ~300 examples train each model. Scores show how models compare on this benchmark, not how they would do on real citizens.
- **Image task T1 is almost trivial.** Road photos come from one Hugging Face dataset and garbage photos from another; models partly learn to tell the
  datasets apart. ~100% on T1 is not real-world accuracy. The images are not Bengaluru-specific.
- **The image test set is small** (119 photos, only 5 `none`), so differences under ~5 points are inside the confidence intervals.
- **Resolution time uses NYC 311 (2024), not Bengaluru.** It validates the method; it is not used in the app's priority score.
- **Model selection used validation data only.** Fine-tuned rows are mean ± std over 3 seeds; frozen-feature rows are deterministic (one run).

## The three experiments
| | Task | Data | Models compared |
|---|---|---|---|
| Images | T1 issue type (road damage / garbage / no issue); T2 pothole severity (none / low / medium / severe) | 785 photos, group-aware split 70/15/15 so near-duplicate shots never straddle splits | ResNet18 and MobileNetV3 (frozen and fine-tuned), DINOv2, CLIP (zero-shot and linear probe), ConvNeXt-tiny, ViT-B/16, ViT-B/16 + ordinal (CORAL) head, zero-shot vision LLM, confidence-gated hybrid |
| Text | 7-way category (road, streetlight, water supply, drainage, garbage, other, unclear); unseen code-mixed Hinglish/Kanglish is the out-of-distribution test | synthetic, 296 train / 99 val / 99 IID test / 272 OOD test | TF-IDF word and char + LogReg, zero-shot LLM, hybrid, XLM-R, MuRIL, mDeBERTa-v3, IndicBERT v2, LaBSE and multilingual-e5 embeddings + LogReg |
| Resolution time | days to close; will it exceed 7 days (SLA breach) | NYC 311 2024, time-based split (train Jan-Aug, val Sep-Oct, test Nov-Dec), 39,713 requests | medians, sklearn gradient boosting, LightGBM, CatBoost |

Vision/text LLM: `Qwen/Qwen2.5-VL-7B-Instruct`, 4-bit, run locally on an RTX A4000 (16 GB), same prompt as the app. The Groq free tier's daily token
limit stalled the API runs, so everything reported here is from this local run.

## Headline results (test sets; details and intervals in RESULTS.md)
**Images, T2 severity (the hard task).** Best: ConvNeXt-tiny fine-tuned, 61.0 ± 3.4% (macro-F1 0.70). CLIP linear probe 57.6%, DINOv2 50.8%,
ViT-B/16 50.8 ± 7.4%, MobileNetV3 fine-tuned 47.5%, zero-shot vision LLM 27.1%. Chance is 25%.

**Images, T1.** Frozen DINOv2, CLIP probe and ResNet18 reach 100%; fine-tuned ConvNeXt 99.2%; zero-shot vision LLM 69.8%. See the caveat above.

**Text, unseen code-mixed styles (OOD accuracy).** TF-IDF char 97.4%, IndicBERT v2 95.0 ± 3.2%, XLM-R 94.8 ± 1.5%, multilingual-e5 94.1%,
TF-IDF word 93.0%, MuRIL 88.7 ± 5.4%, zero-shot LLM 86.8%, mDeBERTa 84.7 ± 4.4%, LaBSE 75.4%. In-distribution all trained models are 97-99%.

**Resolution time.** LightGBM: MAE 6.093 days (existing sklearn model 6.121, per-category median 6.287); SLA-breach AUC 0.857 (CatBoost 0.859,
sklearn 0.852, per-category base rate 0.80). Real but small gains.

## What the comparison actually shows
1. **Simple beats deep on this text benchmark.** TF-IDF char n-grams (0.11 ms/text on CPU) match or beat every fine-tuned transformer out of distribution.
   Expected with ~300 synthetic examples. It does not mean transformers would lose on real, messier complaints.
2. **The hybrid does not beat its best local model.** Text: hybrid 98.0% / 96.7% vs TF-IDF char alone 99.0% / 97.4%, with 4-7% of reports sent to the LLM.
   Images: the accuracy curve only falls as more photos go to the vision LLM (`fig_image_hybrid.png`). Its real value is coverage: the LLM handles
   categories the local models were never trained on (streetlight, water, drainage photos) and acts as a fallback when a model is unsure.
3. **Zero-shot vision LLM is weak on severity** (27%), and a 4-bit 7B model at 512 px is not a frontier model; a larger one may do better.
4. **Ordinal head did not help.** CORAL on ViT-B/16: 45.8% vs 50.8% plain (ordinal MAE 0.67 vs 0.50 steps). A first attempt that decoded by argmax
   never predicted low/medium; it is kept in the JSON under `discarded_attempts`. No further tuning was done.
5. **Fine-tuning is unstable at this size.** ViT-B/16 T2 swings ±7 points across seeds. Validation macro-F1 (~0.8) is higher than test (0.5-0.7)
   because validation has only 59 photos.
6. **MuRIL is badly calibrated** (ECE 0.76 IID): do not use its confidence scores to gate a hybrid.

## Bugs found and fixed along the way
- **Image split:** the original grouping rule chained all 335 pothole photos into one group (consecutive photo numbers), so train held every road photo
  and val/test had none. It now groups blocks of 5 photo numbers within a severity folder and splits each class separately (check: 232/51/54 road,
  35/8/5 no-issue, 280/60/60 garbage; no group spans two splits). Results from before the fix were discarded.
- **mDeBERTa NaN loss:** transformers 5 loads the checkpoint's dtype and mDeBERTa ships in fp16; all fine-tuned text models now load as float32.
- **Text label noise:** the first synthetic "other"/"unclear" classes contained pothole text; regenerated with stricter prompts and a keyword leak filter (31 rows removed).

## How to reproduce
CPU parts (TF-IDF, CNN features, resolution) run anywhere: `python image_experiments.py`, `python text_experiments.py`, `python resolution_experiments.py`.
GPU parts: see [gpu/CLAUDE.md](gpu/CLAUDE.md); `bash gpu/run_all.sh Qwen/Qwen2.5-VL-7B-Instruct --load-4bit`, then `python gpu/text_advanced.py`,
`python gpu/resolution_advanced.py`, `python gpu/image_advanced.py`, `python make_report.py`, all with `CIVIC_RESULTS_DIR=results_gpu`.
Seed 42 (and 43, 44 for the fine-tuned runs). Image data: `python fetch_images.py` (Hugging Face; potholes MIT, garbage bins CC-BY-4.0).
Logs from the GPU run are in `gpu_logs/`. `results/` holds earlier laptop-only runs (partial Groq caches, text TF-IDF); `results_gpu/` is the reference set.

## What the deployed app uses
Groq vision LLM (or the mock/Claude classifiers) for photos and text, with an optional local TF-IDF fallback (`LOCAL_TEXT_MODEL`). The CNNs, transformers
and the resolution model are research results only; nothing here is wired into scoring yet.
