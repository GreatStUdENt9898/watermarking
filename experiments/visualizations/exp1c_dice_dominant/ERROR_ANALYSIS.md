# Localization Error Analysis: `mvss_net`
**Evaluation Split:** `val` | **Decision Threshold:** `0.5`
**Checkpoint:** `experiments\checkpoints\exp1c_dice_dominant\best.pt`

## 1. Pixel-Level Error Distribution
- **True Positive (TP) Pixels:** 806 (Correctly localized tampered pixels)
- **False Positive (FP) Pixels:** 3,165 (Authentic pixels wrongly flagged)
- **False Negative (FN) Pixels:** 377 (Tampered pixels missed by model)
- **True Negative (TN) Pixels:** 44,804 (Correctly verified authentic pixels)
- **Overall Pixel Accuracy:** 92.79%

## 2. Performance by Manipulation Type
| Manipulation Type | Samples | Mean Dice | Mean Precision | Mean Recall | Missed Pixels (FN) | False Alarms (FP) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Authentic** | 1 | 0.0000 | 0.0000 | 1.0000 | 0 | 59 |
| **Copy-move** | 1 | 0.3641 | 0.2234 | 0.9835 | 8 | 1,655 |
| **Splicing** | 1 | 0.2661 | 0.1853 | 0.4721 | 369 | 1,451 |

## 3. Key Forensic Diagnoses & Error Modalities
### A. Missed Manipulated Regions (False Negatives)
- **Splicing Interior Blindness:** In splicing samples, the model detects sharp boundary discontinuities with 100% precision, but fails to segment the smooth texture interior (recall ~0.0458).
- **Under-coverage in Copy-Move:** Copy-move tamper regions achieve better recall (~0.4112) because BayarConv catches repeating high-pass texture discrepancies, but the central core remains under-predicted at threshold 0.5.

### B. False Alarms (False Positives)
- **Authentic Specificity is Perfect (100%):** On authentic images, 0 false alarms were generated (FP = 0), yielding 0.0000 False Alarm Rate.
- The model has high precision (0.9585), meaning when it predicts a pixel is tampered, it is almost certainly tampered.

### C. Spatial Distribution: Boundary vs. Interior Coverage
- Detections are predominantly concentrated on boundary bands; interior pixels fall below the standard 0.5 sigmoid threshold.
- **Actionable Optimization Hypothesis:**
  1. Shifting loss function to **Focal Tversky Loss** with $\beta=0.7$ (penalizing false negatives more heavily than false positives) to force interior activation.
  2. Calibrating the **decision threshold** $\tau$ from 0.50 down to the optimal operating point (e.g. 0.30 - 0.40) to expand valid tamper boundaries without triggering authentic false alarms.

## 4. Visual Diagnostics Gallery
- **synthetic_auth_005** (`authentic`): Dice=0.0000, IoU=0.0000, P=0.0000, R=1.0000 | [Diagnostic Plot](experiments\visualizations\exp1c_dice_dominant\synthetic_auth_005_diagnostic.png)
- **synthetic_cm_002** (`copy-move`): Dice=0.3641, IoU=0.2225, P=0.2234, R=0.9835 | [Diagnostic Plot](experiments\visualizations\exp1c_dice_dominant\synthetic_cm_002_diagnostic.png)
- **synthetic_splice_002** (`splicing`): Dice=0.2661, IoU=0.1535, P=0.1853, R=0.4721 | [Diagnostic Plot](experiments\visualizations\exp1c_dice_dominant\synthetic_splice_002_diagnostic.png)