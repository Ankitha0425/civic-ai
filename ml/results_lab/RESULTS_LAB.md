# CivicMind AI: model comparison (lab suite)

Every table is produced from the JSON files next to this report. Confidence intervals are bootstrap 95%. 'Baseline' rows are the simple reference each family must beat. Read the caveats: text data is synthetic, the photos are not verified as Bengaluru, and the NYC data is not Bengaluru.

## Text: complaint category (SYNTHETIC data)

Device: NVIDIA RTX A4000. Sizes: {'Xtr': 296, 'Xva': 99, 'Xte': 99, 'Xood': 272}. In-style = writing styles seen in training; code-mixed = Hinglish and Kanglish, never seen in training. All data is LLM-written, so scores are optimistic and say little about real citizens.

| Model | Family | In-style accuracy (95% CI) | Code-mixed accuracy (95% CI) | Macro-precision | Macro-recall | Macro-F1 | ECE | ms/text | Train s | Params (M) |
|---|---|---|---|---|---|---|---|---|---|---|
| char / ridge (linear regression on one-hot) | classic | 1.000 (1.000-1.000) | 0.989 (0.974-1.000) | 0.990 | 0.988 | 0.988 | 0.098 | 0.00 | 0.1 |  |
| XLM-R base (fine-tuned) | finetuned | 0.980 (0.950-1.000) | 0.978 (0.960-0.993) (mean 0.961 +- 0.018 over 3 seeds) | 0.977 | 0.978 | 0.977 | 0.034 | 0.60 | 47.6 | 278.0 |
| char / logreg | classic | 0.990 (0.970-1.000) | 0.974 (0.956-0.993) | 0.977 | 0.971 | 0.973 | 0.399 | 0.00 | 0.6 |  |
| char / linear SVM | classic | 1.000 (1.000-1.000) | 0.974 (0.956-0.993) | 0.977 | 0.971 | 0.973 | 0.225 | 0.00 | 0.1 |  |
| char / SGD (log loss) | classic | 0.990 (0.970-1.000) | 0.974 (0.956-0.993) | 0.977 | 0.972 | 0.973 | 0.072 | 0.00 |  |  |
| hybrid / word / complement NB | hybrid | 0.970 (0.929-1.000) | 0.967 (0.945-0.985) | 0.971 | 0.960 | 0.961 |  | 203.54 |  |  |
| word / complement NB | classic | 0.970 (0.929-1.000) | 0.963 (0.941-0.982) | 0.968 | 0.961 | 0.963 | 0.357 | 0.00 |  |  |
| char / complement NB | classic | 0.990 (0.970-1.000) | 0.963 (0.938-0.985) | 0.967 | 0.959 | 0.961 | 0.365 | 0.00 |  |  |
| IndicBERT v2 (fine-tuned) | finetuned | 0.990 (0.970-1.000) | 0.963 (0.941-0.985) (mean 0.949 +- 0.019 over 3 seeds) | 0.966 | 0.960 | 0.962 | 0.035 | 0.53 | 45.0 | 278.0 |
| MuRIL base (fine-tuned) | finetuned | 1.000 (1.000-1.000) | 0.945 (0.919-0.971) (mean 0.924 +- 0.060 over 3 seeds) | 0.955 | 0.940 | 0.943 | 0.716 | 0.55 | 42.8 | 237.6 |
| word / ridge (linear regression on one-hot) | classic | 0.970 (0.929-1.000) | 0.938 (0.908-0.967) | 0.943 | 0.934 | 0.936 | 0.126 | 0.00 |  |  |
| multilingual-E5 embeddings + logreg | embedding | 0.970 (0.929-1.000) | 0.938 (0.908-0.967) | 0.942 | 0.929 | 0.930 | 0.270 | 21.30 | 16.3 |  |
| word / linear SVM | classic | 0.970 (0.929-1.000) | 0.934 (0.904-0.963) | 0.940 | 0.930 | 0.933 | 0.149 | 0.00 |  |  |
| word / SGD (log loss) | classic | 0.970 (0.929-1.000) | 0.934 (0.904-0.963) | 0.940 | 0.929 | 0.932 | 0.244 | 0.00 |  |  |
| hybrid / MiniLM-multilingual embeddings + logreg | hybrid | 0.960 (0.919-0.990) | 0.934 (0.904-0.960) | 0.931 | 0.929 | 0.930 |  | 46.23 |  |  |
| word / logreg | classic | 0.970 (0.929-1.000) | 0.930 (0.901-0.960) | 0.936 | 0.926 | 0.928 | 0.299 | 0.00 | 0.3 |  |
| MiniLM-multilingual embeddings + logreg | embedding | 0.960 (0.919-0.990) | 0.919 (0.886-0.949) | 0.916 | 0.915 | 0.915 | 0.256 | 11.99 | 9.2 |  |
| LoRA Qwen2.5-1.5B-Instruct (LoRA) | finetuned | 0.990 (0.970-1.000) | 0.879 (0.838-0.915) (mean 0.853 +- 0.051 over 3 seeds) | 0.882 | 0.880 | 0.874 | 0.032 | 8.37 | 30.8 | 1562.2 |
| LLM zero-shot | llm | 0.869 (0.798-0.929) | 0.868 (0.827-0.908) | 0.766 | 0.843 | 0.798 | 0.132 | 1902.23 |  |  |
| hybrid / MuRIL base (fine-tuned) | hybrid | 0.869 (0.798-0.929) | 0.868 (0.827-0.908) | 0.766 | 0.843 | 0.798 |  | 1902.79 |  |  |
| word / random forest | classic | 0.889 (0.818-0.940) | 0.860 (0.816-0.901) | 0.861 | 0.856 | 0.857 | 0.414 | 0.20 | 0.7 |  |
| hybrid / mDeBERTa-v3 base (fine-tuned) | hybrid | 0.980 (0.950-1.000) | 0.860 (0.816-0.901) | 0.873 | 0.856 | 0.858 |  | 8.71 |  |  |
| mDeBERTa-v3 base (fine-tuned) | finetuned | 0.980 (0.950-1.000) | 0.857 (0.809-0.897) (mean 0.795 +- 0.055 over 3 seeds) | 0.869 | 0.853 | 0.854 | 0.071 | 1.10 | 65.3 | 278.8 |
| LaBSE embeddings + logreg | embedding | 0.980 (0.950-1.000) | 0.757 (0.710-0.805) | 0.767 | 0.750 | 0.750 | 0.117 | 24.14 | 18.5 |  |
| DistilBERT-multilingual (fine-tuned) | finetuned | 0.980 (0.950-1.000) | 0.629 (0.574-0.688) (mean 0.660 +- 0.046 over 3 seeds) | 0.741 | 0.621 | 0.634 | 0.059 | 0.31 | 23.0 | 135.3 |

Precision, recall and F1 per class for the 3 best models on the code-mixed test:

| Model | Class | Precision | Recall | F1 |
|---|---|---|---|---|
| char / ridge (linear regression on one-hot) | road | 0.930 | 1.000 | 0.964 |
| char / ridge (linear regression on one-hot) | streetlight | 1.000 | 1.000 | 1.000 |
| char / ridge (linear regression on one-hot) | water_supply | 1.000 | 1.000 | 1.000 |
| char / ridge (linear regression on one-hot) | drainage | 1.000 | 1.000 | 1.000 |
| char / ridge (linear regression on one-hot) | garbage | 1.000 | 1.000 | 1.000 |
| char / ridge (linear regression on one-hot) | other | 1.000 | 0.938 | 0.968 |
| char / ridge (linear regression on one-hot) | unclear | 1.000 | 0.975 | 0.987 |
| XLM-R base (fine-tuned) | road | 0.952 | 1.000 | 0.976 |
| XLM-R base (fine-tuned) | streetlight | 1.000 | 1.000 | 1.000 |
| XLM-R base (fine-tuned) | water_supply | 0.976 | 1.000 | 0.988 |
| XLM-R base (fine-tuned) | drainage | 1.000 | 0.975 | 0.987 |
| XLM-R base (fine-tuned) | garbage | 1.000 | 1.000 | 1.000 |
| XLM-R base (fine-tuned) | other | 0.912 | 0.969 | 0.939 |
| XLM-R base (fine-tuned) | unclear | 1.000 | 0.900 | 0.947 |
| char / SGD (log loss) | road | 0.952 | 1.000 | 0.976 |
| char / SGD (log loss) | streetlight | 0.909 | 1.000 | 0.952 |
| char / SGD (log loss) | water_supply | 0.976 | 1.000 | 0.988 |
| char / SGD (log loss) | drainage | 1.000 | 1.000 | 1.000 |
| char / SGD (log loss) | garbage | 1.000 | 1.000 | 1.000 |
| char / SGD (log loss) | other | 1.000 | 0.906 | 0.951 |
| char / SGD (log loss) | unclear | 1.000 | 0.900 | 0.947 |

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

## Images: potholes and garbage

Device: NVIDIA RTX A4000, 3 seed(s) (cross-source runs: 1), 20 epochs. Data: Hugging Face pothole (MIT) + garbage-bin (CC BY 4.0) photos, plus a sample of the Pune civic-issues dataset (CC BY 4.0, Mendeley Data); none is verified as Bengaluru. Sources: {'pune': 1400, 'hf_garbage': 400, 'hf_pothole': 385}.

T1 is run three ways. **pooled**: all sources mixed (in-distribution). **HF_to_Pune** and **Pune_to_HF**: train on one source, test on the other. The cross-source rows are the honest answer to 'does it recognise a pothole or garbage in photos from somewhere it has never seen'.

**How to read the metrics.** Accuracy is the share of correct answers; it hides failures when classes are uneven. Precision answers: when the model says class X, how often is it right? Recall answers: of all the real X, how many did it catch? F1 combines the two, and macro-F1 averages F1 over classes so a rare class counts as much as a common one (the headline number here). For safety, recall on the urgent classes matters most (a missed dangerous pothole costs more than a false alarm). Ranges in brackets are bootstrap 95% confidence intervals: with small test sets, differences smaller than the interval are not real differences.

### T1_pooled

| Model | Family | Test accuracy (95% CI) | Macro-precision | Macro-recall | Macro-F1 | ECE | ms/image | Accuracy over seeds |
|---|---|---|---|---|---|---|---|---|
| ConvNeXt-tiny fine-tuned | finetuned | 0.981 (0.966-0.994) | 0.981 | 0.982 | 0.981 | 0.034 | 4.1 | 0.978 +- 0.003 |
| CLIP ViT-B/32 frozen + LR | frozen | 0.978 (0.963-0.994) | 0.978 | 0.979 | 0.978 | 0.034 | 2.8 |  |
| hybrid / CLIP ViT-B/32 frozen + LR | hybrid | 0.978 (0.963-0.994) | 0.978 | 0.979 | 0.978 |  | 2.8 |  |
| Swin-T fine-tuned | finetuned | 0.972 (0.950-0.988) | 0.973 | 0.972 | 0.972 | 0.026 | 2.7 | 0.972 +- 0.000 |
| DINOv2-small frozen + LR | frozen | 0.966 (0.947-0.985) | 0.966 | 0.966 | 0.966 | 0.021 | 2.6 |  |
| SigLIP-base frozen + LR | frozen | 0.966 (0.947-0.985) | 0.966 | 0.966 | 0.966 | 0.017 | 7.4 |  |
| EfficientNetV2-S fine-tuned | finetuned | 0.966 (0.944-0.985) | 0.966 | 0.966 | 0.966 | 0.026 | 2.8 | 0.969 +- 0.008 |
| hybrid / EfficientNetV2-S fine-tuned | hybrid | 0.966 (0.944-0.985) | 0.966 | 0.966 | 0.966 |  | 2.8 |  |
| hybrid / ViT-B/16 fine-tuned | hybrid | 0.963 (0.941-0.981) | 0.963 | 0.963 | 0.963 |  | 22.8 |  |
| DINOv2-base frozen + LR | frozen | 0.963 (0.941-0.981) | 0.963 | 0.963 | 0.963 | 0.021 | 8.1 |  |
| ViT-B/16 fine-tuned | finetuned | 0.963 (0.941-0.981) | 0.964 | 0.963 | 0.963 | 0.031 | 3.0 | 0.962 +- 0.002 |
| ResNet18 fine-tuned | finetuned | 0.960 (0.935-0.978) | 0.960 | 0.960 | 0.959 | 0.035 | 2.1 | 0.964 +- 0.005 |
| MobileNetV3-small fine-tuned | finetuned | 0.957 (0.935-0.975) | 0.957 | 0.957 | 0.956 | 0.039 | 2.3 | 0.953 +- 0.005 |
| ConvNeXt-tiny frozen + LR | frozen | 0.950 (0.925-0.972) | 0.950 | 0.951 | 0.950 | 0.028 | 4.2 |  |
| EfficientNetV2-S frozen + LR | frozen | 0.941 (0.916-0.966) | 0.942 | 0.941 | 0.941 | 0.012 | 3.0 |  |
| MobileNetV3-small frozen + LR | frozen | 0.935 (0.907-0.960) | 0.935 | 0.935 | 0.935 | 0.026 | 2.0 |  |
| ResNet18 frozen + LR | frozen | 0.916 (0.885-0.944) | 0.916 | 0.917 | 0.916 | 0.029 | 2.1 |  |
| SigLIP-base zero-shot | zeroshot | 0.845 (0.807-0.885) | 0.850 | 0.847 | 0.844 | 0.101 | 12.9 |  |
| Vision LLM zero-shot | llm | 0.733 (0.683-0.779) | 0.731 | 0.732 | 0.731 | 0.267 | 2203.9 |  |
| CLIP ViT-B/32 zero-shot | zeroshot | 0.748 (0.699-0.795) | 0.792 | 0.749 | 0.713 | 0.165 | 8.4 |  |

Per-class precision, recall and F1 for the 3 best models (by macro-F1):

| Model | Class | Precision | Recall | F1 |
|---|---|---|---|---|
| ConvNeXt-tiny fine-tuned | road_damage | 0.972 | 1.000 | 0.986 |
| ConvNeXt-tiny fine-tuned | garbage | 0.991 | 0.982 | 0.986 |
| ConvNeXt-tiny fine-tuned | no_issue | 0.981 | 0.963 | 0.972 |
| CLIP ViT-B/32 frozen + LR | road_damage | 0.972 | 1.000 | 0.986 |
| CLIP ViT-B/32 frozen + LR | garbage | 0.991 | 0.973 | 0.982 |
| CLIP ViT-B/32 frozen + LR | no_issue | 0.972 | 0.963 | 0.967 |
| hybrid / CLIP ViT-B/32 frozen + LR | road_damage | 0.972 | 1.000 | 0.986 |
| hybrid / CLIP ViT-B/32 frozen + LR | garbage | 0.991 | 0.973 | 0.982 |
| hybrid / CLIP ViT-B/32 frozen + LR | no_issue | 0.972 | 0.963 | 0.967 |

### T1_HF_to_Pune

| Model | Family | Test accuracy (95% CI) | Macro-precision | Macro-recall | Macro-F1 | ECE | ms/image | Accuracy over seeds |
|---|---|---|---|---|---|---|---|---|
| SigLIP-base zero-shot | zeroshot | 0.839 (0.821-0.858) | 0.842 | 0.840 | 0.840 | 0.070 | 9.9 |  |
| CLIP ViT-B/32 zero-shot | zeroshot | 0.640 (0.616-0.665) | 0.704 | 0.750 | 0.640 | 0.225 | 5.3 |  |
| DINOv2-base frozen + LR | frozen | 0.476 (0.451-0.501) | 0.420 | 0.634 | 0.471 | 0.489 | 8.6 |  |
| DINOv2-small frozen + LR | frozen | 0.454 (0.429-0.479) | 0.416 | 0.605 | 0.452 | 0.510 | 2.6 |  |
| SigLIP-base frozen + LR | frozen | 0.448 (0.424-0.473) | 0.545 | 0.596 | 0.449 | 0.455 | 7.4 |  |
| ViT-B/16 fine-tuned | finetuned | 0.430 (0.406-0.455) | 0.401 | 0.573 | 0.426 | 0.450 | 3.0 | 0.430 +- 0.000 |
| CLIP ViT-B/32 frozen + LR | frozen | 0.425 (0.401-0.451) | 0.530 | 0.566 | 0.426 | 0.515 | 2.9 |  |
| EfficientNetV2-S frozen + LR | frozen | 0.431 (0.405-0.456) | 0.365 | 0.574 | 0.415 | 0.438 | 3.0 |  |
| ConvNeXt-tiny fine-tuned | finetuned | 0.413 (0.387-0.436) | 0.396 | 0.550 | 0.410 | 0.487 | 4.0 | 0.413 +- 0.000 |
| Swin-T fine-tuned | finetuned | 0.404 (0.380-0.428) | 0.465 | 0.537 | 0.400 | 0.487 | 2.7 | 0.404 +- 0.000 |
| ConvNeXt-tiny frozen + LR | frozen | 0.408 (0.383-0.433) | 0.383 | 0.544 | 0.399 | 0.511 | 3.2 |  |
| MobileNetV3-small fine-tuned | finetuned | 0.400 (0.375-0.426) | 0.401 | 0.533 | 0.396 | 0.435 | 2.3 | 0.400 +- 0.000 |
| ResNet18 fine-tuned | finetuned | 0.400 (0.376-0.424) | 0.380 | 0.533 | 0.394 | 0.461 | 2.2 | 0.400 +- 0.000 |
| MobileNetV3-small frozen + LR | frozen | 0.393 (0.369-0.419) | 0.426 | 0.523 | 0.386 | 0.543 | 2.1 |  |
| EfficientNetV2-S fine-tuned | finetuned | 0.389 (0.366-0.414) | 0.425 | 0.519 | 0.385 | 0.467 | 2.7 | 0.389 +- 0.000 |
| ResNet18 frozen + LR | frozen | 0.382 (0.358-0.406) | 0.344 | 0.509 | 0.375 | 0.525 | 2.5 |  |

Per-class precision, recall and F1 for the 3 best models (by macro-F1):

| Model | Class | Precision | Recall | F1 |
|---|---|---|---|---|
| SigLIP-base zero-shot | road_damage | 0.943 | 0.894 | 0.918 |
| SigLIP-base zero-shot | garbage | 0.739 | 0.786 | 0.762 |
| SigLIP-base zero-shot | no_issue | 0.843 | 0.839 | 0.841 |
| CLIP ViT-B/32 zero-shot | road_damage | 0.558 | 0.954 | 0.705 |
| CLIP ViT-B/32 zero-shot | garbage | 0.602 | 0.989 | 0.748 |
| CLIP ViT-B/32 zero-shot | no_issue | 0.952 | 0.309 | 0.466 |
| DINOv2-base frozen + LR | road_damage | 0.930 | 0.906 | 0.917 |
| DINOv2-base frozen + LR | garbage | 0.330 | 0.997 | 0.495 |
| DINOv2-base frozen + LR | no_issue | 0.000 | 0.000 | 0.000 |

### T1_Pune_to_HF

| Model | Family | Test accuracy (95% CI) | Macro-precision | Macro-recall | Macro-F1 | ECE | ms/image | Accuracy over seeds |
|---|---|---|---|---|---|---|---|---|
| CLIP ViT-B/32 zero-shot | zeroshot | 0.890 (0.869-0.913) | 0.645 | 0.641 | 0.626 | 0.054 | 6.6 |  |
| SigLIP-base zero-shot | zeroshot | 0.817 (0.791-0.845) | 0.619 | 0.587 | 0.596 | 0.131 | 10.9 |  |
| DINOv2-small frozen + LR | frozen | 0.583 (0.552-0.618) | 0.621 | 0.506 | 0.479 | 0.385 | 2.6 |  |
| EfficientNetV2-S frozen + LR | frozen | 0.563 (0.530-0.598) | 0.635 | 0.499 | 0.468 | 0.302 | 3.1 |  |
| DINOv2-base frozen + LR | frozen | 0.546 (0.515-0.580) | 0.631 | 0.434 | 0.442 | 0.402 | 8.5 |  |
| ConvNeXt-tiny frozen + LR | frozen | 0.532 (0.501-0.568) | 0.618 | 0.413 | 0.422 | 0.373 | 3.2 |  |
| SigLIP-base frozen + LR | frozen | 0.524 (0.492-0.557) | 0.620 | 0.394 | 0.417 | 0.352 | 7.5 |  |
| ViT-B/16 fine-tuned | finetuned | 0.524 (0.492-0.559) | 0.612 | 0.395 | 0.414 | 0.345 | 2.9 | 0.524 +- 0.000 |
| CLIP ViT-B/32 frozen + LR | frozen | 0.508 (0.475-0.543) | 0.627 | 0.401 | 0.413 | 0.327 | 2.8 |  |
| ResNet18 frozen + LR | frozen | 0.516 (0.480-0.549) | 0.555 | 0.387 | 0.410 | 0.424 | 2.5 |  |
| ConvNeXt-tiny fine-tuned | finetuned | 0.506 (0.471-0.541) | 0.615 | 0.383 | 0.396 | 0.370 | 4.8 | 0.506 +- 0.000 |
| MobileNetV3-small frozen + LR | frozen | 0.507 (0.475-0.543) | 0.562 | 0.383 | 0.384 | 0.417 | 2.1 |  |
| Swin-T fine-tuned | finetuned | 0.499 (0.468-0.535) | 0.596 | 0.379 | 0.383 | 0.413 | 2.6 | 0.499 +- 0.000 |
| ResNet18 fine-tuned | finetuned | 0.494 (0.460-0.529) | 0.595 | 0.375 | 0.383 | 0.365 | 1.9 | 0.494 +- 0.000 |
| EfficientNetV2-S fine-tuned | finetuned | 0.487 (0.454-0.521) | 0.571 | 0.375 | 0.383 | 0.389 | 2.5 | 0.487 +- 0.000 |
| MobileNetV3-small fine-tuned | finetuned | 0.483 (0.450-0.517) | 0.600 | 0.368 | 0.368 | 0.367 | 2.2 | 0.483 +- 0.000 |

Per-class precision, recall and F1 for the 3 best models (by macro-F1):

| Model | Class | Precision | Recall | F1 |
|---|---|---|---|---|
| CLIP ViT-B/32 zero-shot | road_damage | 0.812 | 0.997 | 0.895 |
| CLIP ViT-B/32 zero-shot | garbage | 0.997 | 0.905 | 0.949 |
| CLIP ViT-B/32 zero-shot | no_issue | 0.125 | 0.021 | 0.036 |
| SigLIP-base zero-shot | road_damage | 0.858 | 1.000 | 0.923 |
| SigLIP-base zero-shot | garbage | 1.000 | 0.760 | 0.864 |
| SigLIP-base zero-shot | no_issue | 0.000 | 0.000 | 0.000 |
| DINOv2-small frozen + LR | road_damage | 0.853 | 0.967 | 0.907 |
| DINOv2-small frozen + LR | garbage | 0.968 | 0.300 | 0.458 |
| DINOv2-small frozen + LR | no_issue | 0.043 | 0.250 | 0.073 |

### T2_pothole_severity

| Model | Family | Test accuracy (95% CI) | Macro-precision | Macro-recall | Macro-F1 | Within one level | Urgent recall | Urgent precision | ECE | ms/image | Accuracy over seeds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ConvNeXt-tiny fine-tuned | finetuned | 0.627 (0.508-0.746) | 0.778 | 0.699 | 0.713 | 1.0 | 0.8485 | 0.7 | 0.246 | 2.4 | 0.644 +- 0.029 |
| ConvNeXt-tiny ordinal fine-tuned | finetuned | 0.610 (0.475-0.729) | 0.756 | 0.693 | 0.706 | 1.0 | 0.8182 | 0.675 | 0.154 | 2.5 | 0.610 +- 0.017 |
| hybrid / ConvNeXt-tiny ordinal fine-tuned | hybrid | 0.610 (0.475-0.729) | 0.756 | 0.693 | 0.706 |  |  |  |  | 2.5 |  |
| EfficientNetV2-S fine-tuned | finetuned | 0.593 (0.458-0.712) | 0.696 | 0.677 | 0.680 | 0.9492 | 0.5758 | 0.7308 | 0.165 | 2.6 | 0.548 +- 0.043 |
| ConvNeXt-tiny frozen + LR | frozen | 0.576 (0.441-0.695) | 0.681 | 0.673 | 0.676 | 1.0 | 0.6667 | 0.7097 | 0.155 | 6.0 |  |
| Swin-T fine-tuned | finetuned | 0.576 (0.441-0.695) | 0.684 | 0.668 | 0.671 | 0.9831 | 0.7879 | 0.6842 | 0.145 | 2.8 | 0.542 +- 0.059 |
| hybrid / Swin-T fine-tuned | hybrid | 0.576 (0.441-0.695) | 0.684 | 0.668 | 0.671 |  |  |  |  | 2.8 |  |
| CLIP ViT-B/32 frozen + LR | frozen | 0.559 (0.424-0.695) | 0.659 | 0.662 | 0.658 | 0.9831 | 0.7576 | 0.6757 | 0.158 | 2.8 |  |
| EfficientNetV2-S frozen + LR | frozen | 0.559 (0.424-0.678) | 0.628 | 0.662 | 0.642 | 0.9831 | 0.7273 | 0.6857 | 0.139 | 3.9 |  |
| MobileNetV3-small fine-tuned | finetuned | 0.559 (0.441-0.678) | 0.725 | 0.631 | 0.642 | 0.9322 | 0.4545 | 0.75 | 0.187 | 2.3 | 0.582 +- 0.026 |
| SigLIP-base frozen + LR | frozen | 0.508 (0.390-0.644) | 0.622 | 0.632 | 0.627 | 0.9661 | 0.6364 | 0.6 | 0.180 | 7.2 |  |
| ResNet18 frozen + LR | frozen | 0.508 (0.390-0.627) | 0.666 | 0.604 | 0.624 | 0.9661 | 0.6364 | 0.6364 | 0.151 | 2.7 |  |
| ViT-B/16 fine-tuned | finetuned | 0.525 (0.390-0.644) | 0.631 | 0.621 | 0.624 | 1.0 | 0.6364 | 0.7241 | 0.303 | 3.1 | 0.514 +- 0.010 |
| hybrid / ViT-B/16 fine-tuned | hybrid | 0.525 (0.390-0.644) | 0.631 | 0.621 | 0.624 |  |  |  |  | 3.1 |  |
| DINOv2-base frozen + LR | frozen | 0.491 (0.373-0.627) | 0.608 | 0.592 | 0.597 | 0.9831 | 0.7576 | 0.6757 | 0.319 | 8.2 |  |
| ResNet18 fine-tuned | finetuned | 0.491 (0.356-0.610) | 0.588 | 0.613 | 0.596 | 0.9322 | 0.697 | 0.6216 | 0.247 | 1.9 | 0.531 +- 0.035 |
| MobileNetV3-small frozen + LR | frozen | 0.542 (0.407-0.661) | 0.557 | 0.649 | 0.590 | 0.9661 | 0.697 | 0.7419 | 0.080 | 2.1 |  |
| DINOv2-small frozen + LR | frozen | 0.458 (0.322-0.576) | 0.575 | 0.575 | 0.572 | 0.9661 | 0.7273 | 0.6316 | 0.346 | 3.1 |  |
| Vision LLM few-shot | llm | 0.542 (0.407-0.661) | 0.504 | 0.621 | 0.535 | 0.8983 | 0.6667 | 0.8148 | 0.458 | 2422.9 |  |
| SigLIP-base zero-shot | zeroshot | 0.407 (0.288-0.542) | 0.612 | 0.375 | 0.380 | 0.7627 | 0.3333 | 0.5 | 0.079 | 37.4 |  |
| CLIP ViT-B/32 zero-shot | zeroshot | 0.390 (0.271-0.525) | 0.404 | 0.314 | 0.264 | 0.7458 | 0.0909 | 0.6 | 0.163 | 34.8 |  |
| Vision LLM zero-shot | llm | 0.271 (0.152-0.390) | 0.131 | 0.388 | 0.186 | 0.8136 | 0.6667 | 0.6286 | 0.729 | 2208.5 |  |

Per-class precision, recall and F1 for the 3 best models (by macro-F1):

| Model | Class | Precision | Recall | F1 |
|---|---|---|---|---|
| ConvNeXt-tiny fine-tuned | none | 1.000 | 1.000 | 1.000 |
| ConvNeXt-tiny fine-tuned | low | 0.643 | 0.429 | 0.514 |
| ConvNeXt-tiny fine-tuned | medium | 0.469 | 0.750 | 0.577 |
| ConvNeXt-tiny fine-tuned | severe | 1.000 | 0.615 | 0.762 |
| ConvNeXt-tiny ordinal fine-tuned | none | 1.000 | 1.000 | 1.000 |
| ConvNeXt-tiny ordinal fine-tuned | low | 0.571 | 0.381 | 0.457 |
| ConvNeXt-tiny ordinal fine-tuned | medium | 0.452 | 0.700 | 0.549 |
| ConvNeXt-tiny ordinal fine-tuned | severe | 1.000 | 0.692 | 0.818 |
| hybrid / ConvNeXt-tiny ordinal fine-tuned | none | 1.000 | 1.000 | 1.000 |
| hybrid / ConvNeXt-tiny ordinal fine-tuned | low | 0.571 | 0.381 | 0.457 |
| hybrid / ConvNeXt-tiny ordinal fine-tuned | medium | 0.452 | 0.700 | 0.549 |
| hybrid / ConvNeXt-tiny ordinal fine-tuned | severe | 1.000 | 0.692 | 0.818 |

'Urgent' = medium or severe pothole. Recall of urgent potholes is the safety-relevant number; 'within one level' is the triage-friendly accuracy.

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

![img_t1_pooled_accuracy.png](figs/img_t1_pooled_accuracy.png)
![img_t1_pooled_gain.png](figs/img_t1_pooled_gain.png)
![img_t1_pooled_acc_vs_f1.png](figs/img_t1_pooled_acc_vs_f1.png)
![img_t1_pooled_loss_curves.png](figs/img_t1_pooled_loss_curves.png)
![img_t1_pooled_confusion.png](figs/img_t1_pooled_confusion.png)
![img_t1_pooled_per_class_f1.png](figs/img_t1_pooled_per_class_f1.png)
![img_t1_pooled_per_class_recall.png](figs/img_t1_pooled_per_class_recall.png)
![img_t1_pooled_per_class_precision.png](figs/img_t1_pooled_per_class_precision.png)
![img_t1_pooled_calibration.png](figs/img_t1_pooled_calibration.png)
![img_t1_pooled_cost_vs_accuracy.png](figs/img_t1_pooled_cost_vs_accuracy.png)
![img_t1_pooled_hybrid.png](figs/img_t1_pooled_hybrid.png)
![img_t1_hf_to_pune_accuracy.png](figs/img_t1_hf_to_pune_accuracy.png)
![img_t1_hf_to_pune_gain.png](figs/img_t1_hf_to_pune_gain.png)
![img_t1_hf_to_pune_acc_vs_f1.png](figs/img_t1_hf_to_pune_acc_vs_f1.png)
![img_t1_hf_to_pune_loss_curves.png](figs/img_t1_hf_to_pune_loss_curves.png)
![img_t1_hf_to_pune_confusion.png](figs/img_t1_hf_to_pune_confusion.png)
![img_t1_hf_to_pune_per_class_f1.png](figs/img_t1_hf_to_pune_per_class_f1.png)
![img_t1_hf_to_pune_per_class_recall.png](figs/img_t1_hf_to_pune_per_class_recall.png)
![img_t1_hf_to_pune_per_class_precision.png](figs/img_t1_hf_to_pune_per_class_precision.png)
![img_t1_hf_to_pune_calibration.png](figs/img_t1_hf_to_pune_calibration.png)
![img_t1_hf_to_pune_cost_vs_accuracy.png](figs/img_t1_hf_to_pune_cost_vs_accuracy.png)
![img_t1_pune_to_hf_accuracy.png](figs/img_t1_pune_to_hf_accuracy.png)
![img_t1_pune_to_hf_gain.png](figs/img_t1_pune_to_hf_gain.png)
![img_t1_pune_to_hf_acc_vs_f1.png](figs/img_t1_pune_to_hf_acc_vs_f1.png)
![img_t1_pune_to_hf_loss_curves.png](figs/img_t1_pune_to_hf_loss_curves.png)
![img_t1_pune_to_hf_confusion.png](figs/img_t1_pune_to_hf_confusion.png)
![img_t1_pune_to_hf_per_class_f1.png](figs/img_t1_pune_to_hf_per_class_f1.png)
![img_t1_pune_to_hf_per_class_recall.png](figs/img_t1_pune_to_hf_per_class_recall.png)
![img_t1_pune_to_hf_per_class_precision.png](figs/img_t1_pune_to_hf_per_class_precision.png)
![img_t1_pune_to_hf_calibration.png](figs/img_t1_pune_to_hf_calibration.png)
![img_t1_pune_to_hf_cost_vs_accuracy.png](figs/img_t1_pune_to_hf_cost_vs_accuracy.png)
![img_t2_accuracy.png](figs/img_t2_accuracy.png)
![img_t2_gain.png](figs/img_t2_gain.png)
![img_t2_acc_vs_f1.png](figs/img_t2_acc_vs_f1.png)
![img_t2_loss_curves.png](figs/img_t2_loss_curves.png)
![img_t2_confusion.png](figs/img_t2_confusion.png)
![img_t2_per_class_f1.png](figs/img_t2_per_class_f1.png)
![img_t2_per_class_recall.png](figs/img_t2_per_class_recall.png)
![img_t2_per_class_precision.png](figs/img_t2_per_class_precision.png)
![img_t2_calibration.png](figs/img_t2_calibration.png)
![img_t2_cost_vs_accuracy.png](figs/img_t2_cost_vs_accuracy.png)
![img_t2_hybrid.png](figs/img_t2_hybrid.png)
![img_t2_ablations.png](figs/img_t2_ablations.png)
![img_t2_urgent_recall.png](figs/img_t2_urgent_recall.png)
![img_t2_within_one.png](figs/img_t2_within_one.png)
![img_t2_ordinal_score.png](figs/img_t2_ordinal_score.png)

## NYC 311 resolution time (real data, New York; not used in app scoring)

Split: time: Jan-Aug / Sep-Oct / Nov-Dec 2024; rows [26121, 6782, 6810].

| Model | Family | MAE (days) | Median abs error (days) | R2 (log hours) | Train s |
|---|---|---|---|---|---|
| LightGBM | boosting | 6.083 | 0.717 | 0.4176 | 0.3 |
| linear regression | linear | 6.116 | 0.805 | 0.3858 | 0.1 |
| XGBoost | boosting | 6.127 | 0.712 | 0.4127 | 0.5 |
| ridge regression | linear | 6.133 | 0.805 | 0.3864 |  |
| CatBoost | boosting | 6.142 | 0.731 | 0.4093 | 5.5 |
| sklearn HistGradientBoosting | boosting | 6.161 | 0.702 | 0.3809 | 0.8 |
| random forest | classic | 6.215 | 0.773 | 0.3724 | 1.4 |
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
| CatBoost (Poisson) | boosting | 2.6151 | 4.7954 | 2.3057 | 0.6228 | 15.0 |
| LightGBM (Poisson) | boosting | 2.6188 | 4.8225 | 2.3542 | 0.6185 | 2.5 |
| sklearn HistGradientBoosting (Poisson) | boosting | 2.641 | 4.8617 | 2.3158 | 0.6087 | 1.4 |
| ridge regression | linear | 2.6608 | 4.8359 | 2.3504 | 0.6207 |  |
| linear regression | linear | 2.6609 | 4.8358 | 2.3504 | 0.6207 | 0.1 |
| XGBoost (Poisson) | boosting | 2.6855 | 5.0205 | 2.5143 | 0.6207 | 5.2 |
| 4-week average (naive) | baseline | 2.7699 | 4.9376 | 2.7266 | 0.575 |  |
| last week (naive) | baseline | 3.1761 | 5.6352 | 5.7984 | 0.562 |  |
| same week last year (seasonal naive) | baseline | 3.8624 | 7.3942 | 10.6668 | 0.4402 |  |
| Poisson regression (GLM) | linear | 4.2478 | 15.8153 | 4.6643 | 0.6065 | 0.2 |

### Horizon 4 week(s)

| Model | Family | MAE | RMSE | Poisson deviance | Hotspot hit-rate (top 10) | Train s |
|---|---|---|---|---|---|---|
| CatBoost (Poisson) | boosting | 2.7265 | 5.0634 | 2.6255 | 0.6054 | 12.3 |
| LightGBM (Poisson) | boosting | 2.7643 | 5.1699 | 2.7144 | 0.6152 | 2.1 |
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
| CatBoost | 0.3267 | 0.9141 | 0.0338 | 0.0115 | 10.7 |
| logistic regression | 0.3206 | 0.9075 | 0.0341 | 0.012 | 0.5 |
| XGBoost | 0.281 | 0.8938 | 0.0346 | 0.0119 | 2.1 |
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
