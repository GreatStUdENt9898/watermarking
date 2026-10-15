# Forensic Dataset Specifications & Acquisition Guide

**Project:** Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization  
**Author:** Abhay Gupta (Reg No: 23BCI0101)  
**Date:** October 2026  

---

## 1. Overview of Prioritized Public Datasets

| Dataset | Primary Focus | Image Format | Ground-Truth Masks Included? | Kaggle Slug / Official Source | Storage Req. | License / Usage Terms |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CASIA v2.0** | Splicing & Copy-Move | JPEG, BMP, TIFF | **No (Official)**<br>Yes (Community Groundtruth) | `divg07/casia-20-image-tampering-detection-dataset` | ~3.28 GB | Academic Research Only (NLPR / CASIA) |
| **CoMoFoD** | Copy-Move (CMFD) with multi-postprocessing | PNG | **Yes** (strict `_B.png` binary masks) | `tusharchauhan1898/comofod` | ~3.21 GB | Non-commercial Academic Research (FER Zagreb) |
| **MIML (CVPR 2024)** | Modern in-the-wild manual edits | JPEG | **Yes** (auto-annotated & QES filtered) | `https://github.com/qcf-568/MIML` (Baidu Netdisk) | ~100+ GB | Research use (CVPR 2024 paper) |

---

## 2. Dataset 1: CASIA v2.0 (CASIA TIDE v2.0)

### 2.1 Metadata & Origin
* **Creators:** Institute of Automation, Chinese Academy of Sciences (CASIA), National Laboratory of Pattern Recognition (NLPR).
* **Reference Paper:** Dong, J., Wang, W., & Tan, T. (2013). *CASIA Image Tampering Detection Evaluation Database*. IEEE China Summit and International Conference on Signal and Information Processing (ChinaSIP).
* **Kaggle Slug:** `divg07/casia-20-image-tampering-detection-dataset`
* **Direct Kaggle URL:** [https://www.kaggle.com/datasets/divg07/casia-20-image-tampering-detection-dataset](https://www.kaggle.com/datasets/divg07/casia-20-image-tampering-detection-dataset)
* **Estimated Storage Requirement:** 3.28 GB (compressed archive), ~4.5 GB uncompressed.

### 2.2 Directory Structure
```
CASIA2.0/
├── Au/                                 <- Authentic (unaltered) images (~7,491 images)
│   ├── Au_ani_00001.jpg
│   ├── Au_nat_00010.jpg
│   └── ...
└── Tp/                                 <- Tampered images (~5,123 images)
    ├── Tp_S_CRN_M_N_nat00001_nat00002_00001.tif  <- Spliced image
    ├── Tp_D_CRN_M_N_ani00001_ani00001_00002.tif  <- Copy-Move image
    └── ...
```

### 2.3 Filename Parsing Rules & Source Relationships
* **Authentic Images:** Prefix `Au_<category>_<id>.<ext>`.
  * Categories: `ani` (animals), `art` (architecture), `nat` (nature), `pla` (plants), `sec` (scenes), `txt` (textures).
* **Tampered Images:** Pattern `Tp_<Technique>_<Morph>_<DonorCategory><DonorID>_<HostCategory><HostID>_<SeqID>.<ext>`.
  * `Tp_S_...`: Splicing (donor image is different from host image).
  * `Tp_D_...`: Copy-Move (donor image is identical to host image).
* **Source-Leakage Prevention Rule:** Spliced image `Tp_S_..._nat00001_nat00002_...` borrows pixels from `nat00001` and `nat00002`. In train/test split, if `nat00001` is in training, neither this tampered image nor the authentic `Au_nat_00001` may appear in the test set.

### 2.4 Ground-Truth Mask Caveat & Scientific Integrity
* **Critical Finding:** The original CASIA v2.0 dataset was released exclusively for **image-level classification** (authentic vs. forged). It does NOT include official ground-truth segmentation masks.
* Community-contributed masks (e.g. from GitHub `SunnyHaze/CASIA2.0-Corrected-Groundtruth` or Kaggle CASIA Groundtruth) were derived post-hoc.
* **Our Policy:** 
  1. We verify whether a corresponding ground truth mask file exists in `CASIA 2 Groundtruth`.
  2. If a tampered image lacks a verified ground-truth mask, it is marked as `MISSING_MASK` in our manifest and **excluded from supervised pixel-level training/evaluation**.
  3. We never generate artificial heuristic masks to fill missing ground truth annotations.

### 2.5 Download Instructions via Kaggle API
1. Obtain `kaggle.json` API token from `https://www.kaggle.com/settings` and place in `~/.kaggle/kaggle.json`.
2. Secure permissions:
   ```bash
   chmod 600 ~/.kaggle/kaggle.json  # Linux/MacOS
   # On Windows: stored in %USERPROFILE%\.kaggle\kaggle.json
   ```
3. Execute download:
   ```bash
   kaggle datasets download -d divg07/casia-20-image-tampering-detection-dataset -p data/raw/casia2 --unzip
   ```

---

## 3. Dataset 2: CoMoFoD (Copy-Move Forgery Database)

### 3.1 Metadata & Origin
* **Creators:** Laboratory for Systems and Signals, Faculty of Electrical Engineering and Computing (FER), University of Zagreb, Croatia.
* **Reference Paper:** Tralic, D., Zupancic, I., Grgic, S., & Grgic, M. (2013). *CoMoFoD – New Database for Copy-Move Forgery Detection and Evaluation*. 55th International Symposium ELMAR.
* **Kaggle Slug:** `tusharchauhan1898/comofod`
* **Direct Kaggle URL:** [https://www.kaggle.com/datasets/tusharchauhan1898/comofod](https://www.kaggle.com/datasets/tusharchauhan1898/comofod)
* **Official Academic Source:** `http://www.vcl.fer.hr/comofod/`
* **Estimated Storage Requirement:** 3.21 GB.

### 3.2 Directory Structure & Strict Suffix Rules
```
comofod/
├── 001_O.png                           <- Original authentic master image
├── 001_B.png                           <- Master Binary Ground-Truth Mask (0=authentic, 255=forged)
├── 001_M.png                           <- Multi-colored visualization mask
├── 001_F.png                           <- Base forged/tampered image
├── 001_F_BC1.png                       <- Forged with Brightness Change (Factor 1)
├── 001_F_CA1.png                       <- Forged with Contrast Adjustment
├── 001_F_CR1.png                       <- Forged with Color Reduction
├── 001_F_IB1.png                       <- Forged with Image Blurring
├── 001_F_JC1.png                       <- Forged with JPEG Compression (Factor 1)
├── 001_F_NA1.png                       <- Forged with Noise Adding
└── ...
```

### 3.3 Evaluation Protocol & Leakage Prevention
* Every forged image belongs to a base image ID (e.g. `001`).
* All variations (`001_F`, `001_F_BC1`, `001_F_JC1`, ...) correspond to the single master binary mask `001_B.png`.
* **Group Split Requirement:** Train/validation/test splits must be grouped strictly by the numeric prefix (`001`, `002`, ...). Placing `001_F_BC1` in train and `001_F_JC1` in test constitutes data leakage.

### 3.4 Download Instructions via Kaggle API
```bash
kaggle datasets download -d tusharchauhan1898/comofod -p data/raw/comofod --unzip
```

---

## 4. Dataset 3: MIML (Towards Modern Image Manipulation Localization)

### 4.1 Metadata & Origin
* **Creators:** Chenfan Qu, et al. (CVPR 2024).
* **Reference Paper:** Qu, C., et al. (2024). *Towards Modern Image Manipulation Localization: A Large-Scale Dataset and Novel Methods*. IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR 2024).
* **GitHub Repository:** [https://github.com/qcf-568/MIML](https://github.com/qcf-568/MIML)
* **Scale:** 123,150 manually forged images with pixel-level annotations derived from Reddit PhotoshopBattles using constrained auto-annotation (CAAA) and Quality Estimation Score (QES) filtering.

### 4.2 Hosting & Acquisition Constraints
* **Storage Requirement:** > 100 GB for the full training set.
* **Hosting Platform:** Primary distribution is hosted on **Baidu Netdisk**:
  * Link: `https://pan.baidu.com/s/1f6IpxTvBZNeFnvGMfURj1A`
  * Extraction Code / Password: `MIML`
* **Account Requirement:** Requires a Baidu Netdisk account with international SMS verification.
* **Operational Recommendation:** Because the full MIML dataset requires > 100 GB and manual Baidu download, it is intended for secondary pretraining in heavy cloud environments. For our local pipeline and Kaggle experiments, we support MIML format specification (`<id>.jpg` paired with `<id>.png`), while utilizing CASIA v2.0 and CoMoFoD as the primary benchmark candidates.

---

## 5. Unified Dataset Manifest Schema

Every discovered sample across all supported datasets is normalized into a standardized CSV manifest (`data/processed/dataset_manifest.csv`) with the following columns:

| Column Name | Type | Description |
| :--- | :--- | :--- |
| `sample_id` | str | Unique sample identifier (e.g. `comofod_001_F_BC1`) |
| `image_path` | str | Absolute or relative path to the image file |
| `mask_path` | str | Path to corresponding ground-truth mask, or `None` if authentic |
| `image_width` | int | Native image width in pixels |
| `image_height` | int | Native image height in pixels |
| `image_channels` | int | Number of color channels (e.g. 3 for RGB) |
| `class_label` | str | `authentic` or `tampered` |
| `manipulation_type` | str | `splicing`, `copy-move`, `authentic`, `removal`, `unknown` |
| `dataset_source` | str | `casia2`, `comofod`, `miml`, or `synthetic` |
| `source_group_id` | str | Grouping ID to prevent train/test source leakage |
| `tamper_ratio` | float | Percentage of tampered pixels in mask ($0.0$ for authentic) |
| `validation_status` | str | `VALID`, `UNREADABLE`, `DIMENSION_MISMATCH`, `MISSING_MASK`, `EMPTY_MASK` |
| `split` | str | Assigned partition: `train`, `val`, or `test` |
