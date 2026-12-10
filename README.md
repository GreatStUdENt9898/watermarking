# Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization

**Author / Researcher:** Abhay Gupta (Reg. No: 23BCI0101)  
**Institution:** School of Computer Science and Engineering (SCOPE), Vellore Institute of Technology (VIT)  
**Project Domain:** Digital Image Forensics, Cryptographic Watermarking & Neural Computer Vision  

---

## 1. Project Architecture & Overview

This system provides an end-to-end forensic authentication and tamper localization framework for digital images (covering splicing, copy-move, and removal/inpainting). It integrates **two complementary forensic layers** through a six-state decision arbiter:

1. **Active Cryptographic Provenance (DCT Differential Margin Watermarking):**
   - Pre-embedding SHA-256 commitment over canonical RGB pixel bytes, serialized into a 65-byte provenance message (`mode || UUID || h_orig || timestamp || creator_hash || pubkey_fp`) and signed with Ed25519 (64-byte signature).
   - 137-byte (1,096-bit) authentication payload with 4-byte magic header and CRC-32 checksum, embedded via $8\times 8$ luminance DCT mid-frequency differential margin modulation ($\Delta = 18$) with capacity-dependent repetition ($R = 1\text{--}29$) and majority voting.
   - Across the audited 500-image benchmark (441 BSDS500 + 35 USC-SIPI + 24 Kodak), achieves mean **PSNR = 38.7791 ± 1.3960 dB**, **SSIM = 0.9648 ± 0.0163**, **99.8% (499/500)** clean payload recovery, and **79.4% (397/500)** exact recovery after JPEG Q85 recompression.
   - Canonical pixel-content integrity verification compares $\text{SHA-256}(I')$ against the post-embedding reference digest stored in `manifest.json` (assumed to be independently authenticated via a trusted external mechanism).

2. **Passive Forensic Investigation (AI-Based Tamper Localization):**
   - Multi-model segmentation registry (`mvss_net`, `rfb_net`, `deeplab`, `deeplabv3plus`, `resnet_fcn`, `unet`, `transformer`) trained with Focal Tversky loss ($\alpha=0.3, \beta=0.7, \gamma=0.75, \epsilon=1.0$) on a leakage-free 3,184-image curated benchmark (`2,228` train / `478` val / `478` test across CASIA v2.0, NIST NC2016, and Columbia Splicing).
   - **Highest Localization Accuracy:** **DeepLabV3** (`deeplab_retrained`, $\tau=0.9500$) achieves manipulated-only **Dice = 0.8363**, **IoU = 0.7186**, **Precision = 0.8460**, **Recall = 0.8267**, and **0.00%** image-level false alarm rate (FAR).
   - **Operational Accuracy–Latency Winner:** **MVSS-Net Dual-Stream** (`exp7_optimized_tversky_rot90_tau9998`, $\tau=0.9998$, 0.72M parameters) achieves manipulated-only **Dice = 0.6479**, **IoU = 0.4792**, **AUC-ROC = 0.9896**, and **0.84%** ($2/239$) image-level FAR at **26.34 ms (37.97 FPS)** standalone CPU inference (**71.34 ms** full evaluation pipeline).

3. **Six-State Forensic Decision Arbiter:**
   - Separates cryptographic provenance verification, canonical pixel-content integrity, and AI-based spatial tamper localization across 6 mutually exclusive diagnostic states (plus separate reporting of processing errors / abstentions).
   - **Strict Non-Conflation:** AI predictions never override cryptographic provenance, and a valid Ed25519 signature over degraded content does not certify pixel-content integrity. Across 500 stratified end-to-end trials, achieved **499/500 (99.8%)** correct decisions (1 abstention, 0 incorrect).

```
+----------------------------------------------------------------------------------------+
|                                    SYSTEM WORKFLOW                                     |
+----------------------------------------------------------------------------------------+
 [Original Cover I]
         |
         v
 [SHA-256(I) + Ed25519 Sign] ---> [137B Payload] ---> [DCT Differential Margin Embed]
                                                               |
                                                               v
                                              [Watermarked Container I_w] ---> [h_w = SHA-256(I_w)]
                                                               |                (manifest.json)
                                                               v
                                              +----------------------------+
                                              |  Query / Suspect Image I'  |
                                              +----------------------------+
                                                   /                  \
                                                  /                    \
                                                 v                      v
                             [DCT Blind Extractor & CRC-32]    [Passive AI Localizer]
                             [Ed25519 Signature Verifier  ]    [Threshold + Area Filter]
                             [Canonical SHA-256 vs h_w    ]    [r>=0.02 AND N>=15 px  ]
                                                 \                      /
                                                  \                    /
                                                   v                  v
                                              +----------------------------+
                                              | Six-State Decision Arbiter |
                                              +----------------------------+
```

---

## 2. Authoritative Research & Audit Documentation

| Artifact | Purpose | Location |
| :--- | :--- | :--- |
| **Final Research Manuscript (PDF)** | Proofed 51-page Elsevier `cas-sc-template` manuscript (Sections 1–10 + Appendix A) | [Research_Paper_Final/cas-sc-template.pdf](Research_Paper_Final/cas-sc-template.pdf) |
| **Final Dataset & Experimental Checklist** | Professor-audited, reconciled benchmark & dataset reporting checklist | [Team21_Dataset_Reporting_Checklist_Final.docx](Team21_Dataset_Reporting_Checklist_Final.docx) |
| **Reproducibility & Verification Audit** | Evidence-backed answers on hardware, software, hyperparameters, thresholds, manifest security, latency, and raw logs | [Team21_Reproducibility_Audit_Report.docx](Team21_Reproducibility_Audit_Report.docx) |
| **Verified Figure 3 (400 DPI)** | Audited 7-model localization comparison (`Dice`, `IoU`, `Recall`, `Precision`) | [Research_Paper_Final/Images/Figure3_Final_Verified_400dpi.png](Research_Paper_Final/Images/Figure3_Final_Verified_400dpi.png) |
| **Architecture & Technical Docs** | Watermark/crypto design, data pipeline, dataset specs, robustness, and requirements matrix | [docs/](docs/) |

---

## 3. Prerequisites & Dependency Installation

### System Requirements
- **Operating System:** Windows 10/11 or Linux (Ubuntu 22.04 LTS tested for training).
- **Python:** Python 3.10+ (models trained on PyTorch 2.1.2 + CUDA 12.1; watermarking & E2E audits executed on CPU).
- **Compute:** CPU supported for inference and watermarking; CUDA GPU recommended for training.

### Installation Steps
```bash
# 1. Clone repository and navigate to directory
git clone https://github.com/GreatStUdENt9898/watermarking.git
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

## 4. Directory Structure

```
watermarking/
├── README.md
├── Team21_Dataset_Reporting_Checklist_Final.docx   # Final audited reporting checklist
├── Team21_Reproducibility_Audit_Report.docx        # Hardware/software/logs audit report
├── authenticate.py             # CLI for signing, embedding, verification, and watermarking benchmarks
├── benchmark.py                # Model benchmarking suite
├── benchmark_checkpoint.py     # Checkpoint evaluation utilities
├── benchmark_test_set.py       # Untouched test-split evaluation script
├── evaluate.py                 # Evaluation CLI for trained checkpoints
├── evaluate_robustness.py      # Robustness stress-testing script
├── inference.py                # Standalone inference script for pixel localization
├── run_data_pipeline.py        # Dataset discovery, validation, and split generation
├── run_experiments.py          # Controlled training and ablation runner
├── serve.py                    # Web server launcher (FastAPI + Uvicorn)
├── test_e2e_scenarios.py       # End-to-end forensic integration tests
├── train.py                    # Model training CLI
├── requirements.txt            # Project dependencies
├── config/                     # Dataset & model YAML configurations
├── docs/                       # Architecture, dataset, robustness, and reproducibility guides
├── Research_Paper_Final/       # Canonical LaTeX manuscript PDF, BibTeX, verified figures & audit scripts
├── benchmark_results/          # Raw leaderboard logs, robustness results, visualizations & checkpoints
├── evaluation_results/         # Raw 500-image watermarking, 500-image E2E, and test-split logs
├── data/                       # Dataset manifests, group-aware splits, smoke/supplementary images
├── experiments/                # Trained checkpoints, training histories, thresholds & experiment logs
├── scripts/                    # Dataset curation, evaluation, and verification scripts
├── src/                        # Core source code (data, evaluation, models, security, training, web)
├── tests/                      # Unit & integration test suite (21 test modules)
└── test_images/                # Sample test images and masks for CLI batch inspection
```

---

## 5. Web Application Launch & Usage

Start the web application using the launcher:

```bash
# Launch on default port 8000
python serve.py

# Launch on custom interface and port
python serve.py --host 0.0.0.0 --port 8000 --reload
```

### Accessing the Web Application
- **Interactive Forensic Dashboard:** `http://localhost:8000/`
- **Swagger / OpenAPI Documentation:** `http://localhost:8000/api/docs`
- **ReDoc Interactive Documentation:** `http://localhost:8000/api/redoc`

---

## 6. REST API Endpoints

| Method | Endpoint | Description | Request Payload | Response |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/analyze` | Full integrated forensic analysis | Form: `file`, `model_key`, `threshold`, optional `public_key_pem`, `reference_hash` | `FullAnalysisResponse` |
| `POST` | `/api/watermark/embed` | Sign image & embed invisible watermark | Form: `file`, `creator_id`, optional `private_key_pem` | `WatermarkEmbedResponse` |
| `GET` | `/api/models` | List registered forensic architectures | Query: None | Array of `ModelInfoSchema` |
| `GET` | `/api/benchmarks/leaderboard` | Empirical model leaderboard | Query: None | `BenchmarkOverviewResponse` |
| `GET` | `/api/benchmarks/watermarking`| Watermark attack robustness report | Query: None | Attack stress testing summary |
| `GET` | `/api/evaluation/metrics` | Ground-truth evaluation metrics | Query: `split` (`val`, `test`) | `ResearchEvaluationResponse` |
| `GET` | `/api/evaluation/export` | Download evaluation CSV | Query: `split` | CSV attachment |
| `POST` | `/api/reports/download` | Download formal analysis report | Body: `FullAnalysisResponse`, Query: `format` (`markdown`, `json`) | Markdown / JSON attachment |
| `GET` | `/api/health` | Service health status | Query: None | `{"status": "healthy"}` |

---

## 7. Command-Line Interface (CLI) Workflows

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
  --reference-hash <POST_EMBEDDING_SHA256_HASH>
```

### 4. Full CLI Forensic Inspection with Diagnostic Board
```bash
python authenticate.py inspect \
  --image watermarked.png \
  --public-key keys/public_key.pem \
  --out inference_output/inspection_board.png
```

### 5. Manual Test-Images Folder Workflow
```bash
# Run all registered forensic models on test_images/
python inference.py --folder test_images --model all

# Run specific retrained model
python inference.py --folder test_images --model deeplab
```

---

## 8. Testing & Verification

The `tests/` directory includes `21` test modules covering dataset splitting, transforms, data validators, neural architectures, cryptographic signatures, watermarking, edge cases, and the web API:

```bash
# Run test suite (requires PyTorch, FastAPI/Starlette, and packages in requirements.txt)
python -m unittest discover -s tests -v

# Run End-to-End Forensic Pipeline suite
python -m unittest tests/test_e2e_forensic_pipeline.py -v

# Run cryptographic authentication & watermarking tests
python -m unittest tests/test_security_subsystem.py -v
```

---

## 9. Known Limitations & Research Boundaries

1. **Lossy Compression & Spatial Filtering:** JPEG compression at quality $\le 70$ produces $0/500$ exact payload recoveries, and $3\times 3$ Gaussian blur reduces recovery to $190/500$ ($38.0\%$). When payload recovery fails, the decision arbiter separates verification uncertainty from manipulation and relies on passive AI localization.
2. **Geometric Desynchronization:** Unregistered resizing or rotation beyond $5^\circ$ disrupts the $8\times 8$ DCT block grid required for blind extraction.
3. **External Reference Manifest Trust Assumption:** `manifest.json` stores the post-embedding SHA-256 digest (`h_w`) as an unsigned JSON companion file; canonical pixel-content integrity verification assumes `h_w` is obtained through an independently authenticated channel.
4. **Domain Shift Sensitivity:** Performance drops under out-of-distribution procedural manipulations ($N=20$ supplementary set), motivating independent external benchmark validation (e.g., IMD2020) in future work.
