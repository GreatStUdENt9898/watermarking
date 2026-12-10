# System Reproducibility Guide & Experimental Protocol
**Project Title:** Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization  
**Author:** Abhay Gupta (Reg. No.: 23BCI0101)  
**Institution:** School of Computer Science and Engineering, Vellore Institute of Technology (VIT), Chennai  
**Date:** October 15, 2026  

> **Note (Audited Final Reference):** This document preserves the initial October 15 execution protocol (smoke split and initial baseline weights). For final audited hardware/software specifications, 3,184-image dataset splits (`2,228 / 478 / 478`), calibrated thresholds, and verified benchmark results, see [../Team21_Reproducibility_Audit_Report.docx](../Team21_Reproducibility_Audit_Report.docx) and [../Team21_Dataset_Reporting_Checklist_Final.docx](../Team21_Dataset_Reporting_Checklist_Final.docx).  

---

## 1. System Requirements & Hardware Specifications

### 1.1 Validated Runtime Environment
The experimental pipeline and evaluation suite have been validated on the following environment:
- **Operating System:** Microsoft Windows 11 Home / Pro (x86_64)
- **Python Version:** 3.14.0 (Compatible with Python $\ge 3.10$)
- **Core ML Framework:** PyTorch 2.14.1+cpu (CUDA compatible if NVIDIA GPU available)
- **Computer Vision:** OpenCV (`opencv-python`) 4.10.0+ / Pillow 10.4.0+
- **Cryptographic Library:** `cryptography` $\ge 42.0.0$ (Ed25519 & SHA-256)
- **Web Application Stack:** FastAPI 0.115.0+, Uvicorn 0.32.0+, Starlette 0.41.0+, Pydantic v2
- **Hardware Minimum:**
  - CPU: Quad-core Intel Core i5 / AMD Ryzen 5 or higher
  - RAM: 8 GB minimum (16 GB recommended)
  - Disk Space: 2 GB free disk space for weights, datasets, and experiment logs

---

## 2. Environment Installation

To establish a fresh isolated environment:

```powershell
# 1. Create a virtual environment
python -m venv venv

# 2. Activate the virtual environment
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# Linux / macOS:
# source venv/bin/activate

# 3. Upgrade pip, wheel, and setuptools
python -m pip install --upgrade pip setuptools wheel

# 4. Install project dependencies
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install opencv-python pillow cryptography fastapi uvicorn pydantic pydantic-settings python-multipart matplotlib httpx jinja2
```

---

## 3. Determinism & Random Seed Policy

All experiments, dataset splits, transformations, and weight initializations adhere to a deterministic random seed policy using **Fixed Seed 42**:
- Python runtime `random.seed(42)`
- NumPy RNG `np.random.seed(42)`
- PyTorch CPU RNG `torch.manual_seed(42)`
- PyTorch CUDA RNG `torch.cuda.manual_seed_all(42)`
- Torch deterministic algorithms: `torch.backends.cudnn.deterministic = True`

This ensures that dataset partitioning and training initializations produce bit-exact reproducible metrics across identical hardware architectures.

---

## 4. End-to-End Execution Pipeline (Step-by-Step)

### Step 1: Dataset Validation & Leakage-Free Splitting
Validate all raw image-mask pairs in the manifest and partition into disjoint Train, Validation, and Test splits:

```powershell
# Execute group-aware splitter (train=70%, val=15%, test=15%)
python -c "from src.data.split import LeakageFreeSplitter; splitter = LeakageFreeSplitter('data/processed/dataset_manifest.csv'); splits = splitter.create_splits(); splitter.export_split_files('data/splits')"
```
*Expected Outputs:*
- `data/splits/train.csv` (15 samples)
- `data/splits/val.csv` (3 samples)
- `data/splits/test.csv` (4 samples)
- Verification check: $Train \cap Val \cap Test = \emptyset$.

---

### Step 2: Model Training from Scratch
Train any segmentation architecture from the model registry (`unet`, `deeplab`, `deeplabv3plus`, `resnet_fcn`, `mvss_net`, `transformer`):

```powershell
# Example: Train baseline U-Net for 20 epochs with BCE+Dice loss
python -m src.training.trainer --model unet --batch_size 4 --epochs 20 --lr 0.001 --loss bce_dice --output_dir experiments/checkpoints/manual_unet
```

---

### Step 3: Run Controlled Optimization Experiments
Execute the automated controlled experiment suite (Exp 1 through Exp 7):

```powershell
python -c "from src.training.experiments import ControlledExperimentManager; mgr = ControlledExperimentManager(); mgr.run_all()"
```
*Expected Artifacts:*
- `experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt`
- `experiments/results/controlled_experiments_report.csv`

---

### Step 4: Final Untouched Test-Set Benchmarking
Benchmark all viable model checkpoints on the isolated test partition (`data/splits/test.csv`) without threshold tuning or hyperparameter data leakage:

```powershell
python benchmark_test_set.py
```
*Generated Deliverables:*
- `evaluation_results/test_benchmark_leaderboard.csv`
- `evaluation_results/test_benchmark_leaderboard.json`
- `evaluation_results/test_per_sample_predictions.csv`
- `evaluation_results/test_per_manipulation_breakdown.json`
- `evaluation_results/test_benchmark_metrics_chart.png`

---

### Step 5: Independent Watermark Robustness Benchmark
Evaluate spatial LSB, frequency DWT, and mid-frequency DCT watermarking against 10 standard image processing attacks:

```powershell
python -c "from src.security.watermark.benchmark import WatermarkBenchmarkSuite; suite = WatermarkBenchmarkSuite(); df = suite.run_suite(); suite.save_results('evaluation_results')"
```
*Generated Deliverables:*
- `evaluation_results/watermark_benchmark_results.csv`
- `evaluation_results/watermark_benchmark_report.md`

---

### Step 6: Execute the Full Unit & Integration Test Suite
Run all 68 automated unit tests across the repository:

```powershell
python -m unittest discover -s tests -v
```
*Verification Check:* **Ran 68 tests ... OK (100% Pass Rate)**

---

### Step 7: Run End-to-End Forensic Attack Failure Scenarios
Verify the 10 real-world forensic verification and failure cases against the live API client:

```powershell
python test_e2e_scenarios.py
```
*Generated Deliverables:*
- `evaluation_results/E2E_TEST_REPORT.md` (All 10/10 passed)
- `evaluation_results/e2e_scenarios_report.json`

---

### Step 8: Launch the Live Web Dashboard
Start the production-ready FastAPI web server and UI dashboard:

```powershell
python serve.py
```
*Access Points:*
- Web Dashboard: `http://127.0.0.1:8088/`
- Interactive OpenAPI Docs: `http://127.0.0.1:8088/docs`
- Health Endpoint: `http://127.0.0.1:8088/api/health`

---

## 5. Summary of Checkpoints & Verified Weights

| Model Key | Architecture | Loss Function | Trained Weights Location | Checkpoint Size | Test F1 / Dice |
| :--- | :--- | :--- | :--- | :---: | :---: |
| `mvss_net` (Exp 7) | Dual-Branch MVSS-Net | Tversky Loss ($\beta=0.7$) | `experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt` | 13.9 MB | **0.7045** |
| `unet` | U-Net Baseline | BCE + Dice | `benchmark_results/checkpoints/unet_baseline/best.pt` | 5.2 MB | 0.5000 |
| `deeplab` | DeepLab Baseline | BCE + Dice | `benchmark_results/checkpoints/deeplab_baseline/best.pt` | 44.8 MB | 0.5000 |
| `deeplabv3plus` | DeepLabV3+ ASPP | BCE + Dice | `benchmark_results/checkpoints/deeplabv3plus_baseline/best.pt` | 45.1 MB | 0.5000 |
| `resnet_fcn` | ResNet-FCN | BCE + Dice | `benchmark_results/checkpoints/resnet_fcn_baseline/best.pt` | 44.7 MB | 0.5000 |
| `transformer` | SegFormer / MiT-B0 | BCE + Dice | `benchmark_results/checkpoints/transformer_baseline/best.pt` | 1.2 MB | 0.2977 |
