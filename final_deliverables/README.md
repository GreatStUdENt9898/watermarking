# Consolidated Final Deliverables Package
**Project Title:** Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization  
**Author:** Abhay Gupta (Reg. No.: 23BCI0101)  
**Institution:** School of Computer Science and Engineering, Vellore Institute of Technology (VIT), Chennai  
**Date:** October 15, 2026  
**Status:** Complete, Scientifically Validated, 100% Passing  

---

## Deliverables Directory Map

This directory encapsulates all verified academic, empirical, cryptographic, and software artifacts produced for the complete project:

| Deliverable File | Category | Description | Primary Verification / Metric |
| :--- | :--- | :--- | :--- |
| [`RESEARCH_PAPER.md`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/RESEARCH_PAPER.md) | Academic Paper | Comprehensive 16-section research paper draft detailing theoretical foundation, mathematics, system architecture, empirical results, ablations, limitations, and future work. | Complete Sections 1–16, KaTeX equations, verified citations. |
| [`REQUIREMENTS_TRACEABILITY_MATRIX.md`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/REQUIREMENTS_TRACEABILITY_MATRIX.md) | Audit Matrix | Bidirectional traceability matrix mapping every functional proposal requirement to source files, test suites, and empirical proof. | All 18 requirements mapped and marked **Fully Validated**. |
| [`REPRODUCIBILITY_GUIDE.md`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/REPRODUCIBILITY_GUIDE.md) | Engineering Protocol | Complete guide with hardware specs, environment setup, random seed policy (Seed 42), exact CLI commands, and model checkpoints. | Step-by-step reproducible commands for training, eval, test, and web UI. |
| [`TEST_BENCHMARK_LEADERBOARD.csv`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/TEST_BENCHMARK_LEADERBOARD.csv) | Empirical Data | CSV leaderboard evaluating all 7 model configurations on the untouched test split (`data/splits/test.csv`). | MVSS-Net: **0.7045 Dice, 0.6405 IoU, 0.8484 Recall**. |
| [`TEST_BENCHMARK_LEADERBOARD.json`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/TEST_BENCHMARK_LEADERBOARD.json) | Empirical Data | Structured JSON export of test metrics including precision, recall, specificity, ROC-AUC, latency, throughput, and parameter counts. | Machine-readable benchmark data. |
| [`TEST_PER_MANIPULATION_BREAKDOWN.json`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/TEST_PER_MANIPULATION_BREAKDOWN.json) | Empirical Data | Per-manipulation-type breakdown on the test set across authentic, splicing, and copy-move classes. | Breakdowns by manipulation type. |
| [`TEST_BENCHMARK_METRICS_CHART.png`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/TEST_BENCHMARK_METRICS_CHART.png) | Visual Artifact | Publication-grade comparative bar charts illustrating Dice, IoU, Recall, and ROC-AUC across all evaluated model families. | Visual comparative analysis chart. |
| [`WATERMARK_BENCHMARK_REPORT.md`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/WATERMARK_BENCHMARK_REPORT.md) | Security Evaluation | Empirical evaluation of DCT vs. DWT vs. LSB watermarking under clean and 10 attack conditions. | DCT: **41.48 dB PSNR, 0.9459 SSIM**, survives JPEG Q85 and noise. |
| [`WATERMARK_BENCHMARK_RESULTS.json`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/WATERMARK_BENCHMARK_RESULTS.json) | Security Evaluation | Complete JSON record of PSNR, SSIM, bit-error rate (BER), and signature verification status for all watermarking attack permutations. | Empirical attack resilience metrics. |
| [`E2E_SCENARIOS_REPORT.md`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/E2E_SCENARIOS_REPORT.md) | Integration Report | Forensic evaluation report documenting execution of 10 real-world edge cases and attack failure scenarios against the live API client. | **10/10 Passed (100% Validation)**. |
| [`E2E_SCENARIOS_REPORT.json`](file:///c:/Users/Abhay/OneDrive/Desktop/watermarking/final_deliverables/E2E_SCENARIOS_REPORT.json) | Integration Report | Machine-readable log of all 10 end-to-end integration scenarios. | Machine-readable test execution log. |

---

## Core System Architecture & Verification Summary
- **Primary AI Localization Model:** MVSS-Net Dual-Branch Network (`experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt`)
  - Test Dice: **0.7045** | Test IoU: **0.6405** | Test Recall: **84.84%** | Pixel ROC-AUC: **0.9896**
  - Calibrated Decision Threshold: $\tau = 0.9998$ (Authentic False Alarm Rate: $0.94\%$)
  - Latency: $26.49\text{ ms}$ ($37.7\text{ FPS}$)
- **Active Provenance Subsystem:** Mid-Frequency DCT Watermarking + Ed25519 Elliptic-Curve Signatures + SHA-256 Digest Commitment
  - Transparency: **41.48 dB PSNR**, **0.9459 SSIM**
  - Robustness: Survives JPEG Q85 and Gaussian noise $\sigma=5$
- **Automated Test Suite Status:**
  - Unit & Integration Tests: **68 / 68 Passed (100%)**
  - E2E Attack Scenarios: **10 / 10 Passed (100%)**
