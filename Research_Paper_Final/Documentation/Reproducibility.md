# Empirical Reproducibility Guide & Experimental Protocols

This document details the exact protocols, environments, scripts, and artifact dependencies required to reproduce every quantitative table, statistical hypothesis test, and 400 DPI visualization presented in the manuscript.

## 1. System Environment & Dependencies
- **Operating System:** Windows 11 / Linux Ubuntu 22.04 LTS
- **Python Runtime:** Python 3.10+ (Verified on Python 3.14 / 3.10)
- **PyTorch Core:** PyTorch >= 2.0.0 (CUDA 11.8 / 12.1 or CPU)
- **Computer Vision:** OpenCV (`opencv-python`), Pillow (`PIL`), SciPy, scikit-image
- **Data Processing & Plotting:** NumPy, Pandas, Matplotlib, OpenPyXL
- **Cryptography:** Cryptography (`hazmat.primitives.asymmetric.ed25519`), Hashlib (SHA-256)

## 2. Directory Structure
```
Research_Paper_Final/
├── Final_Research_Paper.docx              # Publication manuscript
├── References.bib                         # JabRef-compliant bibliography
├── Reference_Verification_Log.xlsx        # Official publisher verification records
├── Professor_Compliance_Matrix.xlsx       # Row-by-row compliance matrix
├── Images/                                # 8 Publication figures (400 DPI PNG)
│   ├── Figure_01_Architecture.png
│   ├── Figure_02_Enrollment_Verification.png
│   ├── Figure_03_Model_Comparison.png
│   ├── Figure_04_Qualitative_Localization.png
│   ├── Figure_05_Computational_Efficiency.png
│   ├── Figure_06_Robustness_Analysis.png
│   ├── Figure_07_Cross_Dataset_Results.png
│   └── Figure_08_Statistical_Analysis.png
├── Scripts/
│   ├── generate_figures.py                # Generates all 8 figures at 400 DPI
│   ├── generate_tables.py                 # Exports all 12 tables in CSV and JSON
│   └── verify_figures.py                  # Validates figure resolution and DPI
├── Data/
│   ├── experiment_results/                # CSV and JSON empirical metrics
│   ├── dataset_manifests/                 # Audited 70/15/15 split CSV manifests
│   └── evaluation_logs/                   # Raw per-run logs
└── Documentation/
    ├── Reference_Verification.md          # Reference audit details
    ├── Reproducibility.md                 # Reproduction guide (this document)
    └── Paper_Change_Log.md                # Manuscript changelog
```

## 3. Step-by-Step Reproduction Instructions

### Step 3.1: Regenerate All Publication Tables
Execute the automated table extraction script to generate CSV and JSON records from raw benchmark runs:
```bash
python Research_Paper_Final/Scripts/generate_tables.py
```

### Step 3.2: Regenerate All 400 DPI Figures
Regenerate all 8 figures using Matplotlib and verify their dimensions:
```bash
python Research_Paper_Final/Scripts/generate_figures.py
python Research_Paper_Final/Scripts/verify_figures.py
```

### Step 3.3: Verify Reference Integrity
Validate that all 25 references resolve against CrossRef official DOIs:
```bash
python scripts/build_references_and_logs.py
```

### Step 3.4: Rebuild the Word Manuscript
Compile the complete manuscript document with native Word styling and embedded 400 DPI figures:
```bash
python scripts/build_final_research_paper_docx.py
```