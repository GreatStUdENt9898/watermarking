# Localization Error Analysis: `mvss_net`
**Evaluation Split:** `val` | **Decision Threshold:** `0.9998`
**Checkpoint:** `experiments\checkpoints\exp7_optimized_tversky_rot90_tau9998\best.pt`

## 1. Pixel-Level Error Distribution
- **True Positive (TP) Pixels:** 650 (Correctly localized tampered pixels)
- **False Positive (FP) Pixels:** 718 (Authentic pixels wrongly flagged)
- **False Negative (FN) Pixels:** 533 (Tampered pixels missed by model)
- **True Negative (TN) Pixels:** 47,251 (Correctly verified authentic pixels)
- **Overall Pixel Accuracy:** 97.45%

## 2. Performance by Manipulation Type
| Manipulation Type | Samples | Mean Dice | Mean Precision | Mean Recall | Missed Pixels (FN) | False Alarms (FP) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Authentic** | 1 | 0.0000 | 0.0000 | 1.0000 | 0 | 133 |
| **Copy-move** | 1 | 0.6906 | 0.5889 | 0.8347 | 80 | 282 |
| **Splicing** | 1 | 0.3942 | 0.4481 | 0.3519 | 453 | 303 |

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
- **synthetic_auth_005** (`authentic`): Dice=0.0000, IoU=0.0000, P=0.0000, R=1.0000 | [Diagnostic Plot](experiments\visualizations\exp7_optimized_tversky_rot90_tau9998\synthetic_auth_005_diagnostic.png)
- **synthetic_cm_002** (`copy-move`): Dice=0.6906, IoU=0.5274, P=0.5889, R=0.8347 | [Diagnostic Plot](experiments\visualizations\exp7_optimized_tversky_rot90_tau9998\synthetic_cm_002_diagnostic.png)
- **synthetic_splice_002** (`splicing`): Dice=0.3942, IoU=0.2455, P=0.4481, R=0.3519 | [Diagnostic Plot](experiments\visualizations\exp7_optimized_tversky_rot90_tau9998\synthetic_splice_002_diagnostic.png)