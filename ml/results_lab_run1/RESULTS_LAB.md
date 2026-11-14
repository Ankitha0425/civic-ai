# CivicMind AI: model comparison (lab suite)

Every table is produced from the JSON files next to this report. Confidence intervals are bootstrap 95%. 'Baseline' rows are the simple reference each family must beat. Read the caveats: text data is synthetic, the photos are not verified as Bengaluru, and the NYC data is not Bengaluru.

## Text: complaint category (SYNTHETIC data)

Device: NVIDIA RTX A4000. Sizes: {'Xtr': 296, 'Xva': 99, 'Xte': 99, 'Xood': 272}. In-style = writing styles seen in training; code-mixed = Hinglish and Kanglish, never seen in training. All data is LLM-written, so scores are optimistic and say little about real citizens.

| Model | Family | In-style accuracy (95% CI) | Code-mixed accuracy (95% CI) | Code-mixed macro-F1 | ECE | ms/text | Train s | Params (M) |
|---|---|---|---|---|---|---|---|---|
| char / ridge (linear regression on one-hot) | classic | 1.000 (1.000-1.000) | 0.989 (0.974-1.000) | 0.988 | 0.098 | 0.00 | 0.2 |  |
| char / logreg | classic | 0.990 (0.970-1.000) | 0.974 (0.956-0.993) | 0.973 | 0.399 | 0.00 | 0.6 |  |
| char / linear SVM | classic | 1.000 (1.000-1.000) | 0.974 (0.956-0.993) | 0.973 | 0.225 | 0.00 | 0.1 |  |
| char / SGD (log loss) | classic | 0.990 (0.970-1.000) | 0.974 (0.956-0.993) | 0.973 | 0.072 | 0.00 |  |  |
| hybrid / word / complement NB | hybrid | 0.970 (0.929-1.000) | 0.967 (0.945-0.985) | 0.961 |  | 203.54 |  |  |
| word / complement NB | classic | 0.970 (0.929-1.000) | 0.963 (0.941-0.982) | 0.963 | 0.357 | 0.00 |  |  |
| char / complement NB | classic | 0.990 (0.970-1.000) | 0.963 (0.938-0.985) | 0.961 | 0.365 | 0.00 |  |  |
| word / ridge (linear regression on one-hot) | classic | 0.970 (0.929-1.000) | 0.938 (0.908-0.967) | 0.936 | 0.126 | 0.00 |  |  |
| multilingual-E5 embeddings + logreg | embedding | 0.970 (0.929-1.000) | 0.938 (0.908-0.967) | 0.930 | 0.270 | 21.69 | 16.6 |  |
| word / linear SVM | classic | 0.970 (0.929-1.000) | 0.934 (0.904-0.963) | 0.933 | 0.149 | 0.00 |  |  |
| word / SGD (log loss) | classic | 0.970 (0.929-1.000) | 0.934 (0.904-0.963) | 0.932 | 0.244 | 0.00 |  |  |
| hybrid / MiniLM-multilingual embeddings + logreg | hybrid | 0.960 (0.919-0.990) | 0.934 (0.904-0.960) | 0.930 |  | 104.36 |  |  |
| hybrid / multilingual-E5 embeddings + logreg | hybrid | 0.970 (0.929-1.000) | 0.934 (0.904-0.963) | 0.925 |  | 50.22 |  |  |
| word / logreg | classic | 0.970 (0.929-1.000) | 0.930 (0.901-0.960) | 0.928 | 0.299 | 0.00 | 0.3 |  |
| MiniLM-multilingual embeddings + logreg | embedding | 0.960 (0.919-0.990) | 0.919 (0.886-0.949) | 0.915 | 0.256 | 70.12 | 53.7 |  |
| LoRA Qwen2.5-1.5B-Instruct (LoRA) | finetuned | 0.990 (0.970-1.000) | 0.879 (0.838-0.915) (mean 0.853 +- 0.051 over 3 seeds) | 0.874 | 0.032 | 8.11 | 29.7 | 1562.2 |
| LLM zero-shot | llm | 0.869 (0.798-0.929) | 0.868 (0.827-0.908) | 0.798 | 0.132 | 1902.23 |  |  |
| word / random forest | classic | 0.889 (0.818-0.940) | 0.860 (0.816-0.901) | 0.857 | 0.414 | 0.39 | 0.7 |  |
| XLM-R base (fine-tuned) | finetuned | 0.929 (0.879-0.970) | 0.853 (0.809-0.893) (mean 0.849 +- 0.004 over 3 seeds) | 0.838 | 0.234 | 0.57 | 14.7 | 278.0 |
| IndicBERT v2 (fine-tuned) | finetuned | 0.929 (0.869-0.970) | 0.831 (0.783-0.875) (mean 0.757 +- 0.065 over 3 seeds) | 0.811 | 0.380 | 0.55 | 13.5 | 278.0 |
| LaBSE embeddings + logreg | embedding | 0.980 (0.950-1.000) | 0.757 (0.710-0.805) | 0.750 | 0.117 | 23.23 | 17.8 |  |
| MuRIL base (fine-tuned) | finetuned | 0.697 (0.596-0.788) | 0.702 (0.647-0.757) (mean 0.392 +- 0.278 over 3 seeds) | 0.583 | 0.549 | 0.54 | 12.6 | 237.6 |
| hybrid / DistilBERT-multilingual (fine-tuned) | hybrid | 0.960 (0.919-0.990) | 0.665 (0.610-0.721) | 0.650 |  | 188.64 |  |  |
| DistilBERT-multilingual (fine-tuned) | finetuned | 0.960 (0.919-0.990) | 0.614 (0.559-0.676) (mean 0.581 +- 0.057 over 3 seeds) | 0.602 | 0.090 | 0.32 | 7.6 | 135.3 |
| mDeBERTa-v3 base (fine-tuned) | finetuned | 0.535 (0.444-0.636) | 0.279 (0.228-0.331) (mean 0.238 +- 0.092 over 3 seeds) | 0.248 | 0.075 | 1.18 | 21.0 | 278.8 |

![text_accuracy_iid.png](figs/text_accuracy_iid.png)
![text_accuracy_ood.png](figs/text_accuracy_ood.png)
![text_gain_vs_baseline_ood.png](figs/text_gain_vs_baseline_ood.png)
![text_gain_vs_baseline_iid.png](figs/text_gain_vs_baseline_iid.png)
![text_iid_vs_ood.png](figs/text_iid_vs_ood.png)
![text_loss_transformers.png](figs/text_loss_transformers.png)
![text_loss_classic_sgd.png](figs/text_loss_classic_sgd.png)
![text_learning_curve_accuracy.png](figs/text_learning_curve_accuracy.png)
![text_learning_curve_loss.png](figs/text_learning_curve_loss.png)
![text_confusion_best.png](figs/text_confusion_best.png)
![text_calibration.png](figs/text_calibration.png)
![text_cost_vs_accuracy.png](figs/text_cost_vs_accuracy.png)
![text_hybrid_iid.png](figs/text_hybrid_iid.png)
![text_hybrid_ood.png](figs/text_hybrid_ood.png)

## Images: potholes and garbage (Hugging Face datasets, not verified as Bengaluru)

Device: NVIDIA RTX A4000, 3 seed(s), 20 epochs, 785 photos, splits {'train': 547, 'val': 119, 'test': 119}.

### T1_issue_type

| Model | Family | Test accuracy (95% CI) | Macro-F1 | Mean class error | ECE | ms/image | Accuracy over seeds |
|---|---|---|---|---|---|---|---|
| ResNet18 frozen + LR | frozen | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.021 | 2.2 |  |
| EfficientNetV2-S frozen + LR | frozen | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.028 | 3.1 |  |
| ConvNeXt-tiny frozen + LR | frozen | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.016 | 5.9 |  |
| DINOv2-small frozen + LR | frozen | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.004 | 2.6 |  |
| DINOv2-base frozen + LR | frozen | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.006 | 7.1 |  |
| CLIP ViT-B/32 frozen + LR | frozen | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.012 | 2.5 |  |
| SigLIP-base frozen + LR | frozen | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.026 | 6.5 |  |
| ResNet18 fine-tuned | finetuned | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.073 | 2.0 | 1.000 +- 0.000 |
| EfficientNetV2-S fine-tuned | finetuned | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.037 | 2.5 | 1.000 +- 0.000 |
| ConvNeXt-tiny fine-tuned | finetuned | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.026 | 2.3 | 1.000 +- 0.000 |
| ViT-B/16 fine-tuned | finetuned | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.038 | 2.9 | 1.000 +- 0.000 |
| Swin-T fine-tuned | finetuned | 1.000 (1.000-1.000) | 1.000 | 0.00 | 0.028 | 2.6 | 1.000 +- 0.000 |
| hybrid / ResNet18 frozen + LR | hybrid | 1.000 (1.000-1.000) | 1.000 | 0.00 |  | 2.2 |  |
| hybrid / EfficientNetV2-S frozen + LR | hybrid | 1.000 (1.000-1.000) | 1.000 | 0.00 |  | 3.1 |  |
| MobileNetV3-small frozen + LR | frozen | 0.992 (0.975-1.000) | 0.967 | 0.02 | 0.005 | 1.9 |  |
| MobileNetV3-small fine-tuned | finetuned | 0.992 (0.975-1.000) | 0.994 | 0.01 | 0.062 | 1.8 | 0.992 +- 0.008 |
| hybrid / MobileNetV3-small frozen + LR | hybrid | 0.992 (0.975-1.000) | 0.967 | 0.02 |  | 1.9 |  |
| CLIP ViT-B/32 zero-shot | zeroshot | 0.882 (0.823-0.933) | 0.606 | 0.16 | 0.064 | 28.5 |  |
| SigLIP-base zero-shot | zeroshot | 0.798 (0.723-0.866) | 0.578 | 0.24 | 0.158 | 39.0 |  |
| Vision LLM zero-shot | llm | 0.698 (0.613-0.773) | 0.612 | 0.46 | 0.302 | 2201.6 |  |

### T2_pothole_severity

| Model | Family | Test accuracy (95% CI) | Macro-F1 | Mean class error | ECE | ms/image | Accuracy over seeds |
|---|---|---|---|---|---|---|---|
| ConvNeXt-tiny fine-tuned | finetuned | 0.627 (0.508-0.746) | 0.713 | 0.37 | 0.246 | 2.5 | 0.644 +- 0.029 |
| ConvNeXt-tiny ordinal fine-tuned | finetuned | 0.610 (0.475-0.729) | 0.706 | 0.39 | 0.154 | 2.6 | 0.610 +- 0.017 |
| hybrid / ConvNeXt-tiny ordinal fine-tuned | hybrid | 0.610 (0.475-0.729) | 0.706 | 0.39 |  | 2.6 |  |
| EfficientNetV2-S fine-tuned | finetuned | 0.593 (0.458-0.712) | 0.680 | 0.46 | 0.165 | 2.8 | 0.548 +- 0.043 |
| ConvNeXt-tiny frozen + LR | frozen | 0.576 (0.441-0.695) | 0.676 | 0.42 | 0.155 | 6.3 |  |
| ViT-B/16 fine-tuned | finetuned | 0.576 (0.458-0.695) | 0.676 | 0.42 | 0.243 | 3.1 | 0.531 +- 0.039 |
| Swin-T fine-tuned | finetuned | 0.576 (0.441-0.695) | 0.671 | 0.44 | 0.145 | 2.8 | 0.542 +- 0.059 |
| hybrid / Swin-T fine-tuned | hybrid | 0.576 (0.441-0.695) | 0.671 | 0.44 |  | 2.8 |  |
| hybrid / ViT-B/16 fine-tuned | hybrid | 0.576 (0.458-0.695) | 0.657 | 0.44 |  | 115.7 |  |
| EfficientNetV2-S frozen + LR | frozen | 0.559 (0.424-0.678) | 0.642 | 0.46 | 0.139 | 4.0 |  |
| CLIP ViT-B/32 frozen + LR | frozen | 0.559 (0.424-0.695) | 0.658 | 0.46 | 0.158 | 3.1 |  |
| MobileNetV3-small fine-tuned | finetuned | 0.559 (0.441-0.678) | 0.642 | 0.51 | 0.187 | 1.9 | 0.582 +- 0.026 |
| MobileNetV3-small frozen + LR | frozen | 0.542 (0.407-0.661) | 0.590 | 0.49 | 0.080 | 2.2 |  |
| ResNet18 frozen + LR | frozen | 0.508 (0.390-0.627) | 0.624 | 0.53 | 0.151 | 3.0 |  |
| SigLIP-base frozen + LR | frozen | 0.508 (0.390-0.644) | 0.627 | 0.53 | 0.180 | 7.5 |  |
| DINOv2-base frozen + LR | frozen | 0.491 (0.373-0.627) | 0.597 | 0.53 | 0.319 | 8.2 |  |
| ResNet18 fine-tuned | finetuned | 0.491 (0.356-0.610) | 0.596 | 0.58 | 0.247 | 2.2 | 0.531 +- 0.035 |
| DINOv2-small frozen + LR | frozen | 0.458 (0.322-0.576) | 0.572 | 0.58 | 0.346 | 3.0 |  |
| SigLIP-base zero-shot | zeroshot | 0.407 (0.288-0.542) | 0.380 | 0.83 | 0.079 | 39.4 |  |
| CLIP ViT-B/32 zero-shot | zeroshot | 0.390 (0.271-0.525) | 0.264 | 0.86 | 0.163 | 35.9 |  |
| Vision LLM zero-shot | llm | 0.271 (0.152-0.390) | 0.186 | 0.95 | 0.729 | 2208.5 |  |

Ablations on pothole severity (single run):

| Setting | Test accuracy |
|---|---|
| input size 112px (ResNet18 frozen + LR) | 0.5763 |
| input size 168px (ResNet18 frozen + LR) | 0.5254 |
| input size 224px (ResNet18 frozen + LR) | 0.5085 |
| input size 320px (ResNet18 frozen + LR) | 0.6102 |
| ConvNeXt-tiny fine-tuned: loss=ce, augmentation=strong | 0.6271 |
| ConvNeXt-tiny fine-tuned: loss=wce, augmentation=strong | 0.6102 |
| ConvNeXt-tiny fine-tuned: loss=ordinal, augmentation=strong | 0.6102 |
| ConvNeXt-tiny fine-tuned: loss=ce, augmentation=none | 0.6102 |

![img_t1_accuracy.png](figs/img_t1_accuracy.png)
![img_t1_gain.png](figs/img_t1_gain.png)
![img_t1_acc_vs_f1.png](figs/img_t1_acc_vs_f1.png)
![img_t1_loss_curves.png](figs/img_t1_loss_curves.png)
![img_t1_confusion.png](figs/img_t1_confusion.png)
![img_t1_per_class_f1.png](figs/img_t1_per_class_f1.png)
![img_t1_calibration.png](figs/img_t1_calibration.png)
![img_t1_cost_vs_accuracy.png](figs/img_t1_cost_vs_accuracy.png)
![img_t1_hybrid.png](figs/img_t1_hybrid.png)
![img_t2_accuracy.png](figs/img_t2_accuracy.png)
![img_t2_gain.png](figs/img_t2_gain.png)
![img_t2_acc_vs_f1.png](figs/img_t2_acc_vs_f1.png)
![img_t2_loss_curves.png](figs/img_t2_loss_curves.png)
![img_t2_confusion.png](figs/img_t2_confusion.png)
![img_t2_per_class_f1.png](figs/img_t2_per_class_f1.png)
![img_t2_calibration.png](figs/img_t2_calibration.png)
![img_t2_cost_vs_accuracy.png](figs/img_t2_cost_vs_accuracy.png)
![img_t2_hybrid.png](figs/img_t2_hybrid.png)
![img_t2_ablations.png](figs/img_t2_ablations.png)
![img_t2_ordinal_score.png](figs/img_t2_ordinal_score.png)

## NYC 311 resolution time (real data, New York; not used in app scoring)

Split: time: Jan-Aug / Sep-Oct / Nov-Dec 2024; rows [26121, 6782, 6810].

| Model | Family | MAE (days) | Median abs error (days) | R2 (log hours) | Train s |
|---|---|---|---|---|---|
| LightGBM | boosting | 6.083 | 0.717 | 0.4176 | 0.3 |
| linear regression | linear | 6.116 | 0.805 | 0.3858 | 0.1 |
| XGBoost | boosting | 6.127 | 0.712 | 0.4127 | 0.5 |
| ridge regression | linear | 6.133 | 0.805 | 0.3864 |  |
| CatBoost | boosting | 6.142 | 0.731 | 0.4093 | 5.0 |
| sklearn HistGradientBoosting | boosting | 6.161 | 0.702 | 0.3809 | 0.8 |
| random forest | classic | 6.215 | 0.773 | 0.3724 | 1.5 |
| category median | baseline | 6.287 | 0.634 | 0.2482 |  |
| global median | baseline | 6.695 | 0.916 | -0.0056 |  |

Deadline miss (more than 7 days):

| Model | ROC-AUC | PR-AUC | Brier | ECE |
|---|---|---|---|---|
| CatBoost | 0.8536 | 0.5362 | 0.1025 | 0.0354 |
| sklearn HistGradientBoosting | 0.8525 | 0.5198 | 0.1038 | 0.0227 |
| logistic regression | 0.8479 | 0.4483 | 0.1033 | 0.0363 |
| LightGBM | 0.8477 | 0.4837 | 0.106 | 0.0332 |
| XGBoost | 0.8387 | 0.4966 | 0.1085 | 0.0377 |
| category rate (baseline) | 0.8 | 0.3934 | 0.1073 | 0.0282 |

Survival (concordance index; censoring at 30 days is simulated (NYC data only has closed requests)):

| Model | C-index |
|---|---|
| LightGBM regression, censored rows kept as events (naive) | 0.7282 |
| XGBoost AFT | 0.7233 |
| Cox proportional hazards | 0.697 |
| category median (baseline) | 0.6755 |

## Bengaluru weekly complaint forecasting (real BBMP data 2020-2025)

576 ward-category series, 279 weeks. Split: train <= 2024-06-30 < val <= 2024-12-31 < test (to 2025-06-16). water_supply is rare in BBMP data (about 2,700 complaints in 5 years), so its series are sparse.

Caveat: the BBMP records have no complaint text, photos, coordinates or closing dates, so they support only weekly forecasting and rejection prediction (no text/photo classification or resolution-time results from Bengaluru).

### Horizon 1 week(s)

| Model | Family | MAE | RMSE | Poisson deviance | Hotspot hit-rate (top 10) | Train s |
|---|---|---|---|---|---|---|
| CatBoost (Poisson) | boosting | 2.6151 | 4.7954 | 2.3057 | 0.6228 | 16.3 |
| LightGBM (Poisson) | boosting | 2.6188 | 4.8225 | 2.3542 | 0.6185 | 2.7 |
| sklearn HistGradientBoosting (Poisson) | boosting | 2.641 | 4.8617 | 2.3158 | 0.6087 | 1.5 |
| ridge regression | linear | 2.6608 | 4.8359 | 2.3504 | 0.6207 |  |
| linear regression | linear | 2.6609 | 4.8358 | 2.3504 | 0.6207 | 0.1 |
| XGBoost (Poisson) | boosting | 2.6855 | 5.0205 | 2.5143 | 0.6207 | 5.9 |
| 4-week average (naive) | baseline | 2.7699 | 4.9376 | 2.7266 | 0.575 |  |
| last week (naive) | baseline | 3.1761 | 5.6352 | 5.7984 | 0.562 |  |
| same week last year (seasonal naive) | baseline | 3.8624 | 7.3942 | 10.6668 | 0.4402 |  |
| Poisson regression (GLM) | linear | 4.2478 | 15.8153 | 4.6643 | 0.6065 | 0.2 |

### Horizon 4 week(s)

| Model | Family | MAE | RMSE | Poisson deviance | Hotspot hit-rate (top 10) | Train s |
|---|---|---|---|---|---|---|
| CatBoost (Poisson) | boosting | 2.7265 | 5.0634 | 2.6255 | 0.6054 | 12.4 |
| LightGBM (Poisson) | boosting | 2.7643 | 5.1699 | 2.7144 | 0.6152 | 2.2 |
| linear regression | linear | 2.8354 | 5.3397 | 2.7919 | 0.5989 | 0.1 |
| ridge regression | linear | 2.8354 | 5.3398 | 2.792 | 0.5989 |  |
| sklearn HistGradientBoosting (Poisson) | boosting | 2.84 | 5.2622 | 2.6871 | 0.5848 | 1.4 |
| XGBoost (Poisson) | boosting | 2.8641 | 5.4126 | 2.9014 | 0.6033 | 5.8 |
| 4-week average (naive) | baseline | 2.9868 | 5.3491 | 3.2994 | 0.5533 |  |
| last week (naive) | baseline | 3.4312 | 6.0484 | 7.2106 | 0.4978 |  |
| same week last year (seasonal naive) | baseline | 3.8624 | 7.3942 | 10.6668 | 0.4402 |  |
| Poisson regression (GLM) | linear | 4.0855 | 13.5712 | 4.9225 | 0.5913 | 0.2 |

## Bengaluru: which complaints are rejected or marked non-relevant (real BBMP data)

Rows [357419, 65696, 177329]; rejection rate in test 4.1%. Split: train < 2024, val 2024-H1, test from 2024-07.

| Model | PR-AUC | ROC-AUC | Brier | ECE | Train s |
|---|---|---|---|---|---|
| sub-category rate (baseline) | 0.3374 | 0.9158 | 0.0337 | 0.0108 |  |
| CatBoost | 0.3267 | 0.9141 | 0.0338 | 0.0115 | 10.6 |
| logistic regression | 0.3206 | 0.9075 | 0.0341 | 0.012 | 0.5 |
| XGBoost | 0.281 | 0.8938 | 0.0346 | 0.0119 | 2.0 |
| LightGBM | 0.2745 | 0.8906 | 0.0347 | 0.0116 | 1.2 |

![nyc_mae_reduction.png](figs/nyc_mae_reduction.png)
![nyc_r2.png](figs/nyc_r2.png)
![nyc_loss_curves.png](figs/nyc_loss_curves.png)
![nyc_pred_vs_actual.png](figs/nyc_pred_vs_actual.png)
![nyc_feature_importance.png](figs/nyc_feature_importance.png)
![nyc_learning_curve.png](figs/nyc_learning_curve.png)
![nyc_deadline_auc.png](figs/nyc_deadline_auc.png)
![nyc_deadline_pr_calibration.png](figs/nyc_deadline_pr_calibration.png)
![nyc_survival_cindex.png](figs/nyc_survival_cindex.png)
![fc_h1_mae_reduction.png](figs/fc_h1_mae_reduction.png)
![fc_h1_hotspot_hit.png](figs/fc_h1_hotspot_hit.png)
![fc_h1_loss_curves.png](figs/fc_h1_loss_curves.png)
![fc_h1_city_totals.png](figs/fc_h1_city_totals.png)
![fc_h1_feature_importance.png](figs/fc_h1_feature_importance.png)
![fc_h1_learning_curve.png](figs/fc_h1_learning_curve.png)
![fc_h4_mae_reduction.png](figs/fc_h4_mae_reduction.png)
![fc_h4_hotspot_hit.png](figs/fc_h4_hotspot_hit.png)
![fc_h4_loss_curves.png](figs/fc_h4_loss_curves.png)
![fc_h4_city_totals.png](figs/fc_h4_city_totals.png)
![fc_h4_feature_importance.png](figs/fc_h4_feature_importance.png)
![rej_pr_auc.png](figs/rej_pr_auc.png)
![rej_roc_auc.png](figs/rej_roc_auc.png)
![rej_loss_curves.png](figs/rej_loss_curves.png)
![rej_pr_calibration.png](figs/rej_pr_calibration.png)
![rej_feature_importance.png](figs/rej_feature_importance.png)
