# Appendix A2 — Run D: complete per-class precision/recall/F1 and confusion matrices for EVERY model

Auto-extracted from `ml/results_lab/image_suite.json` and `text_suite.json`. Rows: class order as listed. Confusion matrix rows = true class, columns = predicted class.


## Images — T1_pooled  (classes: ['road_damage', 'garbage', 'no_issue'])

#### ResNet18 frozen + LR  (n=322, acc=0.9161, CI95=[0.8851, 0.9441], macro-P=0.9158, macro-R=0.9167, macro-F1=0.916, mean|class error|=0.1087) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9444 | 0.9808 | 0.9623 |
| garbage | 0.9107 | 0.9189 | 0.9148 |
| no_issue | 0.8922 | 0.8505 | 0.8708 |
confusion: [[102, 0, 2], [0, 102, 9], [6, 10, 91]]

#### MobileNetV3-small frozen + LR  (n=322, acc=0.9348, CI95=[0.9068, 0.9597], macro-P=0.9351, macro-R=0.9351, macro-F1=0.9351, mean|class error|=0.0839) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9615 | 0.9615 | 0.9615 |
| garbage | 0.9364 | 0.9279 | 0.9321 |
| no_issue | 0.9074 | 0.9159 | 0.9116 |
confusion: [[100, 0, 4], [2, 103, 6], [2, 7, 98]]

#### EfficientNetV2-S frozen + LR  (n=322, acc=0.941, CI95=[0.9161, 0.9658], macro-P=0.9418, macro-R=0.9409, macro-F1=0.9411, mean|class error|=0.087) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9604 | 0.9327 | 0.9463 |
| garbage | 0.9633 | 0.9459 | 0.9545 |
| no_issue | 0.9018 | 0.9439 | 0.9224 |
confusion: [[97, 1, 6], [1, 105, 5], [3, 3, 101]]

#### ConvNeXt-tiny frozen + LR  (n=322, acc=0.9503, CI95=[0.9255, 0.972], macro-P=0.9503, macro-R=0.9506, macro-F1=0.9504, mean|class error|=0.0683) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9623 | 0.9808 | 0.9714 |
| garbage | 0.9633 | 0.9459 | 0.9545 |
| no_issue | 0.9252 | 0.9252 | 0.9252 |
confusion: [[102, 0, 2], [0, 105, 6], [4, 4, 99]]

#### DINOv2-small frozen + LR  (n=322, acc=0.9658, CI95=[0.9471, 0.9845], macro-P=0.966, macro-R=0.9662, macro-F1=0.9658, mean|class error|=0.0466) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9533 | 0.9808 | 0.9668 |
| garbage | 0.9906 | 0.9459 | 0.9677 |
| no_issue | 0.9541 | 0.972 | 0.963 |
confusion: [[102, 0, 2], [3, 105, 3], [2, 1, 104]]

#### DINOv2-base frozen + LR  (n=322, acc=0.9627, CI95=[0.9409, 0.9814], macro-P=0.9625, macro-R=0.9627, macro-F1=0.9625, mean|class error|=0.0621) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9439 | 0.9712 | 0.9573 |
| garbage | 0.9908 | 0.973 | 0.9818 |
| no_issue | 0.9528 | 0.9439 | 0.9484 |
confusion: [[101, 0, 3], [1, 108, 2], [5, 1, 101]]

#### CLIP ViT-B/32 frozen + LR  (n=322, acc=0.9783, CI95=[0.9627, 0.9938], macro-P=0.9782, macro-R=0.9785, macro-F1=0.9782, mean|class error|=0.0311) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.972 | 1.0 | 0.9858 |
| garbage | 0.9908 | 0.973 | 0.9818 |
| no_issue | 0.9717 | 0.9626 | 0.9671 |
confusion: [[104, 0, 0], [0, 108, 3], [3, 1, 103]]

#### SigLIP-base frozen + LR  (n=322, acc=0.9658, CI95=[0.9472, 0.9845], macro-P=0.9658, macro-R=0.9663, macro-F1=0.9658, mean|class error|=0.0466) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.963 | 1.0 | 0.9811 |
| garbage | 0.9815 | 0.955 | 0.968 |
| no_issue | 0.9528 | 0.9439 | 0.9484 |
confusion: [[104, 0, 0], [0, 106, 5], [4, 2, 101]]

#### CLIP ViT-B/32 zero-shot  (n=322, acc=0.7484, CI95=[0.6988, 0.795], macro-P=0.7922, macro-R=0.7486, macro-F1=0.7134, mean|class error|=0.3789) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.6867 | 0.9904 | 0.811 |
| garbage | 0.7669 | 0.9189 | 0.8361 |
| no_issue | 0.9231 | 0.3364 | 0.4932 |
confusion: [[103, 0, 1], [7, 102, 2], [40, 31, 36]]

#### SigLIP-base zero-shot  (n=322, acc=0.8447, CI95=[0.8075, 0.8851], macro-P=0.8496, macro-R=0.8473, macro-F1=0.8442, mean|class error|=0.1894) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.886 | 0.9712 | 0.9266 |
| garbage | 0.9 | 0.7297 | 0.806 |
| no_issue | 0.7627 | 0.8411 | 0.8 |
confusion: [[101, 0, 3], [5, 81, 25], [8, 9, 90]]

#### MobileNetV3-small fine-tuned  (n=322, acc=0.9565, CI95=[0.9348, 0.9752], macro-P=0.9566, macro-R=0.9565, macro-F1=0.9563, mean|class error|=0.0621)  seeds: {"test_acc": {"mean": 0.9534, "std": 0.0054, "n": 3}, "test_macro_f1": {"mean": 0.9531, "std": 0.0053, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9528 | 0.9712 | 0.9619 |
| garbage | 0.9558 | 0.973 | 0.9643 |
| no_issue | 0.9612 | 0.9252 | 0.9429 |
confusion: [[101, 1, 2], [1, 108, 2], [4, 4, 99]]

#### ResNet18 fine-tuned  (n=322, acc=0.9596, CI95=[0.9348, 0.9783], macro-P=0.9601, macro-R=0.9596, macro-F1=0.9594, mean|class error|=0.0559)  seeds: {"test_acc": {"mean": 0.9638, "std": 0.0047, "n": 3}, "test_macro_f1": {"mean": 0.9637, "std": 0.0049, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9626 | 0.9904 | 0.9763 |
| garbage | 0.9478 | 0.982 | 0.9646 |
| no_issue | 0.97 | 0.9065 | 0.9372 |
confusion: [[103, 0, 1], [0, 109, 2], [4, 6, 97]]

#### EfficientNetV2-S fine-tuned  (n=322, acc=0.9658, CI95=[0.9441, 0.9845], macro-P=0.9657, macro-R=0.9662, macro-F1=0.9658, mean|class error|=0.0466)  seeds: {"test_acc": {"mean": 0.9689, "std": 0.0082, "n": 3}, "test_macro_f1": {"mean": 0.9689, "std": 0.0081, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.963 | 1.0 | 0.9811 |
| garbage | 0.9727 | 0.964 | 0.9683 |
| no_issue | 0.9615 | 0.9346 | 0.9479 |
confusion: [[104, 0, 0], [0, 107, 4], [4, 3, 100]]

#### ConvNeXt-tiny fine-tuned  (n=322, acc=0.9814, CI95=[0.9658, 0.9938], macro-P=0.9813, macro-R=0.9815, macro-F1=0.9813, mean|class error|=0.028)  seeds: {"test_acc": {"mean": 0.9783, "std": 0.0031, "n": 3}, "test_macro_f1": {"mean": 0.9782, "std": 0.0031, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.972 | 1.0 | 0.9858 |
| garbage | 0.9909 | 0.982 | 0.9864 |
| no_issue | 0.981 | 0.9626 | 0.9717 |
confusion: [[104, 0, 0], [0, 109, 2], [3, 1, 103]]

#### ViT-B/16 fine-tuned  (n=322, acc=0.9627, CI95=[0.941, 0.9814], macro-P=0.9635, macro-R=0.9628, macro-F1=0.9625, mean|class error|=0.0497)  seeds: {"test_acc": {"mean": 0.9617, "std": 0.0018, "n": 3}, "test_macro_f1": {"mean": 0.9614, "std": 0.0017, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.963 | 1.0 | 0.9811 |
| garbage | 0.9478 | 0.982 | 0.9646 |
| no_issue | 0.9798 | 0.9065 | 0.9417 |
confusion: [[104, 0, 0], [0, 109, 2], [4, 6, 97]]

#### Swin-T fine-tuned  (n=322, acc=0.972, CI95=[0.9503, 0.9876], macro-P=0.9726, macro-R=0.9721, macro-F1=0.9718, mean|class error|=0.0404)  seeds: {"test_acc": {"mean": 0.972, "std": 0.0, "n": 3}, "test_macro_f1": {"mean": 0.9718, "std": 0.0001, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.963 | 1.0 | 0.9811 |
| garbage | 0.9649 | 0.991 | 0.9778 |
| no_issue | 0.99 | 0.9252 | 0.9565 |
confusion: [[104, 0, 0], [0, 110, 1], [4, 4, 99]]

#### Vision LLM zero-shot  (n=322, acc=0.7329, CI95=[0.6832, 0.7795], macro-P=0.7307, macro-R=0.732, macro-F1=0.7309, mean|class error|=0.4317) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.7232 | 0.7788 | 0.75 |
| garbage | 0.8611 | 0.8378 | 0.8493 |
| no_issue | 0.6078 | 0.5794 | 0.5933 |
confusion: [[81, 0, 23], [1, 93, 17], [30, 15, 62]]

#### hybrid | EfficientNetV2-S fine-tuned  (n=322, acc=0.9658, CI95=[0.9441, 0.9845], macro-P=0.9657, macro-R=0.9662, macro-F1=0.9658, mean|class error|=0.0466) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.963 | 1.0 | 0.9811 |
| garbage | 0.9727 | 0.964 | 0.9683 |
| no_issue | 0.9615 | 0.9346 | 0.9479 |
confusion: [[104, 0, 0], [0, 107, 4], [4, 3, 100]]

#### hybrid | CLIP ViT-B/32 frozen + LR  (n=322, acc=0.9783, CI95=[0.9627, 0.9938], macro-P=0.9782, macro-R=0.9785, macro-F1=0.9782, mean|class error|=0.0311) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.972 | 1.0 | 0.9858 |
| garbage | 0.9908 | 0.973 | 0.9818 |
| no_issue | 0.9717 | 0.9626 | 0.9671 |
confusion: [[104, 0, 0], [0, 108, 3], [3, 1, 103]]

#### hybrid | ViT-B/16 fine-tuned  (n=322, acc=0.9627, CI95=[0.941, 0.9814], macro-P=0.963, macro-R=0.963, macro-F1=0.9626, mean|class error|=0.0497) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.963 | 1.0 | 0.9811 |
| garbage | 0.9558 | 0.973 | 0.9643 |
| no_issue | 0.9703 | 0.9159 | 0.9423 |
confusion: [[104, 0, 0], [0, 108, 3], [4, 5, 98]]


## Images — T1_HF_to_Pune  (classes: ['road_damage', 'garbage', 'no_issue'])

#### ResNet18 frozen + LR  (n=1400, acc=0.3821, CI95=[0.3579, 0.4064], macro-P=0.3437, macro-R=0.5095, macro-F1=0.3753, mean|class error|=0.64) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.7532 | 0.6629 | 0.7052 |
| garbage | 0.278 | 0.8657 | 0.4208 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[232, 116, 2], [47, 303, 0], [29, 671, 0]]

#### MobileNetV3-small frozen + LR  (n=1400, acc=0.3929, CI95=[0.3693, 0.4193], macro-P=0.4264, macro-R=0.5233, macro-F1=0.3858, mean|class error|=0.6329) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.7889 | 0.6514 | 0.7136 |
| garbage | 0.2902 | 0.9171 | 0.4409 |
| no_issue | 0.2 | 0.0014 | 0.0028 |
confusion: [[228, 119, 3], [28, 321, 1], [33, 666, 1]]

#### EfficientNetV2-S frozen + LR  (n=1400, acc=0.4307, CI95=[0.405, 0.4564], macro-P=0.3654, macro-R=0.5743, macro-F1=0.4151, mean|class error|=0.6164) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.7758 | 0.7514 | 0.7634 |
| garbage | 0.3205 | 0.9714 | 0.4819 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[263, 87, 0], [10, 340, 0], [66, 634, 0]]

#### ConvNeXt-tiny frozen + LR  (n=1400, acc=0.4079, CI95=[0.3829, 0.4329], macro-P=0.3829, macro-R=0.5438, macro-F1=0.3992, mean|class error|=0.62) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8433 | 0.6457 | 0.7314 |
| garbage | 0.3053 | 0.9857 | 0.4662 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[226, 122, 2], [5, 345, 0], [37, 663, 0]]

#### DINOv2-small frozen + LR  (n=1400, acc=0.4536, CI95=[0.4293, 0.4786], macro-P=0.416, macro-R=0.6048, macro-F1=0.4518, mean|class error|=0.5614) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.929 | 0.8229 | 0.8727 |
| garbage | 0.3189 | 0.9914 | 0.4826 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[288, 60, 2], [3, 347, 0], [19, 681, 0]]

#### DINOv2-base frozen + LR  (n=1400, acc=0.4757, CI95=[0.4507, 0.5014], macro-P=0.4197, macro-R=0.6343, macro-F1=0.471, mean|class error|=0.5407) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9296 | 0.9057 | 0.9175 |
| garbage | 0.3296 | 0.9971 | 0.4954 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[317, 33, 0], [1, 349, 0], [23, 677, 0]]

#### CLIP ViT-B/32 frozen + LR  (n=1400, acc=0.425, CI95=[0.4007, 0.4507], macro-P=0.5298, macro-R=0.5662, macro-F1=0.4258, mean|class error|=0.585) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9496 | 0.7 | 0.8059 |
| garbage | 0.3064 | 0.9971 | 0.4688 |
| no_issue | 0.3333 | 0.0014 | 0.0028 |
confusion: [[245, 104, 1], [0, 349, 1], [13, 686, 1]]

#### SigLIP-base frozen + LR  (n=1400, acc=0.4479, CI95=[0.4243, 0.4729], macro-P=0.5455, macro-R=0.5957, macro-F1=0.4494, mean|class error|=0.5657) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9452 | 0.7886 | 0.8598 |
| garbage | 0.3164 | 0.9943 | 0.48 |
| no_issue | 0.375 | 0.0043 | 0.0085 |
confusion: [[276, 70, 4], [1, 348, 1], [15, 682, 3]]

#### CLIP ViT-B/32 zero-shot  (n=1400, acc=0.64, CI95=[0.6164, 0.665], macro-P=0.7039, macro-R=0.7505, macro-F1=0.6396, mean|class error|=0.5536) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.5585 | 0.9543 | 0.7046 |
| garbage | 0.6017 | 0.9886 | 0.7481 |
| no_issue | 0.9515 | 0.3086 | 0.466 |
confusion: [[334, 7, 9], [2, 346, 2], [262, 222, 216]]

#### SigLIP-base zero-shot  (n=1400, acc=0.8393, CI95=[0.8214, 0.8579], macro-P=0.8418, macro-R=0.8395, macro-F1=0.8402, mean|class error|=0.1986) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.9428 | 0.8943 | 0.9179 |
| garbage | 0.7392 | 0.7857 | 0.7618 |
| no_issue | 0.8434 | 0.8386 | 0.841 |
confusion: [[313, 0, 37], [3, 275, 72], [16, 97, 587]]

#### MobileNetV3-small fine-tuned  (n=1400, acc=0.4, CI95=[0.375, 0.4257], macro-P=0.4014, macro-R=0.5329, macro-F1=0.396, mean|class error|=0.6257)  seeds: {"test_acc": {"mean": 0.4, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.396, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8262 | 0.6657 | 0.7373 |
| garbage | 0.2948 | 0.9314 | 0.4478 |
| no_issue | 0.0833 | 0.0014 | 0.0028 |
confusion: [[233, 107, 10], [23, 326, 1], [26, 673, 1]]

#### ResNet18 fine-tuned  (n=1400, acc=0.4, CI95=[0.3757, 0.4236], macro-P=0.3804, macro-R=0.5333, macro-F1=0.3941, mean|class error|=0.6279)  seeds: {"test_acc": {"mean": 0.4, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.3941, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8415 | 0.6371 | 0.7252 |
| garbage | 0.2996 | 0.9629 | 0.4569 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[223, 117, 10], [13, 337, 0], [29, 671, 0]]

#### EfficientNetV2-S fine-tuned  (n=1400, acc=0.3893, CI95=[0.3664, 0.4136], macro-P=0.4255, macro-R=0.5186, macro-F1=0.3849, mean|class error|=0.6293)  seeds: {"test_acc": {"mean": 0.3893, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.3849, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8601 | 0.5971 | 0.7049 |
| garbage | 0.2916 | 0.9571 | 0.447 |
| no_issue | 0.125 | 0.0014 | 0.0028 |
confusion: [[209, 134, 7], [15, 335, 0], [19, 680, 1]]

#### ConvNeXt-tiny fine-tuned  (n=1400, acc=0.4129, CI95=[0.3871, 0.4357], macro-P=0.396, macro-R=0.5505, macro-F1=0.4103, mean|class error|=0.6)  seeds: {"test_acc": {"mean": 0.4129, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.4103, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8889 | 0.6857 | 0.7742 |
| garbage | 0.2991 | 0.9657 | 0.4568 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[240, 110, 0], [12, 338, 0], [18, 682, 0]]

#### ViT-B/16 fine-tuned  (n=1400, acc=0.43, CI95=[0.4057, 0.455], macro-P=0.4007, macro-R=0.5733, macro-F1=0.4264, mean|class error|=0.5871)  seeds: {"test_acc": {"mean": 0.43, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.4264, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8931 | 0.74 | 0.8094 |
| garbage | 0.309 | 0.98 | 0.4699 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[259, 91, 0], [7, 343, 0], [24, 676, 0]]

#### Swin-T fine-tuned  (n=1400, acc=0.4036, CI95=[0.38, 0.4279], macro-P=0.4653, macro-R=0.5371, macro-F1=0.4001, mean|class error|=0.6171)  seeds: {"test_acc": {"mean": 0.4036, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.4001, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8745 | 0.6371 | 0.7372 |
| garbage | 0.2993 | 0.9714 | 0.4576 |
| no_issue | 0.2222 | 0.0029 | 0.0056 |
confusion: [[223, 120, 7], [10, 340, 0], [22, 676, 2]]


## Images — T1_Pune_to_HF  (classes: ['road_damage', 'garbage', 'no_issue'])

#### ResNet18 frozen + LR  (n=785, acc=0.5159, CI95=[0.4803, 0.5491], macro-P=0.5549, macro-R=0.3867, macro-F1=0.4099, mean|class error|=0.5503) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8251 | 0.9377 | 0.8778 |
| garbage | 0.8396 | 0.2225 | 0.3518 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[316, 17, 4], [19, 89, 292], [48, 0, 0]]

#### MobileNetV3-small frozen + LR  (n=785, acc=0.507, CI95=[0.4752, 0.5427], macro-P=0.5619, macro-R=0.3828, macro-F1=0.3835, mean|class error|=0.558) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.7646 | 0.9733 | 0.8564 |
| garbage | 0.9211 | 0.175 | 0.2941 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[328, 6, 3], [53, 70, 277], [48, 0, 0]]

#### EfficientNetV2-S frozen + LR  (n=785, acc=0.5631, CI95=[0.5299, 0.5975], macro-P=0.6354, macro-R=0.4986, macro-F1=0.468, mean|class error|=0.493) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8835 | 0.9674 | 0.9235 |
| garbage | 0.981 | 0.2575 | 0.4079 |
| no_issue | 0.0418 | 0.2708 | 0.0724 |
confusion: [[326, 2, 9], [8, 103, 289], [35, 0, 13]]

#### ConvNeXt-tiny frozen + LR  (n=785, acc=0.5325, CI95=[0.5006, 0.5682], macro-P=0.6181, macro-R=0.4126, macro-F1=0.4218, mean|class error|=0.5299) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8477 | 0.9911 | 0.9138 |
| garbage | 1.0 | 0.205 | 0.3402 |
| no_issue | 0.0065 | 0.0417 | 0.0112 |
confusion: [[334, 0, 3], [14, 82, 304], [46, 0, 2]]

#### DINOv2-small frozen + LR  (n=785, acc=0.5834, CI95=[0.5516, 0.6178], macro-P=0.6214, macro-R=0.5058, macro-F1=0.4794, mean|class error|=0.4713) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8534 | 0.9674 | 0.9068 |
| garbage | 0.9677 | 0.3 | 0.458 |
| no_issue | 0.043 | 0.25 | 0.0734 |
confusion: [[326, 4, 7], [20, 120, 260], [36, 0, 12]]

#### DINOv2-base frozen + LR  (n=785, acc=0.5465, CI95=[0.5146, 0.5796], macro-P=0.6313, macro-R=0.434, macro-F1=0.4419, mean|class error|=0.5134) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8813 | 0.9911 | 0.933 |
| garbage | 1.0 | 0.2275 | 0.3707 |
| no_issue | 0.0127 | 0.0833 | 0.022 |
confusion: [[334, 0, 3], [1, 91, 308], [44, 0, 4]]

#### CLIP ViT-B/32 frozen + LR  (n=785, acc=0.5083, CI95=[0.4751, 0.5427], macro-P=0.6272, macro-R=0.4012, macro-F1=0.4126, mean|class error|=0.5669) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.873 | 0.9585 | 0.9137 |
| garbage | 1.0 | 0.1825 | 0.3087 |
| no_issue | 0.0088 | 0.0625 | 0.0154 |
confusion: [[323, 0, 14], [2, 73, 325], [45, 0, 3]]

#### SigLIP-base frozen + LR  (n=785, acc=0.5236, CI95=[0.4917, 0.5567], macro-P=0.6198, macro-R=0.3939, macro-F1=0.4174, mean|class error|=0.5465) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8594 | 0.9792 | 0.9154 |
| garbage | 1.0 | 0.2025 | 0.3368 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[330, 0, 7], [6, 81, 313], [48, 0, 0]]

#### CLIP ViT-B/32 zero-shot  (n=785, acc=0.8904, CI95=[0.8688, 0.9134], macro-P=0.6446, macro-R=0.641, macro-F1=0.6265, mean|class error|=0.1694) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8116 | 0.997 | 0.8948 |
| garbage | 0.9972 | 0.905 | 0.9489 |
| no_issue | 0.125 | 0.0208 | 0.0357 |
confusion: [[336, 1, 0], [31, 362, 7], [47, 0, 1]]

#### SigLIP-base zero-shot  (n=785, acc=0.8166, CI95=[0.7911, 0.8446], macro-P=0.6192, macro-R=0.5867, macro-F1=0.5956, mean|class error|=0.2446) 
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8575 | 1.0 | 0.9233 |
| garbage | 1.0 | 0.76 | 0.8636 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[337, 0, 0], [8, 304, 88], [48, 0, 0]]

#### MobileNetV3-small fine-tuned  (n=785, acc=0.4828, CI95=[0.4497, 0.5172], macro-P=0.5996, macro-R=0.3676, macro-F1=0.3682, mean|class error|=0.5834)  seeds: {"test_acc": {"mean": 0.4828, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.3682, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8198 | 0.9852 | 0.8949 |
| garbage | 0.9792 | 0.1175 | 0.2098 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[332, 1, 4], [25, 47, 328], [48, 0, 0]]

#### ResNet18 fine-tuned  (n=785, acc=0.4943, CI95=[0.4599, 0.5287], macro-P=0.5951, macro-R=0.3751, macro-F1=0.3829, mean|class error|=0.5694)  seeds: {"test_acc": {"mean": 0.4943, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.3829, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8363 | 0.9852 | 0.9046 |
| garbage | 0.9492 | 0.14 | 0.244 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[332, 3, 2], [17, 56, 327], [48, 0, 0]]

#### EfficientNetV2-S fine-tuned  (n=785, acc=0.4866, CI95=[0.4535, 0.521], macro-P=0.5712, macro-R=0.3752, macro-F1=0.3826, mean|class error|=0.5758)  seeds: {"test_acc": {"mean": 0.4866, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.3826, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8512 | 0.9674 | 0.9056 |
| garbage | 0.8594 | 0.1375 | 0.2371 |
| no_issue | 0.003 | 0.0208 | 0.0052 |
confusion: [[326, 9, 2], [10, 55, 335], [47, 0, 1]]

#### ConvNeXt-tiny fine-tuned  (n=785, acc=0.5057, CI95=[0.4713, 0.5414], macro-P=0.6151, macro-R=0.3832, macro-F1=0.3961, mean|class error|=0.5554)  seeds: {"test_acc": {"mean": 0.5057, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.3961, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8615 | 0.997 | 0.9243 |
| garbage | 0.9839 | 0.1525 | 0.2641 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[336, 1, 0], [6, 61, 333], [48, 0, 0]]

#### ViT-B/16 fine-tuned  (n=785, acc=0.5236, CI95=[0.4917, 0.5592], macro-P=0.6118, macro-R=0.3947, macro-F1=0.4136, mean|class error|=0.5376)  seeds: {"test_acc": {"mean": 0.5236, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.4136, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8612 | 0.9941 | 0.9229 |
| garbage | 0.9744 | 0.19 | 0.318 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[335, 2, 0], [6, 76, 318], [48, 0, 0]]

#### Swin-T fine-tuned  (n=785, acc=0.4994, CI95=[0.4675, 0.535], macro-P=0.5964, macro-R=0.3789, macro-F1=0.383, mean|class error|=0.5618)  seeds: {"test_acc": {"mean": 0.4994, "std": 0.0, "n": 1}, "test_macro_f1": {"mean": 0.383, "std": 0.0, "n": 1}}
| class | precision | recall | F1 |
|---|---|---|---|
| road_damage | 0.8231 | 0.9941 | 0.9005 |
| garbage | 0.9661 | 0.1425 | 0.2484 |
| no_issue | 0.0 | 0.0 | 0.0 |
confusion: [[335, 2, 0], [24, 57, 319], [48, 0, 0]]


## Images — T2_pothole_severity  (classes: ['none', 'low', 'medium', 'severe'])

#### ResNet18 frozen + LR  (n=59, acc=0.5085, CI95=[0.3898, 0.6271], macro-P=0.6659, macro-R=0.6043, macro-F1=0.6238, mean|class error|=0.5254) ordinal extras: {"within_one_accuracy": 0.9661, "urgent_precision": 0.6364, "urgent_recall": 0.6364, "urgent_f1": 0.6364, "top_class_recall": 0.5385}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.4286 | 0.4286 | 0.4286 |
| medium | 0.36 | 0.45 | 0.4 |
| severe | 0.875 | 0.5385 | 0.6667 |
confusion: [[5, 0, 0, 0], [0, 9, 11, 1], [0, 11, 9, 0], [0, 1, 5, 7]]

#### MobileNetV3-small frozen + LR  (n=59, acc=0.5424, CI95=[0.4068, 0.661], macro-P=0.5573, macro-R=0.6489, macro-F1=0.5901, mean|class error|=0.4915) ordinal extras: {"within_one_accuracy": 0.9661, "urgent_precision": 0.7419, "urgent_recall": 0.697, "urgent_f1": 0.7188, "top_class_recall": 0.7692}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 0.625 | 1.0 | 0.7692 |
| low | 0.5 | 0.4762 | 0.4878 |
| medium | 0.4375 | 0.35 | 0.3889 |
| severe | 0.6667 | 0.7692 | 0.7143 |
confusion: [[5, 0, 0, 0], [3, 10, 6, 2], [0, 10, 7, 3], [0, 0, 3, 10]]

#### EfficientNetV2-S frozen + LR  (n=59, acc=0.5593, CI95=[0.4237, 0.678], macro-P=0.6279, macro-R=0.662, macro-F1=0.6421, mean|class error|=0.4576) ordinal extras: {"within_one_accuracy": 0.9831, "urgent_precision": 0.6857, "urgent_recall": 0.7273, "urgent_f1": 0.7059, "top_class_recall": 0.7692}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 0.8333 | 1.0 | 0.9091 |
| low | 0.5 | 0.4286 | 0.4615 |
| medium | 0.4091 | 0.45 | 0.4286 |
| severe | 0.7692 | 0.7692 | 0.7692 |
confusion: [[5, 0, 0, 0], [1, 9, 10, 1], [0, 9, 9, 2], [0, 0, 3, 10]]

#### ConvNeXt-tiny frozen + LR  (n=59, acc=0.5763, CI95=[0.4407, 0.6949], macro-P=0.6809, macro-R=0.6727, macro-F1=0.6761, mean|class error|=0.4237) ordinal extras: {"within_one_accuracy": 1.0, "urgent_precision": 0.7097, "urgent_recall": 0.6667, "urgent_f1": 0.6875, "top_class_recall": 0.7692}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.5217 | 0.5714 | 0.5455 |
| medium | 0.3684 | 0.35 | 0.359 |
| severe | 0.8333 | 0.7692 | 0.8 |
confusion: [[5, 0, 0, 0], [0, 12, 9, 0], [0, 11, 7, 2], [0, 0, 3, 10]]

#### DINOv2-small frozen + LR  (n=59, acc=0.4576, CI95=[0.322, 0.5763], macro-P=0.5751, macro-R=0.5747, macro-F1=0.5723, mean|class error|=0.5763) ordinal extras: {"within_one_accuracy": 0.9661, "urgent_precision": 0.6316, "urgent_recall": 0.7273, "urgent_f1": 0.6761, "top_class_recall": 0.6154}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.4375 | 0.3333 | 0.3784 |
| medium | 0.2917 | 0.35 | 0.3182 |
| severe | 0.5714 | 0.6154 | 0.5926 |
confusion: [[5, 0, 0, 0], [0, 7, 12, 2], [0, 9, 7, 4], [0, 0, 5, 8]]

#### DINOv2-base frozen + LR  (n=59, acc=0.4915, CI95=[0.3729, 0.6271], macro-P=0.6082, macro-R=0.5918, macro-F1=0.5973, mean|class error|=0.5254) ordinal extras: {"within_one_accuracy": 0.9831, "urgent_precision": 0.6757, "urgent_recall": 0.7576, "urgent_f1": 0.7143, "top_class_recall": 0.5385}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.5294 | 0.4286 | 0.4737 |
| medium | 0.32 | 0.4 | 0.3556 |
| severe | 0.5833 | 0.5385 | 0.56 |
confusion: [[5, 0, 0, 0], [0, 9, 11, 1], [0, 8, 8, 4], [0, 0, 6, 7]]

#### CLIP ViT-B/32 frozen + LR  (n=59, acc=0.5593, CI95=[0.4237, 0.6949], macro-P=0.6588, macro-R=0.662, macro-F1=0.6583, mean|class error|=0.4576) ordinal extras: {"within_one_accuracy": 0.9831, "urgent_precision": 0.6757, "urgent_recall": 0.7576, "urgent_f1": 0.7143, "top_class_recall": 0.7692}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.5294 | 0.4286 | 0.4737 |
| medium | 0.3913 | 0.45 | 0.4186 |
| severe | 0.7143 | 0.7692 | 0.7407 |
confusion: [[5, 0, 0, 0], [0, 9, 11, 1], [0, 8, 9, 3], [0, 0, 3, 10]]

#### SigLIP-base frozen + LR  (n=59, acc=0.5085, CI95=[0.3898, 0.6441], macro-P=0.6219, macro-R=0.6324, macro-F1=0.6266, mean|class error|=0.5254) ordinal extras: {"within_one_accuracy": 0.9661, "urgent_precision": 0.6, "urgent_recall": 0.6364, "urgent_f1": 0.6176, "top_class_recall": 0.8462}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.3684 | 0.3333 | 0.35 |
| medium | 0.3333 | 0.35 | 0.3415 |
| severe | 0.7857 | 0.8462 | 0.8148 |
confusion: [[5, 0, 0, 0], [0, 7, 13, 1], [0, 11, 7, 2], [0, 1, 1, 11]]

#### CLIP ViT-B/32 zero-shot  (n=59, acc=0.3898, CI95=[0.2712, 0.5254], macro-P=0.4038, macro-R=0.3137, macro-F1=0.2641, mean|class error|=0.8644) ordinal extras: {"within_one_accuracy": 0.7458, "urgent_precision": 0.6, "urgent_recall": 0.0909, "urgent_f1": 0.1579, "top_class_recall": 0.0}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 0.5 | 0.2 | 0.2857 |
| low | 0.3654 | 0.9048 | 0.5205 |
| medium | 0.75 | 0.15 | 0.25 |
| severe | 0.0 | 0.0 | 0.0 |
confusion: [[1, 4, 0, 0], [0, 19, 1, 1], [1, 16, 3, 0], [0, 13, 0, 0]]

#### SigLIP-base zero-shot  (n=59, acc=0.4068, CI95=[0.2881, 0.5424], macro-P=0.612, macro-R=0.3746, macro-F1=0.3796, mean|class error|=0.8305) ordinal extras: {"within_one_accuracy": 0.7627, "urgent_precision": 0.5, "urgent_recall": 0.3333, "urgent_f1": 0.4, "top_class_recall": 0.0769}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 0.6667 | 0.4 | 0.5 |
| low | 0.3529 | 0.5714 | 0.4364 |
| medium | 0.4286 | 0.45 | 0.439 |
| severe | 1.0 | 0.0769 | 0.1429 |
confusion: [[2, 0, 3, 0], [1, 12, 8, 0], [0, 11, 9, 0], [0, 11, 1, 1]]

#### MobileNetV3-small fine-tuned  (n=59, acc=0.5593, CI95=[0.4407, 0.678], macro-P=0.7248, macro-R=0.6309, macro-F1=0.6416, mean|class error|=0.5085) ordinal extras: {"within_one_accuracy": 0.9322, "urgent_precision": 0.75, "urgent_recall": 0.4545, "urgent_f1": 0.566, "top_class_recall": 0.4615} seeds: {"test_acc": {"mean": 0.5819, "std": 0.0259, "n": 3}, "test_macro_f1": {"mean": 0.6672, "std": 0.0287, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.4706 | 0.7619 | 0.5818 |
| medium | 0.4286 | 0.3 | 0.3529 |
| severe | 1.0 | 0.4615 | 0.6316 |
confusion: [[5, 0, 0, 0], [0, 16, 5, 0], [0, 14, 6, 0], [0, 4, 3, 6]]

#### ResNet18 fine-tuned  (n=59, acc=0.4915, CI95=[0.3559, 0.6102], macro-P=0.5875, macro-R=0.6131, macro-F1=0.5963, mean|class error|=0.5763) ordinal extras: {"within_one_accuracy": 0.9322, "urgent_precision": 0.6216, "urgent_recall": 0.697, "urgent_f1": 0.6571, "top_class_recall": 0.7692} seeds: {"test_acc": {"mean": 0.5311, "std": 0.0353, "n": 3}, "test_macro_f1": {"mean": 0.6331, "std": 0.0337, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.4118 | 0.3333 | 0.3684 |
| medium | 0.35 | 0.35 | 0.35 |
| severe | 0.5882 | 0.7692 | 0.6667 |
confusion: [[5, 0, 0, 0], [0, 7, 12, 2], [0, 8, 7, 5], [0, 2, 1, 10]]

#### EfficientNetV2-S fine-tuned  (n=59, acc=0.5932, CI95=[0.4576, 0.7119], macro-P=0.6962, macro-R=0.6772, macro-F1=0.6804, mean|class error|=0.4576) ordinal extras: {"within_one_accuracy": 0.9492, "urgent_precision": 0.7308, "urgent_recall": 0.5758, "urgent_f1": 0.6441, "top_class_recall": 0.6923} seeds: {"test_acc": {"mean": 0.548, "std": 0.0427, "n": 3}, "test_macro_f1": {"mean": 0.6458, "std": 0.0355, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.5 | 0.6667 | 0.5714 |
| medium | 0.4667 | 0.35 | 0.4 |
| severe | 0.8182 | 0.6923 | 0.75 |
confusion: [[5, 0, 0, 0], [0, 14, 7, 0], [0, 11, 7, 2], [0, 3, 1, 9]]

#### ConvNeXt-tiny fine-tuned  (n=59, acc=0.6271, CI95=[0.5081, 0.7458], macro-P=0.7779, macro-R=0.6985, macro-F1=0.7133, mean|class error|=0.3729) ordinal extras: {"within_one_accuracy": 1.0, "urgent_precision": 0.7, "urgent_recall": 0.8485, "urgent_f1": 0.7671, "top_class_recall": 0.6154} seeds: {"test_acc": {"mean": 0.6441, "std": 0.0294, "n": 3}, "test_macro_f1": {"mean": 0.7293, "std": 0.0292, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.6429 | 0.4286 | 0.5143 |
| medium | 0.4688 | 0.75 | 0.5769 |
| severe | 1.0 | 0.6154 | 0.7619 |
confusion: [[5, 0, 0, 0], [0, 9, 12, 0], [0, 5, 15, 0], [0, 0, 5, 8]]

#### ViT-B/16 fine-tuned  (n=59, acc=0.5254, CI95=[0.3898, 0.6441], macro-P=0.6313, macro-R=0.6211, macro-F1=0.6238, mean|class error|=0.4746) ordinal extras: {"within_one_accuracy": 1.0, "urgent_precision": 0.7241, "urgent_recall": 0.6364, "urgent_f1": 0.6774, "top_class_recall": 0.6154} seeds: {"test_acc": {"mean": 0.5141, "std": 0.0098, "n": 3}, "test_macro_f1": {"mean": 0.6213, "std": 0.0057, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.52 | 0.619 | 0.5652 |
| medium | 0.2778 | 0.25 | 0.2632 |
| severe | 0.7273 | 0.6154 | 0.6667 |
confusion: [[5, 0, 0, 0], [0, 13, 8, 0], [0, 12, 5, 3], [0, 0, 5, 8]]

#### Swin-T fine-tuned  (n=59, acc=0.5763, CI95=[0.4407, 0.6949], macro-P=0.6839, macro-R=0.6677, macro-F1=0.6712, mean|class error|=0.4407) ordinal extras: {"within_one_accuracy": 0.9831, "urgent_precision": 0.6842, "urgent_recall": 0.7879, "urgent_f1": 0.7324, "top_class_recall": 0.6923} seeds: {"test_acc": {"mean": 0.5424, "std": 0.0587, "n": 3}, "test_macro_f1": {"mean": 0.6371, "std": 0.0494, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.5625 | 0.4286 | 0.4865 |
| medium | 0.4231 | 0.55 | 0.4783 |
| severe | 0.75 | 0.6923 | 0.72 |
confusion: [[5, 0, 0, 0], [0, 9, 11, 1], [0, 7, 11, 2], [0, 0, 4, 9]]

#### ConvNeXt-tiny ordinal fine-tuned  (n=59, acc=0.6102, CI95=[0.4746, 0.7288], macro-P=0.7558, macro-R=0.6933, macro-F1=0.7061, mean|class error|=0.3898) ordinal extras: {"within_one_accuracy": 1.0, "urgent_precision": 0.675, "urgent_recall": 0.8182, "urgent_f1": 0.7397, "top_class_recall": 0.6923} seeds: {"test_acc": {"mean": 0.6102, "std": 0.0169, "n": 3}, "test_macro_f1": {"mean": 0.7026, "std": 0.0071, "n": 3}}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.5714 | 0.381 | 0.4571 |
| medium | 0.4516 | 0.7 | 0.549 |
| severe | 1.0 | 0.6923 | 0.8182 |
confusion: [[5, 0, 0, 0], [0, 8, 13, 0], [0, 6, 14, 0], [0, 0, 4, 9]]

#### Vision LLM zero-shot  (n=59, acc=0.2712, CI95=[0.1525, 0.3898], macro-P=0.1307, macro-R=0.3875, macro-F1=0.1862, mean|class error|=0.9492) ordinal extras: {"within_one_accuracy": 0.8136, "urgent_precision": 0.6286, "urgent_recall": 0.6667, "urgent_f1": 0.6471, "top_class_recall": 0.0}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 0.2083 | 1.0 | 0.3448 |
| low | 0.0 | 0.0 | 0.0 |
| medium | 0.3143 | 0.55 | 0.4 |
| severe | 0.0 | 0.0 | 0.0 |
confusion: [[5, 0, 0, 0], [8, 0, 13, 0], [9, 0, 11, 0], [2, 0, 11, 0]]

#### hybrid | Swin-T fine-tuned  (n=59, acc=0.5763, CI95=[0.4407, 0.6949], macro-P=0.6839, macro-R=0.6677, macro-F1=0.6712, mean|class error|=0.4407) 
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.5625 | 0.4286 | 0.4865 |
| medium | 0.4231 | 0.55 | 0.4783 |
| severe | 0.75 | 0.6923 | 0.72 |
confusion: [[5, 0, 0, 0], [0, 9, 11, 1], [0, 7, 11, 2], [0, 0, 4, 9]]

#### hybrid | ViT-B/16 fine-tuned  (n=59, acc=0.5254, CI95=[0.3898, 0.6441], macro-P=0.6313, macro-R=0.6211, macro-F1=0.6238, mean|class error|=0.4746) 
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.52 | 0.619 | 0.5652 |
| medium | 0.2778 | 0.25 | 0.2632 |
| severe | 0.7273 | 0.6154 | 0.6667 |
confusion: [[5, 0, 0, 0], [0, 13, 8, 0], [0, 12, 5, 3], [0, 0, 5, 8]]

#### hybrid | ConvNeXt-tiny ordinal fine-tuned  (n=59, acc=0.6102, CI95=[0.4746, 0.7288], macro-P=0.7558, macro-R=0.6933, macro-F1=0.7061, mean|class error|=0.3898) 
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 1.0 | 1.0 |
| low | 0.5714 | 0.381 | 0.4571 |
| medium | 0.4516 | 0.7 | 0.549 |
| severe | 1.0 | 0.6923 | 0.8182 |
confusion: [[5, 0, 0, 0], [0, 8, 13, 0], [0, 6, 14, 0], [0, 0, 4, 9]]

#### Vision LLM few-shot  (n=59, acc=0.5424, CI95=[0.4068, 0.661], macro-P=0.504, macro-R=0.6212, macro-F1=0.5355, mean|class error|=0.5593) ordinal extras: {"within_one_accuracy": 0.8983, "urgent_precision": 0.8148, "urgent_recall": 0.6667, "urgent_f1": 0.7333, "top_class_recall": 0.9231}
| class | precision | recall | F1 |
|---|---|---|---|
| none | 1.0 | 0.8 | 0.8889 |
| low | 0.5714 | 0.7619 | 0.6531 |
| medium | 0.0 | 0.0 | 0.0 |
| severe | 0.4444 | 0.9231 | 0.6 |
confusion: [[4, 1, 0, 0], [0, 16, 0, 5], [0, 10, 0, 10], [0, 1, 0, 12]]

Ablations: {"input size 112px (ResNet18 frozen + LR)": 0.5763, "input size 168px (ResNet18 frozen + LR)": 0.5254, "input size 224px (ResNet18 frozen + LR)": 0.5085, "input size 320px (ResNet18 frozen + LR)": 0.6102, "ConvNeXt-tiny fine-tuned: loss=ce, augmentation=strong": 0.6271, "ConvNeXt-tiny fine-tuned: loss=wce, augmentation=strong": 0.6102, "ConvNeXt-tiny fine-tuned: loss=ordinal, augmentation=strong": 0.6102, "ConvNeXt-tiny fine-tuned: loss=ce, augmentation=none": 0.6102}


## Text — classes ['road', 'streetlight', 'water_supply', 'drainage', 'garbage', 'other', 'unclear']

### word | logreg (family classic, ECE iid=None, ood=0.299, ms/text=0.002, train_s=0.3, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9697, CI95=[0.9293, 1.0], macro-P=0.9691, macro-R=0.9662, macro-F1=0.9671, mean|class error|=0.0808) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.8462 | 0.9167 | 0.88 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[15, 0, 0, 1, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [1, 0, 0, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 1, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9301, CI95=[0.9006, 0.9596], macro-P=0.9357, macro-R=0.9259, macro-F1=0.9284, mean|class error|=0.1949) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.8571 | 0.9 | 0.878 |
| streetlight | 0.95 | 0.95 | 0.95 |
| water_supply | 0.9524 | 1.0 | 0.9756 |
| drainage | 0.8409 | 0.925 | 0.881 |
| garbage | 0.975 | 0.975 | 0.975 |
| other | 1.0 | 0.7812 | 0.8772 |
| unclear | 0.9744 | 0.95 | 0.962 |
confusion: [[36, 1, 0, 3, 0, 0, 0], [1, 38, 0, 1, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [3, 0, 0, 37, 0, 0, 0], [0, 0, 0, 0, 39, 0, 1], [1, 0, 2, 3, 1, 25, 0], [1, 1, 0, 0, 0, 0, 38]]

### word | ridge (linear regression on one-hot) (family classic, ECE iid=None, ood=0.1257, ms/text=0.0, train_s=0.0, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9697, CI95=[0.9293, 1.0], macro-P=0.9691, macro-R=0.9662, macro-F1=0.9671, mean|class error|=0.0808) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.8462 | 0.9167 | 0.88 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[15, 0, 0, 1, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [1, 0, 0, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 1, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9375, CI95=[0.9081, 0.9669], macro-P=0.9433, macro-R=0.9339, macro-F1=0.9365, mean|class error|=0.1728) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.875 | 0.875 | 0.875 |
| streetlight | 0.9744 | 0.95 | 0.962 |
| water_supply | 0.9524 | 1.0 | 0.9756 |
| drainage | 0.8261 | 0.95 | 0.8837 |
| garbage | 1.0 | 0.975 | 0.9873 |
| other | 1.0 | 0.8125 | 0.8966 |
| unclear | 0.975 | 0.975 | 0.975 |
confusion: [[35, 1, 0, 4, 0, 0, 0], [1, 38, 0, 1, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [2, 0, 0, 38, 0, 0, 0], [0, 0, 0, 0, 39, 0, 1], [1, 0, 2, 3, 0, 26, 0], [1, 0, 0, 0, 0, 0, 39]]

### word | linear SVM (family classic, ECE iid=None, ood=0.1487, ms/text=0.0, train_s=0.0, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9697, CI95=[0.9293, 1.0], macro-P=0.9691, macro-R=0.9662, macro-F1=0.9671, mean|class error|=0.0808) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.8462 | 0.9167 | 0.88 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[15, 0, 0, 1, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [1, 0, 0, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 1, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9338, CI95=[0.9043, 0.9632], macro-P=0.9397, macro-R=0.9304, macro-F1=0.933, mean|class error|=0.1838) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.8537 | 0.875 | 0.8642 |
| streetlight | 0.9744 | 0.95 | 0.962 |
| water_supply | 0.9524 | 1.0 | 0.9756 |
| drainage | 0.8222 | 0.925 | 0.8706 |
| garbage | 1.0 | 0.975 | 0.9873 |
| other | 1.0 | 0.8125 | 0.8966 |
| unclear | 0.975 | 0.975 | 0.975 |
confusion: [[35, 1, 0, 4, 0, 0, 0], [1, 38, 0, 1, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [3, 0, 0, 37, 0, 0, 0], [0, 0, 0, 0, 39, 0, 1], [1, 0, 2, 3, 0, 26, 0], [1, 0, 0, 0, 0, 0, 39]]

### word | complement NB (family classic, ECE iid=None, ood=0.3569, ms/text=0.002, train_s=0.0, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9697, CI95=[0.9293, 1.0], macro-P=0.9691, macro-R=0.9662, macro-F1=0.9671, mean|class error|=0.0808) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.8462 | 0.9167 | 0.88 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[15, 0, 0, 1, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [1, 0, 0, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 1, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9632, CI95=[0.9412, 0.9816], macro-P=0.9675, macro-R=0.9607, macro-F1=0.9628, mean|class error|=0.1066) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.95 | 0.95 | 0.95 |
| streetlight | 0.9744 | 0.95 | 0.962 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.8478 | 0.975 | 0.907 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.875 | 0.9333 |
| unclear | 1.0 | 0.975 | 0.9873 |
confusion: [[38, 0, 0, 2, 0, 0, 0], [0, 38, 0, 2, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [1, 0, 0, 39, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [1, 0, 0, 3, 0, 28, 0], [0, 1, 0, 0, 0, 0, 39]]

### word | SGD (log loss) (family classic, ECE iid=None, ood=0.2445, ms/text=0.0, train_s=0.0, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9697, CI95=[0.9293, 1.0], macro-P=0.9691, macro-R=0.9662, macro-F1=0.9671, mean|class error|=0.0808) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.8462 | 0.9167 | 0.88 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[15, 0, 0, 1, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [1, 0, 0, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 1, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9338, CI95=[0.9043, 0.9632], macro-P=0.9397, macro-R=0.9295, macro-F1=0.9319, mean|class error|=0.1765) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.875 | 0.875 | 0.875 |
| streetlight | 0.9744 | 0.95 | 0.962 |
| water_supply | 0.9524 | 1.0 | 0.9756 |
| drainage | 0.8261 | 0.95 | 0.8837 |
| garbage | 0.975 | 0.975 | 0.975 |
| other | 1.0 | 0.7812 | 0.8772 |
| unclear | 0.975 | 0.975 | 0.975 |
confusion: [[35, 1, 0, 4, 0, 0, 0], [1, 38, 0, 1, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [2, 0, 0, 38, 0, 0, 0], [0, 0, 0, 0, 39, 0, 1], [1, 0, 2, 3, 1, 25, 0], [1, 0, 0, 0, 0, 0, 39]]

### word | random forest (family classic, ECE iid=None, ood=0.4145, ms/text=0.2, train_s=0.7, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.8889, CI95=[0.8182, 0.9396], macro-P=0.895, macro-R=0.8718, macro-F1=0.8713, mean|class error|=0.1818) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 0.8889 | 1.0 | 0.9412 |
| water_supply | 0.8421 | 1.0 | 0.9143 |
| drainage | 0.8571 | 0.5 | 0.6316 |
| garbage | 0.8824 | 0.9375 | 0.9091 |
| other | 1.0 | 0.7273 | 0.8421 |
| unclear | 0.8571 | 1.0 | 0.9231 |
confusion: [[15, 1, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [1, 0, 3, 6, 1, 0, 1], [0, 1, 0, 0, 15, 0, 0], [0, 0, 0, 1, 1, 8, 1], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.8603, CI95=[0.8162, 0.9007], macro-P=0.8611, macro-R=0.8563, macro-F1=0.8567, mean|class error|=0.3934) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.7907 | 0.85 | 0.8193 |
| streetlight | 0.8636 | 0.95 | 0.9048 |
| water_supply | 0.9524 | 1.0 | 0.9756 |
| drainage | 0.7143 | 0.75 | 0.7317 |
| garbage | 0.9744 | 0.95 | 0.962 |
| other | 0.7931 | 0.7188 | 0.7541 |
| unclear | 0.9394 | 0.775 | 0.8493 |
confusion: [[34, 0, 0, 5, 0, 1, 0], [1, 38, 0, 1, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [6, 1, 0, 30, 1, 2, 0], [0, 1, 0, 0, 38, 0, 1], [0, 1, 2, 5, 0, 23, 1], [2, 3, 0, 1, 0, 3, 31]]

### char | logreg (family classic, ECE iid=None, ood=0.399, ms/text=0.0, train_s=0.6, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9899, CI95=[0.9697, 1.0], macro-P=0.989, macro-R=0.987, macro-F1=0.9875, mean|class error|=0.0101) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 0.9231 | 1.0 | 0.96 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 10, 1], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9743, CI95=[0.9559, 0.9926], macro-P=0.977, macro-R=0.9714, macro-F1=0.973, mean|class error|=0.1176) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9091 | 1.0 | 0.9524 |
| streetlight | 0.9302 | 1.0 | 0.9639 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 0.975 | 0.9873 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.875 | 0.9333 |
| unclear | 1.0 | 0.95 | 0.9744 |
confusion: [[40, 0, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [1, 0, 0, 39, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [2, 2, 0, 0, 0, 28, 0], [1, 1, 0, 0, 0, 0, 38]]

### char | ridge (linear regression on one-hot) (family classic, ECE iid=None, ood=0.0979, ms/text=0.002, train_s=0.1, params_M=None, seeds=null)

#### IID test  (n=99, acc=1.0, CI95=[1.0, 1.0], macro-P=1.0, macro-R=1.0, macro-F1=1.0, mean|class error|=0.0) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 1.0 | 1.0 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.989, CI95=[0.9743, 1.0], macro-P=0.99, macro-R=0.9875, macro-F1=0.9884, mean|class error|=0.0588) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9302 | 1.0 | 0.9639 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9375 | 0.9677 |
| unclear | 1.0 | 0.975 | 0.9873 |
confusion: [[40, 0, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [0, 0, 0, 40, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [2, 0, 0, 0, 0, 30, 0], [1, 0, 0, 0, 0, 0, 39]]

### char | linear SVM (family classic, ECE iid=None, ood=0.2254, ms/text=0.002, train_s=0.1, params_M=None, seeds=null)

#### IID test  (n=99, acc=1.0, CI95=[1.0, 1.0], macro-P=1.0, macro-R=1.0, macro-F1=1.0, mean|class error|=0.0) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 1.0 | 1.0 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9743, CI95=[0.9559, 0.9926], macro-P=0.977, macro-R=0.9714, macro-F1=0.973, mean|class error|=0.1176) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9091 | 1.0 | 0.9524 |
| streetlight | 0.9302 | 1.0 | 0.9639 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 0.975 | 0.9873 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.875 | 0.9333 |
| unclear | 1.0 | 0.95 | 0.9744 |
confusion: [[40, 0, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [1, 0, 0, 39, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [2, 2, 0, 0, 0, 28, 0], [1, 1, 0, 0, 0, 0, 38]]

### char | complement NB (family classic, ECE iid=None, ood=0.365, ms/text=0.002, train_s=0.0, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9899, CI95=[0.9697, 1.0], macro-P=0.989, macro-R=0.987, macro-F1=0.9875, mean|class error|=0.0202) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.9231 | 1.0 | 0.96 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 1, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9632, CI95=[0.9375, 0.9853], macro-P=0.9668, macro-R=0.9589, macro-F1=0.9605, mean|class error|=0.1471) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9091 | 1.0 | 0.9524 |
| streetlight | 0.9302 | 1.0 | 0.9639 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.9756 | 1.0 | 0.9877 |
| garbage | 0.9524 | 1.0 | 0.9756 |
| other | 1.0 | 0.8125 | 0.8966 |
| unclear | 1.0 | 0.9 | 0.9474 |
confusion: [[40, 0, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [0, 0, 0, 40, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [3, 1, 0, 1, 1, 26, 0], [1, 2, 0, 0, 1, 0, 36]]

### char | SGD (log loss) (family classic, ECE iid=None, ood=0.0721, ms/text=0.003, train_s=0.0, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9899, CI95=[0.9697, 1.0], macro-P=0.989, macro-R=0.987, macro-F1=0.9875, mean|class error|=0.0202) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.9231 | 1.0 | 0.96 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 1, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9743, CI95=[0.9559, 0.9926], macro-P=0.9767, macro-R=0.9723, macro-F1=0.9734, mean|class error|=0.1213) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9524 | 1.0 | 0.9756 |
| streetlight | 0.9091 | 1.0 | 0.9524 |
| water_supply | 0.9756 | 1.0 | 0.9877 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9062 | 0.9508 |
| unclear | 1.0 | 0.9 | 0.9474 |
confusion: [[40, 0, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [0, 0, 0, 40, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [1, 2, 0, 0, 0, 29, 0], [1, 2, 1, 0, 0, 0, 36]]

### LaBSE embeddings + logreg (family embedding, ECE iid=None, ood=0.1175, ms/text=24.136, train_s=18.5, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9798, CI95=[0.9495, 1.0], macro-P=0.9827, macro-R=0.9821, macro-F1=0.9821, mean|class error|=0.0303) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9412 | 1.0 | 0.9697 |
| streetlight | 1.0 | 0.9375 | 0.9677 |
| water_supply | 0.9375 | 0.9375 | 0.9375 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 1.0 | 1.0 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 15, 1, 0, 0, 0, 0], [1, 0, 15, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.7574, CI95=[0.7096, 0.8051], macro-P=0.7669, macro-R=0.75, macro-F1=0.7503, mean|class error|=0.636) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.5614 | 0.8 | 0.6598 |
| streetlight | 0.875 | 0.875 | 0.875 |
| water_supply | 0.8293 | 0.85 | 0.8395 |
| drainage | 0.5 | 0.425 | 0.4595 |
| garbage | 0.8409 | 0.925 | 0.881 |
| other | 0.7619 | 0.5 | 0.6038 |
| unclear | 1.0 | 0.875 | 0.9333 |
confusion: [[32, 1, 0, 5, 0, 2, 0], [0, 35, 0, 5, 0, 0, 0], [1, 0, 34, 5, 0, 0, 0], [17, 0, 5, 17, 1, 0, 0], [0, 0, 0, 1, 37, 2, 0], [6, 2, 1, 1, 6, 16, 0], [1, 2, 1, 0, 0, 1, 35]]

### multilingual-E5 embeddings + logreg (family embedding, ECE iid=None, ood=0.2703, ms/text=21.298, train_s=16.3, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9697, CI95=[0.9293, 1.0], macro-P=0.9774, macro-R=0.9621, macro-F1=0.9673, mean|class error|=0.1313) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.8421 | 1.0 | 0.9143 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 0.9167 | 0.9565 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.8182 | 0.9 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [1, 0, 0, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [2, 0, 0, 0, 0, 9, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9375, CI95=[0.9081, 0.9669], macro-P=0.9418, macro-R=0.9295, macro-F1=0.9305, mean|class error|=0.1728) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.8478 | 0.975 | 0.907 |
| streetlight | 0.9756 | 1.0 | 0.9877 |
| water_supply | 1.0 | 0.925 | 0.961 |
| drainage | 0.8864 | 0.975 | 0.9286 |
| garbage | 0.9286 | 0.975 | 0.9512 |
| other | 0.9545 | 0.6562 | 0.7778 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[39, 0, 0, 1, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [1, 0, 37, 2, 0, 0, 0], [1, 0, 0, 39, 0, 0, 0], [0, 0, 0, 0, 39, 1, 0], [5, 1, 0, 2, 3, 21, 0], [0, 0, 0, 0, 0, 0, 40]]

### MiniLM-multilingual embeddings + logreg (family embedding, ECE iid=None, ood=0.2558, ms/text=11.986, train_s=9.2, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9596, CI95=[0.9192, 0.9899], macro-P=0.9623, macro-R=0.9521, macro-F1=0.9532, mean|class error|=0.101) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 0.9412 | 1.0 | 0.9697 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.8571 | 1.0 | 0.9231 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.7273 | 0.8421 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[15, 1, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [1, 0, 0, 2, 0, 8, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9191, CI95=[0.886, 0.9485], macro-P=0.9158, macro-R=0.9152, macro-F1=0.9148, mean|class error|=0.1949) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9167 | 0.825 | 0.8684 |
| streetlight | 0.9524 | 1.0 | 0.9756 |
| water_supply | 0.9512 | 0.975 | 0.963 |
| drainage | 0.8605 | 0.925 | 0.8916 |
| garbage | 0.9487 | 0.925 | 0.9367 |
| other | 0.7812 | 0.7812 | 0.7812 |
| unclear | 1.0 | 0.975 | 0.9873 |
confusion: [[33, 1, 1, 3, 1, 1, 0], [0, 40, 0, 0, 0, 0, 0], [1, 0, 39, 0, 0, 0, 0], [0, 0, 1, 37, 0, 2, 0], [0, 0, 0, 0, 37, 3, 0], [2, 1, 0, 3, 1, 25, 0], [0, 0, 0, 0, 0, 1, 39]]

### DistilBERT-multilingual (fine-tuned) (family finetuned, ECE iid=None, ood=0.0585, ms/text=0.309, train_s=23.0, params_M=135.3, seeds={"iid_acc": {"mean": 0.9865, "std": 0.0058, "n": 3}, "ood_acc": {"mean": 0.6605, "std": 0.046, "n": 3}, "ood_macro_f1": {"mean": 0.6558, "std": 0.0343, "n": 3}})

#### IID test  (n=99, acc=0.9798, CI95=[0.9495, 1.0], macro-P=0.9821, macro-R=0.9821, macro-F1=0.9821, mean|class error|=0.0202) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 0.9375 | 0.9375 | 0.9375 |
| water_supply | 0.9375 | 0.9375 | 0.9375 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 1.0 | 1.0 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 15, 1, 0, 0, 0, 0], [0, 1, 15, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.6287, CI95=[0.5735, 0.6875], macro-P=0.7409, macro-R=0.6205, macro-F1=0.6343, mean|class error|=1.0515) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.6545 | 0.9 | 0.7579 |
| streetlight | 0.3115 | 0.475 | 0.3762 |
| water_supply | 0.9231 | 0.9 | 0.9114 |
| drainage | 0.4333 | 0.65 | 0.52 |
| garbage | 0.8636 | 0.475 | 0.6129 |
| other | 1.0 | 0.3438 | 0.5116 |
| unclear | 1.0 | 0.6 | 0.75 |
confusion: [[36, 3, 0, 1, 0, 0, 0], [2, 19, 0, 19, 0, 0, 0], [0, 2, 36, 2, 0, 0, 0], [8, 6, 0, 26, 0, 0, 0], [2, 14, 1, 4, 19, 0, 0], [7, 2, 2, 8, 2, 11, 0], [0, 15, 0, 0, 1, 0, 24]]

### XLM-R base (fine-tuned) (family finetuned, ECE iid=None, ood=0.0344, ms/text=0.603, train_s=47.6, params_M=278.0, seeds={"iid_acc": {"mean": 0.9832, "std": 0.0058, "n": 3}, "ood_acc": {"mean": 0.9608, "std": 0.0185, "n": 3}, "ood_macro_f1": {"mean": 0.9592, "std": 0.0189, "n": 3}})

#### IID test  (n=99, acc=0.9798, CI95=[0.9495, 1.0], macro-P=0.9832, macro-R=0.9792, macro-F1=0.9805, mean|class error|=0.0202) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 0.9375 | 0.9677 |
| streetlight | 0.9412 | 1.0 | 0.9697 |
| water_supply | 0.9412 | 1.0 | 0.9697 |
| drainage | 1.0 | 0.9167 | 0.9565 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 1.0 | 1.0 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[15, 1, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 1, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9779, CI95=[0.9596, 0.9927], macro-P=0.9771, macro-R=0.9777, macro-F1=0.9768, mean|class error|=0.0551) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9524 | 1.0 | 0.9756 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 0.9756 | 1.0 | 0.9877 |
| drainage | 1.0 | 0.975 | 0.9873 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 0.9118 | 0.9688 | 0.9394 |
| unclear | 1.0 | 0.9 | 0.9474 |
confusion: [[40, 0, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [1, 0, 0, 39, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [0, 0, 1, 0, 0, 31, 0], [1, 0, 0, 0, 0, 3, 36]]

### MuRIL base (fine-tuned) (family finetuned, ECE iid=None, ood=0.7158, ms/text=0.552, train_s=42.8, params_M=237.6, seeds={"iid_acc": {"mean": 0.9899, "std": 0.0101, "n": 3}, "ood_acc": {"mean": 0.924, "std": 0.0598, "n": 3}, "ood_macro_f1": {"mean": 0.9181, "std": 0.069, "n": 3}})

#### IID test  (n=99, acc=1.0, CI95=[1.0, 1.0], macro-P=1.0, macro-R=1.0, macro-F1=1.0, mean|class error|=0.0) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 1.0 | 1.0 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9449, CI95=[0.919, 0.9706], macro-P=0.9551, macro-R=0.9402, macro-F1=0.9433, mean|class error|=0.2169) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.78 | 0.975 | 0.8667 |
| streetlight | 0.9302 | 1.0 | 0.9639 |
| water_supply | 0.9756 | 1.0 | 0.9877 |
| drainage | 1.0 | 0.875 | 0.9333 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.7812 | 0.8772 |
| unclear | 1.0 | 0.95 | 0.9744 |
confusion: [[39, 1, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [5, 0, 0, 35, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [6, 0, 1, 0, 0, 25, 0], [0, 2, 0, 0, 0, 0, 38]]

### IndicBERT v2 (fine-tuned) (family finetuned, ECE iid=None, ood=0.0349, ms/text=0.53, train_s=45.0, params_M=278.0, seeds={"iid_acc": {"mean": 0.9899, "std": 0.0101, "n": 3}, "ood_acc": {"mean": 0.9485, "std": 0.0195, "n": 3}, "ood_macro_f1": {"mean": 0.9469, "std": 0.0203, "n": 3}})

#### IID test  (n=99, acc=0.9899, CI95=[0.9697, 1.0], macro-P=0.9916, macro-R=0.9881, macro-F1=0.9895, mean|class error|=0.0101) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 0.9412 | 1.0 | 0.9697 |
| drainage | 1.0 | 0.9167 | 0.9565 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 1.0 | 1.0 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 1, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9632, CI95=[0.9412, 0.9853], macro-P=0.9662, macro-R=0.9598, macro-F1=0.9616, mean|class error|=0.1176) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.8864 | 0.975 | 0.9286 |
| streetlight | 0.9524 | 1.0 | 0.9756 |
| water_supply | 0.9756 | 1.0 | 0.9877 |
| drainage | 0.9487 | 0.925 | 0.9367 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.8438 | 0.9153 |
| unclear | 1.0 | 0.975 | 0.9873 |
confusion: [[39, 1, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [3, 0, 0, 37, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [2, 0, 1, 2, 0, 27, 0], [0, 1, 0, 0, 0, 0, 39]]

### mDeBERTa-v3 base (fine-tuned) (family finetuned, ECE iid=None, ood=0.0708, ms/text=1.105, train_s=65.3, params_M=278.8, seeds={"iid_acc": {"mean": 0.9764, "std": 0.0058, "n": 3}, "ood_acc": {"mean": 0.7953, "std": 0.0551, "n": 3}, "ood_macro_f1": {"mean": 0.7905, "std": 0.0562, "n": 3}})

#### IID test  (n=99, acc=0.9798, CI95=[0.9495, 1.0], macro-P=0.9832, macro-R=0.9781, macro-F1=0.9799, mean|class error|=0.0606) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9412 | 1.0 | 0.9697 |
| streetlight | 1.0 | 0.9375 | 0.9677 |
| water_supply | 0.9412 | 1.0 | 0.9697 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 15, 1, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [1, 0, 0, 0, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.8566, CI95=[0.8088, 0.8971], macro-P=0.8692, macro-R=0.8527, macro-F1=0.8535, mean|class error|=0.3566) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.814 | 0.875 | 0.8434 |
| streetlight | 0.7091 | 0.975 | 0.8211 |
| water_supply | 0.8864 | 0.975 | 0.9286 |
| drainage | 0.8065 | 0.625 | 0.7042 |
| garbage | 0.9487 | 0.925 | 0.9367 |
| other | 0.92 | 0.7188 | 0.807 |
| unclear | 1.0 | 0.875 | 0.9333 |
confusion: [[35, 4, 0, 0, 0, 1, 0], [0, 39, 0, 1, 0, 0, 0], [0, 1, 39, 0, 0, 0, 0], [3, 8, 4, 25, 0, 0, 0], [0, 0, 0, 2, 37, 1, 0], [5, 1, 1, 0, 2, 23, 0], [0, 2, 0, 3, 0, 0, 35]]

### LoRA Qwen2.5-1.5B-Instruct (LoRA) (family finetuned, ECE iid=None, ood=0.0324, ms/text=8.365, train_s=30.8, params_M=1562.2, seeds={"iid_acc": {"mean": 0.9798, "std": 0.0267, "n": 3}, "ood_acc": {"mean": 0.8529, "std": 0.0511, "n": 3}, "ood_macro_f1": {"mean": 0.8514, "std": 0.0504, "n": 3}})

#### IID test  (n=99, acc=0.9899, CI95=[0.9697, 1.0], macro-P=0.9881, macro-R=0.9881, macro-F1=0.9876, mean|class error|=0.0101) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 0.9167 | 1.0 | 0.9565 |
| unclear | 1.0 | 0.9167 | 0.9565 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 11, 0], [0, 0, 0, 0, 0, 1, 11]]

#### OOD (code-mixed) test  (n=272, acc=0.8787, CI95=[0.8382, 0.9154], macro-P=0.8824, macro-R=0.8804, macro-F1=0.8744, mean|class error|=0.2757) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9048 | 0.95 | 0.9268 |
| streetlight | 0.8889 | 1.0 | 0.9412 |
| water_supply | 0.9756 | 1.0 | 0.9877 |
| drainage | 0.8974 | 0.875 | 0.8861 |
| garbage | 1.0 | 0.75 | 0.8571 |
| other | 0.6977 | 0.9375 | 0.8 |
| unclear | 0.8125 | 0.65 | 0.7222 |
confusion: [[38, 0, 0, 1, 0, 1, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [3, 1, 0, 35, 0, 1, 0], [0, 0, 0, 3, 30, 1, 6], [1, 0, 1, 0, 0, 30, 0], [0, 4, 0, 0, 0, 10, 26]]

### LLM zero-shot (family llm, ECE iid=None, ood=0.1324, ms/text=1902.234, train_s=None, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.8687, CI95=[0.798, 0.9293], macro-P=0.7618, macro-R=0.8393, macro-F1=0.7919, mean|class error|=0.2525) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 0.9412 | 1.0 | 0.9697 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 0.8824 | 0.9375 | 0.9091 |
| other | 0.0 | 0.0 | 0.0 |
| unclear | 0.5714 | 1.0 | 0.7273 |
confusion: [[15, 0, 0, 0, 0, 0, 1], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 15, 0, 1], [1, 0, 1, 0, 2, 0, 7], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.8676, CI95=[0.8272, 0.9081], macro-P=0.7664, macro-R=0.8429, macro-F1=0.7978, mean|class error|=0.1949) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.975 | 0.975 | 0.975 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 0.9091 | 1.0 | 0.9524 |
| drainage | 0.9756 | 1.0 | 0.9877 |
| garbage | 0.9048 | 0.95 | 0.9268 |
| other | 0.0 | 0.0 | 0.0 |
| unclear | 0.6 | 0.975 | 0.7429 |
confusion: [[39, 0, 0, 0, 0, 0, 1], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [0, 0, 0, 40, 0, 0, 0], [0, 0, 1, 1, 38, 0, 0], [0, 0, 3, 0, 4, 0, 25], [1, 0, 0, 0, 0, 0, 39]]

### hybrid | MiniLM-multilingual embeddings + logreg (family hybrid, ECE iid=None, ood=None, ms/text=46.226, train_s=None, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9596, CI95=[0.9192, 0.9899], macro-P=0.9623, macro-R=0.9521, macro-F1=0.9532, mean|class error|=0.101) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 0.9412 | 1.0 | 0.9697 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 0.8571 | 1.0 | 0.9231 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.7273 | 0.8421 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[15, 1, 0, 0, 0, 0, 0], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [1, 0, 0, 2, 0, 8, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9338, CI95=[0.9044, 0.9596], macro-P=0.9312, macro-R=0.9295, macro-F1=0.9299, mean|class error|=0.1507) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9231 | 0.9 | 0.9114 |
| streetlight | 0.9524 | 1.0 | 0.9756 |
| water_supply | 0.975 | 0.975 | 0.975 |
| drainage | 0.8605 | 0.925 | 0.8916 |
| garbage | 0.9744 | 0.95 | 0.962 |
| other | 0.8333 | 0.7812 | 0.8065 |
| unclear | 1.0 | 0.975 | 0.9873 |
confusion: [[36, 1, 0, 3, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [1, 0, 39, 0, 0, 0, 0], [0, 0, 1, 37, 0, 2, 0], [0, 0, 0, 0, 38, 2, 0], [2, 1, 0, 3, 1, 25, 0], [0, 0, 0, 0, 0, 1, 39]]

### hybrid | MuRIL base (fine-tuned) (family hybrid, ECE iid=None, ood=None, ms/text=1902.786, train_s=None, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.8687, CI95=[0.798, 0.9293], macro-P=0.7618, macro-R=0.8393, macro-F1=0.7919, mean|class error|=0.2525) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 0.9412 | 1.0 | 0.9697 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 0.8824 | 0.9375 | 0.9091 |
| other | 0.0 | 0.0 | 0.0 |
| unclear | 0.5714 | 1.0 | 0.7273 |
confusion: [[15, 0, 0, 0, 0, 0, 1], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 15, 0, 1], [1, 0, 1, 0, 2, 0, 7], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.8676, CI95=[0.8272, 0.9081], macro-P=0.7664, macro-R=0.8429, macro-F1=0.7978, mean|class error|=0.1949) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.975 | 0.975 | 0.975 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 0.9091 | 1.0 | 0.9524 |
| drainage | 0.9756 | 1.0 | 0.9877 |
| garbage | 0.9048 | 0.95 | 0.9268 |
| other | 0.0 | 0.0 | 0.0 |
| unclear | 0.6 | 0.975 | 0.7429 |
confusion: [[39, 0, 0, 0, 0, 0, 1], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [0, 0, 0, 40, 0, 0, 0], [0, 0, 1, 1, 38, 0, 0], [0, 0, 3, 0, 4, 0, 25], [1, 0, 0, 0, 0, 0, 39]]

### hybrid | mDeBERTa-v3 base (fine-tuned) (family hybrid, ECE iid=None, ood=None, ms/text=8.714, train_s=None, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9798, CI95=[0.9495, 1.0], macro-P=0.9832, macro-R=0.9781, macro-F1=0.9799, mean|class error|=0.0606) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9412 | 1.0 | 0.9697 |
| streetlight | 1.0 | 0.9375 | 0.9677 |
| water_supply | 0.9412 | 1.0 | 0.9697 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 1.0 | 1.0 | 1.0 |
confusion: [[16, 0, 0, 0, 0, 0, 0], [0, 15, 1, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [0, 0, 0, 12, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [1, 0, 0, 0, 0, 10, 0], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.8603, CI95=[0.8162, 0.9008], macro-P=0.873, macro-R=0.8563, macro-F1=0.8576, mean|class error|=0.3529) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.814 | 0.875 | 0.8434 |
| streetlight | 0.7091 | 0.975 | 0.8211 |
| water_supply | 0.907 | 0.975 | 0.9398 |
| drainage | 0.8125 | 0.65 | 0.7222 |
| garbage | 0.9487 | 0.925 | 0.9367 |
| other | 0.92 | 0.7188 | 0.807 |
| unclear | 1.0 | 0.875 | 0.9333 |
confusion: [[35, 4, 0, 0, 0, 1, 0], [0, 39, 0, 1, 0, 0, 0], [0, 1, 39, 0, 0, 0, 0], [3, 8, 3, 26, 0, 0, 0], [0, 0, 0, 2, 37, 1, 0], [5, 1, 1, 0, 2, 23, 0], [0, 2, 0, 3, 0, 0, 35]]

### hybrid | word | complement NB (family hybrid, ECE iid=None, ood=None, ms/text=203.541, train_s=None, params_M=None, seeds=null)

#### IID test  (n=99, acc=0.9697, CI95=[0.9293, 1.0], macro-P=0.9707, macro-R=0.9662, macro-F1=0.9671, mean|class error|=0.101) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 0.9375 | 0.9375 | 0.9375 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 1.0 | 1.0 | 1.0 |
| drainage | 1.0 | 0.9167 | 0.9565 |
| garbage | 1.0 | 1.0 | 1.0 |
| other | 1.0 | 0.9091 | 0.9524 |
| unclear | 0.8571 | 1.0 | 0.9231 |
confusion: [[15, 0, 0, 0, 0, 0, 1], [0, 16, 0, 0, 0, 0, 0], [0, 0, 16, 0, 0, 0, 0], [1, 0, 0, 11, 0, 0, 0], [0, 0, 0, 0, 16, 0, 0], [0, 0, 0, 0, 0, 10, 1], [0, 0, 0, 0, 0, 0, 12]]

#### OOD (code-mixed) test  (n=272, acc=0.9669, CI95=[0.9449, 0.9854], macro-P=0.9711, macro-R=0.9598, macro-F1=0.9614, mean|class error|=0.0478) 
| class | precision | recall | F1 |
|---|---|---|---|
| road | 1.0 | 1.0 | 1.0 |
| streetlight | 1.0 | 1.0 | 1.0 |
| water_supply | 0.9524 | 1.0 | 0.9756 |
| drainage | 1.0 | 1.0 | 1.0 |
| garbage | 0.9756 | 1.0 | 0.9877 |
| other | 1.0 | 0.7188 | 0.8364 |
| unclear | 0.8696 | 1.0 | 0.9302 |
confusion: [[40, 0, 0, 0, 0, 0, 0], [0, 40, 0, 0, 0, 0, 0], [0, 0, 40, 0, 0, 0, 0], [0, 0, 0, 40, 0, 0, 0], [0, 0, 0, 0, 40, 0, 0], [0, 0, 2, 0, 1, 23, 6], [0, 0, 0, 0, 0, 0, 40]]
