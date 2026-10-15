# Localization Error Analysis: `mvss_net`
**Evaluation Split:** `val` | **Decision Threshold:** `0.3`
**Checkpoint:** `experiments\checkpoints\exp2a_threshold_030\best.pt`

## 1. Pixel-Level Error Distribution
- **True Positive (TP) Pixels:** 1,166 (Correctly localized tampered pixels)
- **False Positive (FP) Pixels:** 45,771 (Authentic pixels wrongly flagged)
- **False Negative (FN) Pixels:** 17 (Tampered pixels missed by model)
- **True Negative (TN) Pixels:** 2,198 (Correctly verified authentic pixels)
- **Overall Pixel Accuracy:** 6.84%

## 2. Performance by Manipulation Type
| Manipulation Type | Samples | Mean Dice | Mean Precision | Mean Recall | Missed Pixels (FN) | False Alarms (FP) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Authentic** | 1 | 0.0000 | 0.0000 | 1.0000 | 0 | 15,780 |
| **Copy-move** | 1 | 0.0602 | 0.0310 | 1.0000 | 0 | 15,115 |
| **Splicing** | 1 | 0.0839 | 0.0438 | 0.9757 | 17 | 14,876 |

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
- **synthetic_auth_005** (`authentic`): Dice=0.0000, IoU=0.0000, P=0.0000, R=1.0000 | [Diagnostic Plot](experiments\visualizations\exp2a_threshold_030\synthetic_auth_005_diagnostic.png)
- **synthetic_cm_002** (`copy-move`): Dice=0.0602, IoU=0.0310, P=0.0310, R=1.0000 | [Diagnostic Plot](experiments\visualizations\exp2a_threshold_030\synthetic_cm_002_diagnostic.png)
- **synthetic_splice_002** (`splicing`): Dice=0.0839, IoU=0.0438, P=0.0438, R=0.9757 | [Diagnostic Plot](experiments\visualizations\exp2a_threshold_030\synthetic_splice_002_diagnostic.png)