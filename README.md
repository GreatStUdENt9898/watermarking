# Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization

**Author / Researcher:** Abhay Gupta (Reg. No: 23BCI0101)  
**Institution:** School of Computer Science and Engineering (SCOPE), Vellore Institute of Technology (VIT)  
**Project Domain:** Digital Image Forensics, Cryptographic Watermarking & Neural Computer Vision  

---

## 1. Project Architecture & Overview

This system provides a unified, end-to-end defense and analysis framework against digital image manipulation (splicing, copy-move, and synthetic inpainting). It fuses **two complementary forensic paradigms**:

1. **Cryptographic Proactive Provenance (Frequency Watermarking):**
   - SHA-256 pixel content commitment.
   - Deterministic canonical payload packaging (UUID, author metadata, UTC timestamp, CRC32 error detection).
   - Ed25519 asymmetric cryptographic digital signing.
   - Invisible DCT mid-frequency coefficient modulation ($8\times 8$ blocks, dual diagonal pairs, majority voting).
   - Survives lossy re-encoding down to JPEG Quality 85 and additive sensor noise ($\sigma \le 5$) while maintaining $\text{PSNR} > 41.4$ dB and $\text{SSIM} > 0.945$.

2. **Reactive Forensic Investigation (AI Tamper Localization):**
   - Multi-model forensic segmentation registry (`mvss_net`, `unet`, `deeplabv3plus`, `resnet_fcn`, `transformer`).
   - Selected production model: **MVSS-Net Dual-Stream** with Bayar constrained convolutional residual stream and RGB semantic stream.
   - Trained with Tversky loss ($\alpha=0.3, \beta=0.7$) and calibrated decision threshold $\tau = 0.9998$, achieving peak copy-move Dice of **0.6906** with a false alarm rate below **0.8%** on clean images.

3. **Multi-Tiered Forensic Joint State Classifier:**
   - Evaluates cryptographic ground truth and neural predictions to resolve images into 6 mutually exclusive forensic outcomes.
   - **Strict Scientific Guardrails:** AI predictions never override cryptographic ground truth. An empty neural mask on an unsigned image yields an unprotected clean verdict (`UNWATERMARKED_CLEAN`), never genuine provenance (`VERIFIED_AUTHENTIC`).

```
+----------------------------------------------------------------------------------------+
|                                    SYSTEM WORKFLOW                                     |
+----------------------------------------------------------------------------------------+
 [Authentic Image]
         |
         v
 [SHA-256 Hashing] ---> [Ed25519 Signing] ---> [DCT 2-Bit Modulation]
                                                      |
                                                      v
                                        [Self-Authenticating Container]
                                                      |
                                                      v
                                        +----------------------------+
                                        |  Query / Suspect Container |
                                        +----------------------------+
                                             /                  \
                                            /                    \
                                           v                      v
                             [Watermark Extractor]       [AI Tamper Localizer]
                             [Ed25519 Verifier   ]       [MVSS-Net Dual-Stream]
                             [SHA-256 Match Check]       [Bayar Noise Stream  ]
                                           \                      /
                                            \                    /
                                             v                  v
                                        +----------------------------+
                                        |  Joint State Decision Gate |
                                        +----------------------------+
                                                      |
                    +---------------------------------+---------------------------------+
                    |                                 |                                 |
                    v                                 v                                 v
          [VERIFIED_AUTHENTIC]            [AUTHENTICATED_TAMPERED]          [FORGERY_UNAUTHENTICATED]
         Authentic Provenance &             Author Verified Genuine,          No Valid Author Signature,
         Untouched Pixel Canvas             Localized Tampering Mask          Neural Forensic Mask Flags Forgery
```

---

## 2. Prerequisites & Dependency Installation

### System Requirements
- **Operating System:** Windows 10/11, Linux, or macOS.
- **Python:** Python 3.10+ (tested on Python 3.14).
- **Compute:** CPU supported; CUDA-enabled GPU automatically utilized when available.

### Installation Steps
```bash
# 1. Clone repository and navigate to directory
git clone https://github.com/abhaygupta/watermarking.git
cd watermarking

# 2. Create and activate a Python virtual environment
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# 3. Install core dependencies
pip install -r requirements.txt
```

---

## 3. Directory Structure

```
watermarking/
├── authenticate.py             # CLI for signing, embedding, verification, and watermarking benchmarks
├── benchmark.py                # Comparative model benchmarking suite
├── evaluate.py                 # Evaluation CLI for trained checkpoints
├── inference.py                # Standalone inference script for pixel localization
├── serve.py                    # Web server launcher (FastAPI + Uvicorn)
├── requirements.txt            # Project dependencies
├── benchmark_results/          # Leaderboard tables, metric charts, checkpoint archives
│   ├── benchmark_leaderboard.json
│   ├── benchmark_metrics_chart.png
│   └── watermarking/
│       ├── WATERMARK_BENCHMARK_REPORT.md
│       └── watermark_benchmark_results.json
├── data/
│   ├── raw/synthetic_smoke/    # Verified synthetic smoke test images and ground-truth masks
│   ├── processed/              # Validated dataset manifest CSV
│   └── splits/                 # Leakage-free train, val, and test group splits
├── experiments/
│   └── checkpoints/
│       └── exp7_optimized_tversky_rot90_tau9998/   # Best trained MVSS-Net checkpoint
├── src/
│   ├── data/                   # Manifest parser, transforms, dataset loader, validators
│   ├── evaluation/             # Metric calculations (Dice, IoU, F1, specificity, error analysis)
│   ├── models/                 # Model registry, U-Net, DeepLabV3+, MVSS-Net, ResNet-FCN, TransForensics
│   ├── security/               # Cryptographic payload, Ed25519 crypto, DCT/DWT/LSB watermarking
│   └── web/                    # FastAPI backend, services, schemas, and responsive UI frontend
│       ├── api/                # Modular REST API routers
│       ├── services/           # Analysis, model, evaluation, and report services
│       └── static/             # Responsive single-page web application (HTML/CSS/JS)
└── tests/                      # Full test suite (68 unit & integration tests)
```

---

## 4. Web Application Launch & Usage

Start the complete web application using the launcher:

```bash
# Launch on default port 8000
python serve.py

# Launch on custom interface and port
python serve.py --host 0.0.0.0 --port 8000 --reload
```

### Accessing the Web Application
- **Interactive Forensic Dashboard:** [http://localhost:8000/](http://localhost:8000/)
- **Swagger / OpenAPI Documentation:** [http://localhost:8000/api/docs](http://localhost:8000/api/docs)
- **ReDoc Interactive Documentation:** [http://localhost:8000/api/redoc](http://localhost:8000/api/redoc)

---

## 5. REST API Documentation

| Method | Endpoint | Description | Request Payload | Response |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/analyze` | Full integrated forensic analysis | Form: `file`, `model_key`, `threshold`, optional `public_key_pem`, `reference_hash` | `FullAnalysisResponse` (JSON with preview, overlay, heatmap, mask, board data URLs, joint state) |
| `POST` | `/api/watermark/embed` | Sign image & embed invisible watermark | Form: `file`, `creator_id`, optional `private_key_pem` | `WatermarkEmbedResponse` (Base64 watermarked container, PSNR, SSIM) |
| `GET` | `/api/models` | List registered forensic architectures | Query: None | Array of `ModelInfoSchema` with checkpoint availability |
| `GET` | `/api/benchmarks/leaderboard` | Empirical model leaderboard | Query: None | `BenchmarkOverviewResponse` with val metrics & selection reason |
| `GET` | `/api/benchmarks/watermarking`| Watermark attack robustness report | Query: None | 10-attack stress testing matrix across DCT, DWT, LSB |
| `GET` | `/api/evaluation/metrics` | Research ground truth evaluation | Query: `split` (`val`, `test`) | `ResearchEvaluationResponse` with sample TP/FP/FN counts |
| `GET` | `/api/evaluation/export` | Download evaluation CSV | Query: `split` | Attachment: `forensic_evaluation_val.csv` |
| `POST` | `/api/reports/download` | Download formal analysis report | Body: `FullAnalysisResponse`, Query: `format` (`markdown`, `json`) | Attachment: `forensic_report_<ID>.md` or `.json` |
| `GET` | `/api/health` | Service health status | Query: None | `{"status": "healthy"}` |

---

## 6. Command-Line Interface (CLI) Workflows

### 1. Cryptographic Key Generation
```bash
python authenticate.py keygen --out-dir keys
```

### 2. Sign and Embed Watermark into Image
```bash
python authenticate.py sign-and-embed \
  --image data/raw/synthetic_smoke/images/auth_001.png \
  --private-key keys/private_key.pem \
  --creator-id "Abhay Gupta" \
  --out watermarked.png
```

### 3. Verify Container Authenticity
```bash
python authenticate.py verify \
  --image watermarked.png \
  --public-key keys/public_key.pem \
  --reference-hash <ORIGINAL_SHA256_HASH>
```

### 4. Full CLI Forensic Inspection with Diagnostic Board
```bash
python authenticate.py inspect \
  --image watermarked.png \
  --public-key keys/public_key.pem \
  --out inference_output/inspection_board.png
```

### 5. Watermarking Quality & Robustness Benchmark
```bash
python authenticate.py benchmark-watermark \
  --image data/raw/synthetic_smoke/images/auth_001.png \
  --out-dir benchmark_results/watermarking
```

### 6. Manual Test-Images Folder Workflow
Place suspect images into `test_images/` and execute multi-model or single-model forensic localization:
```bash
# Run all 6 registered forensic models on all images in test_images/
python inference.py --folder test_images --model all

# Run specific retrained model with calibrated threshold
python inference.py --folder test_images --model deeplab

# Inspect outputs (4-panel diagnostic boards, masks, heatmaps, overlays)
# Results, CSV summary, and JSON summary are generated in:
# inference_output/batch_summary.csv
# inference_output/batch_summary.json
```

---

## 7. Testing & Verification

The test suite covers dataset splitting, transforms, data validators, baseline architectures, advanced image forensics models, cryptographic signatures, watermarking, edge cases, and the web API.

```bash
# Run entire test suite (83 tests)
python -m unittest discover -s tests -v

# Run End-to-End Forensic Pipeline edge-case suite (15 scenarios)
python -m unittest tests/test_e2e_forensic_pipeline.py -v

# Run web backend API tests specifically (13 tests)
python -m unittest tests/test_web_backend.py -v

# Run cryptographic authentication & watermarking tests (11 tests)
python -m unittest tests/test_security_subsystem.py -v

# Run forensic models & registry tests (18 tests)
python -m unittest tests/test_benchmark_models.py tests/test_mvss_net.py tests/test_deeplab.py -v
```

**Test Suite Results:**
- **83 of 83 tests passing (100% OK, 0 failures, 0 errors).**
- Execution time: ~90 seconds.
- Full Audit & Repair Documentation: [MODEL_AUDIT_AND_REPAIR_REPORT.md](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/MODEL_AUDIT_AND_REPAIR_REPORT.md).

---

## 8. Known Limitations & Research Boundaries

1. **Severe Lossy Re-encoding:** JPEG compression below Quality 70 heavily attenuates mid-frequency transform coefficients, causing packet CRC32 verification to fail. In such scenarios, the system safely falls back to reactive AI localization.
2. **Geometric Resampling:** Rescaling or rotating an image without prior geometric re-alignment disrupts the $8\times 8$ block grid structure required for DCT decoding.
3. **Class Imbalance in Localization:** Splicing and copy-move manipulations represent small spatial fractions ($<5\%$ of total image area). The calibrated threshold ($\tau = 0.9998$) suppresses background false alarms but may require post-processing morphological smoothing on low-contrast boundaries.
4. **Offline Key Validation:** The system verifies digital signatures against user-supplied or locally trusted public keys; deployment in untrusted public environments requires a standard Public Key Infrastructure (PKI) or certificate authority chain.
