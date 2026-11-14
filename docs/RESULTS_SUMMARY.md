# CivicMind AI: results summary (GPU lab run, 14 Nov 2026)

Source: `ml/results_lab/` (RESULTS_LAB.md, *_suite.json). RTX A4000, run time 2 h 30 min, no failed models. Every number below is copied from those files.
Metric guide: accuracy = share correct; precision = when the model says X, how often right; recall = of all real X, how many found; macro-F1 = F1 averaged over classes
(rare classes count equally). Intervals are bootstrap 95%; differences smaller than the interval are not real.

## 1. Photos: issue type (road damage / garbage / no issue)
| Protocol | What it tests | Best model | Accuracy | Macro-F1 |
|---|---|---|---|---|
| Pooled (3 sources mixed) | Training and test photos come from the same sources | ConvNeXt-tiny fine-tuned | 0.981 (0.966-0.994) | 0.981 |
| Train Hugging Face, test Pune | Photos from a source never seen in training | SigLIP zero-shot (no training) | 0.839 | 0.840 |
|  |  | best trained: DINOv2-base frozen | 0.476 | 0.471 |
| Train Pune, test Hugging Face | Same, reversed | CLIP zero-shot | 0.890 | 0.626 |
|  |  | best trained: DINOv2-small frozen | 0.583 | 0.479 |

How to read this
- Pooled ~98% is the figure for an app trained on a mix of sources. It is in-distribution; do not present it as general recognition.
- Every trained model drops to 38-58% on an unseen source. Only zero-shot CLIP/SigLIP stay usable, because they never learned a dataset's style.
- Caveat on the drop: it is not pure "camera style". The two sources define classes differently (Hugging Face "garbage" is overflowing bins, Pune "garbage" is general litter)
  and Hugging Face has very few no-issue photos, so models trained on it never learn that class (DINOv2-base: no_issue recall 0.00). Part of the gap is a label-definition and class-balance gap.
- CLIP's 0.890 on Pune-to-HF is accuracy driven by the big classes; no_issue recall is 0.02 and macro-F1 is 0.626. Quote macro-F1 or recall there.

## 2. Photos: pothole severity (none / low / medium / severe), Hugging Face photos only, test n=59
| Model | Accuracy | Macro-F1 | Within one level | Urgent recall (medium+severe) | Urgent precision |
|---|---|---|---|---|---|
| ConvNeXt-tiny fine-tuned | 0.627 (0.508-0.746) | 0.713 | 1.00 | 0.85 | 0.70 |
| ConvNeXt-tiny ordinal | 0.610 | 0.706 | 1.00 | 0.82 | 0.68 |
| Swin-T fine-tuned | 0.576 | 0.671 | 0.98 | 0.79 | 0.68 |
| Vision LLM few-shot (rubric + 8 example photos) | 0.542 | 0.535 | 0.90 | 0.67 | 0.81 |
| Vision LLM zero-shot | 0.271 | 0.186 | 0.81 | 0.67 | 0.63 |

- Exact grade is hard (about 63%), but the model is never more than one level off on the fine-tuned CNN and catches 85% of urgent potholes. For triage that is the useful number.
- The rubric and example photos double the vision LLM (27% to 54%); it still trails the fine-tuned CNN.
- With 59 test photos the intervals are wide (about +/-12 points) and the 5 "none" photos make macro-F1 noisy. Do not rank models closer than the intervals.
- Three-seed mean for the best model: 0.644 +/- 0.029.

## 3. Complaint text (SYNTHETIC, LLM-written; code-mixed test)
- char TF-IDF ridge 0.989, XLM-R 0.978 (3-seed mean 0.961), char logistic regression 0.974, IndicBERT v2 0.963, MuRIL 0.945, mDeBERTa 0.857, LoRA Qwen-1.5B 0.879, LLM zero-shot 0.868, DistilBERT 0.629.
- A simple character TF-IDF model matches the deep models. On synthetic text this is expected; the deep models' advantage would only show on real, messy complaints, which we do not have.
- The "hybrid / MuRIL" row sends 100% of texts to the LLM (its confidence gate is uninformative), so it equals the LLM row: do not quote it as a hybrid result.

## 4. Real Bengaluru BBMP data (no text, photos, coordinates or closing dates)
- Weekly forecast, 1 week ahead: CatBoost MAE 2.62 vs 4-week-average baseline 2.77 (about 5% better); LightGBM 2.62. Gains are modest; the baseline is strong.
- Rejection prediction: no model beats the sub-category-rate baseline (PR-AUC 0.337 vs CatBoost 0.327). Report as a negative result.

## 5. NYC 311 (New York, not used in app scoring)
- Resolution time: LightGBM MAE 6.08 days vs 6.29 for the category-median baseline. Deadline miss: CatBoost ROC-AUC 0.854.
- Survival uses simulated censoring.

## What this means for the product
- Use a hybrid for photos: zero-shot SigLIP/CLIP or the vision LLM for robustness on unseen photos, plus the fine-tuned CNN for pothole severity.
- Real Bengaluru photos and complaints are the one thing that would change these conclusions; the report should say so plainly.

## Caveats (keep in every write-up)
Text is synthetic. Photos come from Hugging Face and the Pune dataset (Maske, Jakate, Thakare, Lokhande et al., VIIT; CC BY 4.0) and are not verified as Bengaluru. NYC is New York.
The cross-source runs use one seed. Test sets are small (T2 n=59; no-issue photos few).
