# 05 — ML experiments: what was run, where, how, why, and what it means

All code is in `ml/`. All numbers are in the appendices (A–D). This file explains the design and the story. **Nothing below is wired into the deployed app except the Qwen vision LLM through Groq (currently disabled by `CLASSIFIER=mock`) and an optional TF-IDF text fallback.**

## 1. The four runs (never confuse them)
| Run | Where / when | Folder | What it was | Appendix |
|---|---|---|---|---|
| A | Owner's laptop CPU + Groq free API, 13–14 Nov | `ml/results/` | First, partial: TF-IDF text, Groq LLM zero-shot on text (cache partial), CNN image features, NYC resolution model | in this file + raw JSON in Appendix C2 |
| B | College GPU (RTX A4000 16 GB), 14 Nov morning ("GPU run 1") | `ml/results_gpu/` | Local `Qwen2.5-VL-7B-Instruct` 4-bit replaces Groq; CNNs/transformers fine-tuned; advanced text and resolution models | Appendix C |
| C | College GPU, "lab suite v2", 14 Nov | `ml/results_lab_run1/` | The big comparison suite (~80 models/settings) on the original 785 photos | Appendix B |
| D | College GPU, "lab suite v3", GPU clock 13:58–16:28 (2 h 30 min) | `ml/results_lab/` | Same suite + 1,400 Pune photos + cross-source protocols + few-shot severity + 20-epoch transformers + precision/recall everywhere | Appendix A (the reference run) |

Run D is the reference. `docs/RESULTS_SUMMARY.md` summarises it; Appendix A is the full auto-generated report.

## 2. Where it ran (hardware and software)
- Laptop: Windows 11, Ryzen 5 5500U, 7.3 GB RAM, CPU only. Used for run A, all code writing, all data preparation, the web app, tests.
- College GPU machine: NVIDIA RTX A4000, 16 GB, bf16 supported, driver supports CUDA 13.2, 358.8 GB free disk. A second Claude Code installed there ran the bundles. Python 3.12 venv at `ml/.venv`, torch 2.11 (CUDA 12.8 wheels), transformers 5.23, peft 0.21, bitsandbytes 0.50 (needed because 16 GB cannot hold the 7B vision model in bf16: ~16.6 GB; 4-bit ~5.5 GB). Run time 2 h 30 min for run D: vision-LLM caches ~20 min (915 s for 657 new photos + 314 s for 118 few-shot severity gradings), text suite ~15 min, image suite ~1 h 52 min, tabular + report ~2 min.
- Bundles moved by zip (email was not possible): `civicmind-gpu-bundle.zip` (v1, outdated), `-v2.zip`, `-v2-lite.zip`, `-v3.zip` (current; contains ml/, backend/app, data/raw/hf and data/raw/pune, seeded caches, CLAUDE.md). These zips are git-ignored and can be deleted; everything is regenerable from the repo + `fetch_images.py` + `fetch_pune.py`.
- To re-run: from `ml/`: `bash lab/run_all.sh Qwen/Qwen2.5-VL-7B-Instruct Qwen/Qwen2.5-1.5B-Instruct "--load-4bit"` (resumable; caches are reused). `SMOKE=1 bash lab/run_all.sh` = quick plumbing check. Seeds 42 (and 43, 44 for the multi-seed rows). The GPU-side instructions are `ml/lab/CLAUDE.md` and `ml/gpu/CLAUDE.md`.

## 3. Datasets used by the experiments (full table in `04_DATA_SOURCES.md`)
- Photos: Hugging Face `Arpitraj01/Pothole_classification` (385 road photos labelled none/low/medium/severe = 48/143/125/69; MIT), Hugging Face `Akhila-9849/Garbage_Bin_overflow_images` (400 sampled from 1,974; CC BY 4.0), and (run D only) a 1,400-photo stratified sample (350 each: pothole, garbage, plain road, non-garbage) of the Pune "Urban Civic Issues Image Dataset" (Mendeley Data DOI 10.17632/zndzygc3p3.2, CC BY 4.0; authors Maske, Jakate, Thakare, Lokhande et al., Vishwakarma Institute of Information Technology). Folder labels were checked by eye. Photos are NOT verified as Bengaluru.
- Text: 797 synthetic complaints (766 after the leak filter and removal of mislabelled rows) in 7 classes and 6 styles (formal, angry, sms, narrative for training; hinglish and kanglish held out as the "code-mixed / OOD" test), written by `openai/gpt-oss-20b` via Groq (`ml/text_experiments.py`). Splits: train 296 / val 99 / IID test 99 / OOD test 272. **Synthetic: scores are optimistic and say little about real citizens.**
- NYC 311 2024: 42,000-row sample (39,713 usable; time split train Jan–Aug 26,121 / val Sep–Oct 6,782 / test Nov–Dec 6,810) for resolution-time modelling. New York, not Bengaluru; not used in the app.
- BBMP grievances 2020–2025: 766,648 real records (no text, no coordinates, no closing dates); slim table `ml/data/bengaluru_grievances_slim.csv.gz` (610,004 rows, 198 wards, 2020-02-08 to 2025-06-19) for weekly forecasting (576 ward-category series, 279 weeks; train <= 2024-06-30, val to 2024-12-31, test to 2025-06-16) and rejection prediction (rows 357,419 / 65,696 / 177,329; test rejection rate 4.1%).

## 4. The experiment tasks and protocols
- **T1 issue type** (road_damage / garbage / no_issue). Run B/C: one source per class (Hugging Face) => nearly trivial. Run D: three protocols — `T1_pooled` (all sources mixed; train 1,528 / val 335 / test 322; Pune photos grouped in blocks of 3 so near-duplicates do not straddle splits), `T1_HF_to_Pune` (train Hugging Face, test Pune), `T1_Pune_to_HF` (train Pune, test Hugging Face). Cross-source rows are the honest generalisation test.
- **T2 pothole severity** (none/low/medium/severe, ordered), Hugging Face potholes only (val 59, test 59; test none 5 / low 21 / medium 20 / severe 13). Reported with accuracy, macro-P/R/F1, within-one-level accuracy, and recall/precision of "urgent" (medium + severe) potholes.
- **Text**: 7-way category; IID test (seen styles) and OOD test (code-mixed).
- **Tabular**: NYC resolution time (MAE days, deadline-miss > 7 days, survival with simulated 30-day censoring), Bengaluru weekly forecasting (horizons 1 and 4 weeks), Bengaluru rejection prediction.
- Image split fix (important): the original grouping chained all pothole photos into one group, so train held every road photo and val/test none; fixed by grouping blocks of 5 photo numbers within a severity folder and splitting each class separately (232/51/54 road, 35/8/5 no-issue, 280/60/60 garbage, 785 photos in 538 groups, no group spans two splits). Results before the fix were discarded.

## 5. Models, and why each was used
Text (all in `ml/lab/text_suite.py`, IDs from the code):
| Family | Models | Why |
|---|---|---|
| Classic | TF-IDF (word 1–2-grams; char_wb 2–5-grams, sublinear tf) with logistic regression, ridge ("linear regression on one-hot"), linear SVM, complement NB, SGD (log loss), random forest | cheap, strong baselines; the owner asked for linear/logistic regression comparisons; hyperparameters chosen on validation only |
| Embeddings + logistic regression | `sentence-transformers/LaBSE`, `intfloat/multilingual-e5-base`, `paraphrase-multilingual-MiniLM-L12-v2` | multilingual coverage for English/Hindi/Kannada code-mixing without fine-tuning |
| Fine-tuned encoders (3 seeds, 20 epochs, batch 16, AdamW wd 0.01, best-epoch by validation, float32) | DistilBERT-multilingual, XLM-R base, `google/muril-base-cased`, `ai4bharat/IndicBERTv2-MLM-only`, `microsoft/mdeberta-v3-base` | Indian-language-aware models (MuRIL, IndicBERT) vs general multilingual |
| LoRA | `Qwen/Qwen2.5-1.5B-Instruct`, sequence classification, LoRA r=16, alpha 32, dropout 0.05, all-linear, lr 2e-4, 3 epochs, batch 8 | does a small LLM adapt better than encoders on 296 examples |
| Zero-shot LLM | `Qwen/Qwen2.5-VL-7B-Instruct` 4-bit with the same prompt as the app (`classifier.py::_PROMPT`) | what the deployed LLM would do with no training |
| Hybrids | local model confidence-gated to the LLM; threshold tau chosen on validation (best macro-F1, ties -> fewest LLM calls) | cost/latency trade-off |
Images (`ml/lab/image_suite.py`): frozen features + logistic regression (class-balanced) for ResNet18, MobileNetV3-small, EfficientNetV2-S, ConvNeXt-tiny (torchvision, ImageNet weights), DINOv2 small/base, CLIP ViT-B/32, SigLIP-base; CLIP and SigLIP zero-shot (text prompts); fine-tuned ResNet18, MobileNetV3-small, EfficientNetV2-S, ConvNeXt-tiny, ViT-B/16, Swin-T (20 epochs, head lr x5, label smoothing 0.05, strong augmentation = random resized crop 0.6–1.0, flip, colour jitter; 224 px; 3 seeds for pooled T1 and T2, 1 seed for cross-source); ordinal CORAL head (class = number of thresholds with P(y>k) > 0.5); ablations (input size 112/168/224/320 px, loss ce/wce/ordinal, augmentation strong/none); vision LLM zero-shot and few-shot (rubric + 8 shuffled labelled examples, 2 per class from the T2 train split, short side <= 384 px). Why ResNet18/MobileNet: tiny CPU baselines; the owner asked "why ResNet?" — answer: as a cheap reference that shows how much bigger models add.
Tabular: NYC — median baselines, linear, ridge, random forest, sklearn HistGradientBoosting, LightGBM, XGBoost, CatBoost, logistic/CatBoost for deadline miss, Cox PH, XGBoost-AFT, naive LightGBM with censored rows as events. Bengaluru forecasting — last week, 4-week average, same-week-last-year, linear, ridge, Poisson GLM, GBMs (Poisson loss). Rejection — sub-category rate baseline, logistic, GBMs.

## 6. Metrics and how to read them (the owner asked: accuracy or precision/recall/F1?)
Accuracy = share correct (hides failures when classes are uneven). Precision = when the model says X, how often right. Recall = of all real X, how many found. F1 = harmonic mean; **macro-F1** averages over classes so rare classes count equally: the headline for uneven classes. For safety, **recall of urgent potholes** is the number that matters (a missed dangerous pothole costs more than a false alarm). **Within-one-level** = prediction off by at most one severity grade (triage-friendly). Bootstrap 95% confidence intervals (1000 resamples, seed 42): with ~60–330 test items, differences smaller than the interval are not real. ECE = expected calibration error (10 bins). MAE and Poisson deviance for count/time regression; ROC-AUC/PR-AUC/Brier for rejection and deadline-miss; ms per item and training seconds for cost. The owner said ~99–100% looks like overfitting and wanted results "in the 90s"; the correct response was NOT to tune for a target but to remove the dataset artefact (hence cross-source tests).

## 7. Results in one table (run D; test sets; full tables in Appendix A)
| Task | Best | Number | Note |
|---|---|---|---|
| Image issue type, pooled | ConvNeXt-tiny fine-tuned | acc 0.981 (0.966–0.994), macro-F1 0.981 | in-distribution; CLIP linear probe 0.978; zero-shot SigLIP 0.845; zero-shot vision LLM 0.733 |
| Image issue type, train HF -> test Pune | SigLIP zero-shot | acc 0.839, macro-F1 0.840 | best trained: DINOv2-base frozen 0.476 / 0.471; all trained 0.38–0.48 |
| Image issue type, train Pune -> test HF | CLIP zero-shot | acc 0.890, macro-F1 0.626 | no_issue recall 0.02; best trained DINOv2-small 0.583 / 0.479; all trained 0.48–0.58 |
| Pothole severity | ConvNeXt-tiny fine-tuned | acc 0.627 (0.508–0.746), macro-F1 0.713, within-one 1.00, urgent recall 0.85, urgent precision 0.70 | 3-seed mean 0.644 +- 0.029; vision LLM few-shot 0.542 (macro-F1 0.535, urgent recall 0.667); zero-shot 0.271 |
| Text (synthetic), code-mixed test | char TF-IDF ridge | acc 0.989 | XLM-R 0.978 (3-seed mean 0.961), char logreg 0.974, IndicBERT v2 0.963, MuRIL 0.945, E5 + LR 0.938, MiniLM + LR 0.919, LoRA Qwen-1.5B 0.879, LLM zero-shot 0.868, mDeBERTa 0.857, LaBSE 0.757, DistilBERT 0.629 |
| NYC resolution time | LightGBM | MAE 6.083 days | category-median baseline 6.287; deadline-miss CatBoost ROC-AUC 0.854 |
| Bengaluru forecast, 1 week | CatBoost (Poisson) | MAE 2.6151 | 4-week-average baseline 2.7699 (about 5.6% better); LightGBM 2.6188 |
| Bengaluru forecast, 4 weeks | CatBoost (Poisson) | MAE 2.7265 | baseline 2.9868 |
| Bengaluru rejection | sub-category rate baseline | PR-AUC 0.3374 | CatBoost 0.3267: nothing beat the baseline |

## 8. What each run taught us (the learning path, including wrong turns)
- Run A: TF-IDF text 97–99% IID; Groq LLM zero-shot text 0.9697 IID (a different, larger model than the local 7B: do not compare the two LLM rows); hybrid IID 1.000 with CI [1,1] (suspicious sign of a small, easy synthetic set — never quote). NYC: GBM MAE 6.121 days, SLA-breach AUC 0.8524 vs 0.80 baseline. Groq's free tier (8,000 tokens/min for the vision model) throttled the vision run to ~5 images/min, and four copies of the job had been started by mistake.
- Run B (first GPU run): images T1 ~100% (dataset artefact), T2 best 61.0 +- 3.4% (ConvNeXt-tiny), vision LLM zero-shot 27.1% on T2 and 69.8% on T1; text TF-IDF char 97.4% OOD beat every fine-tuned transformer (IndicBERT 95.0, XLM-R 94.8, MuRIL 88.7, mDeBERTa 84.7, LaBSE 75.4); hybrid did not beat its best local model; CORAL ordinal head failed twice (argmax decoding collapsed to none/severe; the threshold-rule version gave 45.8% vs 50.8% plain); mDeBERTa produced NaN loss until models were loaded in float32; MuRIL ECE 0.76 (badly calibrated). A ViT-B/16 ordinal run collapsed to 30.5% with zero spread.
- Run C (lab v2): 8 epochs under-trained the encoders (XLM-R 85% vs 95% at 20 epochs); the MuRIL-gated hybrid sent 100% of texts to the LLM; the pooled image task was an artefact; zero-shot vision LLM severity prompt never defined none/low/medium/severe (27%). Led to run D.
- Run D: see 7. Pooled T1 98% but cross-source collapse for every trained model; only zero-shot CLIP/SigLIP transfer. Severity is workable for triage (within-one 100%, urgent recall 85%) but not for exact grading. The few-shot rubric doubled the vision LLM (27% -> 54%) but it still trails the fine-tuned CNN. Simple TF-IDF matches deep text models on synthetic text. 20 epochs fixed transformer under-training (XLM-R 97.8%). Hybrid "MuRIL else LLM" is degenerate again (do not quote).
- Part of the cross-source drop is a label-definition and class-balance gap, not only "camera style": Hugging Face "garbage" = overflowing bins, Pune "garbage" = general litter; Hugging Face has very few no-issue photos so models never learn that class (DINOv2-base no_issue recall 0.00).
- Few-shot leakage check: all 8 example photos are in the suite's train split, none in val/test; all three LLM caches complete with 0 errors (827 images, 118 severity items, 470 texts).

## 9. What to do with these results (recommended product design)
Hybrid for photos: zero-shot SigLIP/CLIP or the vision LLM for robustness on unseen photos, plus the fine-tuned ConvNeXt-tiny for pothole severity (urgent recall 0.85). Keep the LLM as fallback. Retrain on real Bengaluru photos when they exist. The fine-tuned models are NOT exported or integrated; model weights are not in git.
A suggested v4 run (not done): fine-tune CLIP/SigLIP with a small learning rate; combine zero-shot issue type with fine-tuned severity; add more sources. Do not select settings on cross-source test scores.

## 10. Reproducibility notes and gotchas
- LLM caches (`ml/results_lab/vlm_image_cache.json` keyed by image SHA-256; `llm_text_cache.json` keyed by text; `vlm_severity_fewshot_cache.json`) make the suites deterministic and fast; deleting them forces the vision model to re-run (~20 min on the A4000).
- `run_all.sh` once wiped caches and could not resume (found by the GPU-side Claude; fixed). `local_llm.py` loads the model lazily (not at all if the cache is complete).
- transformers 5 loads checkpoint dtype: fine-tuning loads float32 on purpose.
- On Windows print of Kannada text caused a cp1252 error in `import_wards.py` (fixed with UTF-8).
- The old laptop-only partial results (`ml/results/`) are kept for the record; `results_gpu/` was the reference before the lab suite superseded it.
