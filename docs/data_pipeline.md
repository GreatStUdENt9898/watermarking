# Forensic Dataset Pipeline & Inspection Architecture

**Project:** Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization  
**Author:** Abhay Gupta (Reg No: 23BCI0101)  
**Date:** October 2026  

---

## 1. Pipeline Architecture & Workflow

The dataset discovery, inspection, and preparation pipeline is engineered to enforce scientific integrity across heterogeneous forensic benchmarks. It operates in 7 sequential phases:

```
+----------------------------------------------------------------------------------------------------+
|                                    DATASET PREPARATION PIPELINE                                    |
+--------------------------+--------------------------+-----------------------+----------------------+
| 1. Auto-Discovery        | 2. Forensic Sanitization | 3. Group Leakage Guard| 4. Manifest & Export |
| - Pattern matching       | - Readability verification| - Source-group cluster| - Manifest CSV       |
| - CoMoFoD, CASIA, MIML   | - Tamper mask fidelity   | - Disjoint splits     | - Statistical JSON   |
| - Recursive tree scan    | - Dimension alignment    | - 70/15/15 partitions | - Inspection overlays|
+--------------------------+--------------------------+-----------------------+----------------------+
```

### Key Architectural Principles
1. **Zero Fake Masks:** Missing ground-truth masks are strictly flagged as `MISSING_MASK` and excluded from supervised pixel-level training. They are never filled with artificial bounding boxes or all-zero arrays.
2. **Provenance-Based Authentic Virtual Masks:** Only verified, trustworthy authentic images (e.g. CASIA `Au/` or CoMoFoD `_O.png`) receive all-zero ground-truth masks ($0.0$). Unlabeled or ambiguous images are never defaulted to authentic.
3. **Source-Image Grouping:** Many datasets contain multiple manipulated variants or spliced pairs sharing donor/host images. Splitting by sample ID introduces extreme data leakage. Our pipeline partitions by `source_group_id`, ensuring no donor or host image spans across train and test sets.
4. **Synchronized Geometric Transformations:** Image resizing uses bilinear interpolation; binary mask resizing strictly uses nearest-neighbor interpolation to prevent edge-blurring and preserve discrete $\{0.0, 1.0\}$ ground-truth labels.
5. **Read-Only Raw Isolation:** Original dataset folders remain completely read-only; all generated artifacts, manifests, and inspection overlays are stored in isolated `data/processed/` and `data/visualizations/` directories.

---

## 2. Directory Structure

```
watermarking/
├── config/
│   └── dataset_config.yaml           <- Central configuration (paths, targets, thresholds)
├── data/
│   ├── raw/                          <- Read-only original datasets (CASIA, CoMoFoD, synthetic)
│   ├── processed/
│   │   ├── dataset_manifest.csv      <- Master manifest of all inspected samples
│   │   └── dataset_summary.json      <- JSON metrics report
│   └── visualizations/               <- Triple-panel forensic inspection plates
├── docs/
│   ├── datasets.md                   <- Kaggle slugs, licenses, and download instructions
│   └── data_pipeline.md              <- Pipeline design, validation rules, and usage guide
├── src/
│   └── data/
│       ├── discovery.py              <- DatasetDiscoverer (supports CoMoFoD, CASIA, MIML, generic)
│       ├── validators.py             <- ForensicDatasetValidator (checks 8 integrity failure modes)
│       ├── split.py                  <- LeakageFreeSplitter (group-aware disjoint splitting)
│       ├── manifest.py               <- ManifestManager (CSV creator, saver, loader, filtering)
│       ├── transforms.py             <- ForensicTransform (synchronized augmentation & PyTorch tensors)
│       ├── dataset.py                <- ForensicTamperDataset (PyTorch Dataset & DataLoader integration)
│       ├── visualization.py          <- ForensicVisualizer (triple-panel inspection overlays)
│       ├── summary.py                <- DatasetSummaryGenerator (distribution & coverage metrics)
│       └── sample_generator.py       <- ForensicSampleGenerator (synthetic verification suite)
├── tests/
│   ├── test_discovery.py             <- Validates parsing of CASIA and CoMoFoD structures
│   ├── test_validators.py            <- Validates rejection of corrupted/empty/mismatched samples
│   ├── test_split.py                 <- Proves disjoint source-group sets across splits
│   ├── test_transforms.py            <- Tests tensor shapes and nearest-neighbor mask values
│   └── test_manifest.py              <- Tests manifest serialization and DataLoader batching
└── run_data_pipeline.py              <- CLI entry point for discovery, validation, and manifest generation
```

---

## 3. Validation Rules & Rejection Taxonomy

Every discovered sample is evaluated against 8 validation rules:

| Status Code | Description | Disposition |
| :--- | :--- | :--- |
| `VALID` | Verified image and mask pair (or trusted authentic image). | Included in supervised train/val/test splits. |
| `UNREADABLE_IMAGE` | Corrupted image header or unreadable pixel array. | Quarantined in manifest; excluded from training. |
| `UNREADABLE_MASK` | Corrupted mask file. | Quarantined in manifest; excluded from training. |
| `MISSING_MASK` | Tampered image lacks ground-truth mask. | Excluded from supervised localization training. |
| `EMPTY_TAMPERED_MASK` | Tampered image has 0 tampered pixels in mask. | Quarantined in manifest; excluded from training. |
| `SUSPICIOUS_FULL_MASK` | Mask has > 99.9% tampered pixels (likely inverted). | Quarantined in manifest; flagged for manual review. |
| `DIMENSION_MISMATCH` | Image width/height does not match mask width/height. | Quarantined in manifest; excluded from training. |
| `DUPLICATE_IMAGE` | Identical SHA-256 byte digest already seen in dataset. | Quarantined to avoid artificial metric inflation. |
| `INCONSISTENT_ANNOTATION`| E.g. marked authentic but contains non-zero mask. | Quarantined in manifest. |

---

## 4. Execution & Usage Instructions

### 4.1 Running on Local Machine
```bash
# 1. Run unit test suite
python -m unittest discover -s tests -v

# 2. Run dataset pipeline (scans data/raw/ or generates smoke test if empty)
python run_data_pipeline.py --config config/dataset_config.yaml --visualize-samples 3

# 3. Scan a specific custom directory
python run_data_pipeline.py --data-dir "C:/path/to/custom_dataset"
```

### 4.2 Running in Kaggle / Colab Environment
When running inside a Kaggle notebook or Google Colab, override the raw directory path via command-line argument:
```bash
# In Kaggle Notebook:
python run_data_pipeline.py --data-dir "/kaggle/input/comofod/CoMoFoD_small_v2"

# In Google Colab:
python run_data_pipeline.py --data-dir "/content/drive/MyDrive/watermarking_datasets"
```

---

## 5. Integrating with PyTorch DataLoader

```python
from src.data.dataset import ForensicTamperDataset
from torch.utils.data import DataLoader

# 1. Load training split
train_dataset = ForensicTamperDataset(
    manifest="data/processed/dataset_manifest.csv",
    split="train",
    target_size=(256, 256),
    is_training=True,
)

# 2. Create DataLoader
train_loader = DataLoader(
    train_dataset,
    batch_size=8,
    shuffle=True,
    num_workers=2,
    pin_memory=True,
)

# 3. Iterate through batches
for images, masks, metadata in train_loader:
    # images: [B, 3, 256, 256] Normalized FloatTensor
    # masks:  [B, 1, 256, 256] Binary FloatTensor in {0.0, 1.0}
    pass
```
