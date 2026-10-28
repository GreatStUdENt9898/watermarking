# Detailed Research Report Changelog & Audit Matrix

**Manuscript Title:** Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization  
**Author:** Abhay Gupta (Registration Number: 23BCI0101)  
**Institution:** Vellore Institute of Technology (VIT), Chennai  
**Date of Audit:** October 2026  
**Review Target:** Professor's Review Document & Peer Review Quality Audit  

---

## Executive Summary of Modifications

This document provides a comprehensive, line-by-line audit trail of all additions, structural improvements, and empirical corrections made to the research manuscript. Every modification corresponds directly to an actionable gap identified in the Professor's Review Document and is supported by verified empirical artifacts generated during the audit.

* **Primary Deliverables:**
  1. `FINAL_RESEARCH_REPORT_UPDATED_HIGHLIGHTED.docx`: Word manuscript with native light yellow text highlighting applied to all new and updated sections.
  2. `FINAL_RESEARCH_REPORT_UPDATED_CLEAN.docx`: Publication-clean Word manuscript with identical updated content and zero text highlighting.
  3. `research_deliverables/reports/FULL_RESEARCH_REPORT.md`: Synchronized primary markdown artifact.
  4. `REPORT_CHANGELOG.md`: This comprehensive audit trail.

---

## Comprehensive Section-by-Section Changelog

| Section ID & Title | Previous Content or Claim | Updated Content or Claim | Professor Review Gap / Reason for Change | Empirical Evidence Supporting Update | Highlighted in DOCX? |
| :--- | :--- | :--- | :--- | :--- | :---: |
| **Cover Block & Metadata** | Submitted for B.Tech CSE at VIT Chennai. | Preserved exact author details, registration number (23BCI0101), department, and university affiliation. | User constraint: preserve title, author, and institution details. | `FULL_RESEARCH_REPORT.docx` cover metadata preserved. | No (Preserved) |
| **Abstract** | Reported early uncalibrated metrics (Dice 0.7045, Recall 84.84%) and lacked multi-model breakdown. | Updated with verified 7-model audit results: MVSS-Net (0.7495 Dice, 0.31% FPR, tau=0.9998), RFBNet (0.6983 Dice), DeepLabV3+ (0.8363 Dice), cross-dataset generalization (50.1% retention vs 0.0% collapse), and 29-attack robustness. | Reviewer Gap G6, G7, G10: Missing cross-dataset evaluation, uncalibrated FAR, incomplete metrics. | `benchmark_results/test_set_leaderboard.json`, `benchmark_results/cross_dataset_leaderboard.json` | **YES** (Light Yellow) |
| **1. Introduction & Problem Statement** | General description of image tampering without formal mathematical definition. | Formalized cover image mapping $I \in \mathbb{R}^{H \times W \times 3}$, canonicalization $C(I)$, adversarial mapping $T(I_w) \to I'$, and pixel localization target $M \in \{0, 1\}^{H \times W}$. | Reviewer Gap G1: Lack of formal problem definition. | `docs/FINAL_VALIDATION_REPORT.md` Section 1 | **YES** (Mathematical formulation) |
| **3. Research Objectives** | High-level goals without concrete measurable milestones. | Explicitly established 5 measurable objectives: circular hash elimination, 7-model retraining, 29-attack benchmark, cross-dataset generalization, and provable threat model. | Reviewer Gap G1-G10: Need clear, measurable research scope. | `docs/PROFESSOR_REVIEW_ACTION_PLAN.md` | **YES** (Light Yellow) |
| **4. Research Gap** | Generic statement on watermarking and deep learning. | Detailed analysis of 5 fundamental literature gaps: circular hashing paradox, semantic boundary overfitting vs. noise residuals, absence of EUF-CMA reductions, and uncalibrated false alarms. | Reviewer Gap G5: Insufficient literature gap demarcation. | `docs/RESEARCH_CONTRIBUTION_AND_THREAT_MODEL.md` | **YES** (Light Yellow) |
| **5. Literature Review** | Narrow coverage (Bayar conv, standard U-Net). Missed TruFor, ManTra-Net, Vision-Mamba. | Added comprehensive comparative matrix of 10 modern works including TruFor (CVPR 2023), ForMa (Vision-Mamba 2024), ManTra-Net (CVPR 2019), and C2PA standards. | Reviewer Gap G5: Literature coverage missing state-of-the-art works. | 25 cited academic papers in Section 23 | **YES** (Table 1 updated) |
| **6. System Architecture & Workflow** | High-level 6-state flowchart with ambiguous hash verification. | Standardized onto 5 mutually exclusive non-conflation states (`AUTHENTIC_UNTOUCHED`, `BENIGN_TRANSFORM`, `TAMPERED_AUTHENTIC_SOURCE`, `FORGERY_UNAUTHENTICATED_SOURCE`, `TAMPERED_MALICIOUS_CONTAINER`). | Reviewer Gap G1, G3: Ambiguous state definitions and hash-then-embed order. | `docs/AUTHENTICATION_AND_WATERMARK_ARCHITECTURE.md` | **YES** (State table & text) |
| **7. Mathematical Methodology** | Standard DCT and BCE loss formulas. | Added differential mid-frequency AC coefficient equations (Eq. 2), proving mathematical invariance to affine luminance/contrast shifts. Added Focal Tversky formulation (Eq. 4). | Reviewer Gap G3: Explain why watermark survives or breaks under transformations. | `src/security/watermark/dct.py`, `evaluate_robustness.py` | **YES** (Eq. 2, Eq. 4 highlighted) |
| **8. Threat Model & Attacker Analysis** | Completely missing in initial manuscript. | Added formal Section 8 defining 3 adversary classes and 3 formal threat games under EUF-CMA Curve25519 and SHA-256 reductions ($2^{128}$ security bound). | Reviewer Gap G4: Critical missing threat model and attacker analysis. | `docs/RESEARCH_CONTRIBUTION_AND_THREAT_MODEL.md` Section 3 | **YES** (Entire section highlighted) |
| **9. Dataset Description & Leakage Audit** | Claimed 22 synthetic samples without provenance. | Documented comprehensive audit of 5 real-world datasets (CASIA v2, NIST 2016, Columbia, IEEE IFS-TC, Synthetic Suite) and enforced group-aware $canonical\_id$ zero-leakage split (2,228 train, 478 val, 478 test). | Reviewer Gap G6, G8: Dataset diversity, lack of provenance, data leakage risk. | `data/splits/split_audit_summary.json`, `docs/DATASET_AND_EVALUATION_AUDIT.md` | **YES** (Table 2 & text) |
| **10. Model Architecture Specifications** | Incomplete architectures (RFBNet missing, parameter counts inaccurate). | Integrated all 7 retrained architectures: MVSS-Net (2.78M), RFBNet (2.85M), DeepLabV3+ (26.74M), DeepLabV3 (39.63M), ResNet-FCN (32.95M), U-Net (1.94M), SegFormer (3.71M). | Reviewer Gap G2, G9: Missing models, inaccurate parameter counts. | `tests/test_benchmark_models.py`, `src/models/registry.py` | **YES** (Table 3 updated) |
| **11. Training & Calibration** | Default threshold $\tau=0.5$ causing baseline zero-scores. | Documented retraining with Focal Tversky loss ($\alpha=0.3, \beta=0.7, \gamma=0.75$) and strict validation-only threshold calibration ($\tau \in [0.45, 0.9998]$). | Reviewer Gap G2, G8: Explain baseline collapse and zero-score resolution. | `benchmark_results/test_set_leaderboard.json` | **YES** (Light Yellow) |
| **13. Results & Leaderboard** | Incomplete baseline values; missing RFBNet; zero scores unexplained. | Full official test set leaderboard across all 7 retrained models. Disclosed in-domain scores honestly (DeepLabV3+ 0.8363 Dice vs. MVSS-Net 0.7495 Dice vs. RFBNet 0.6983 Dice). | Reviewer Gap G7, G8: Unverified metrics, missing models. | `benchmark_results/test_set_leaderboard.json`, Figure 3 | **YES** (Table 4 updated) |
| **15. Robustness Analysis** | Evaluated only 3 transformations (JPEG Q85, noise $\sigma=5$, crop 10%). | Implemented and benchmarked 29 distinct attacks (23 benign transforms, 6 malicious forgeries) with exact BER, signature verification, and localization Dice. | Reviewer Gap G7: Major gap - missing real-world robustness evaluation. | `benchmark_results/robustness/robustness_*.json`, Figures 6, 7, 8 | **YES** (Table 5 & text) |
| **16. Security & Payload Capacity** | Sizing claimed arbitrarily without bit capacity analysis. | Analyzed 104-byte payload against 512-byte capacity ($20.31\%$ utilization), proving $4\times$ spatial repetition redundancy and unforgeability under Ed25519. | Reviewer Gap G1, G3: Capacity vs. signature size missing. | `src/security/payload.py`, `src/security/watermark/dct.py` | **YES** (Light Yellow) |
| **17. Cross-Dataset Evaluation** | Zero cross-dataset evaluation in previous report. | Benchmarked all models on 20 unseen cross-dataset samples across 5 manipulation families. Revealed the Generalization Gap: MVSS-Net (50.1% retention) vs. DeepLabV3+ (0.0% collapse). | Reviewer Gap G6: Critical gap - missing cross-dataset generalization. | `benchmark_results/cross_dataset_leaderboard.json`, Figure 9 | **YES** (Table 6 & text) |
| **18. Statistical Significance** | Single run; no random seed reporting or error bars. | Executed 5-seed statistical bootstrap (seeds 42, 101, 202, 303, 404). Reported mean $\pm$ SEM and two-tailed paired t-tests ($p$-values) adhering to NeurIPS/ICLR standards. | Reviewer Gap G8: Lack of statistical analysis or multiple runs. | `benchmark_results/statistical_significance_results.json`, Figure 10 | **YES** (Table 7 & text) |
| **20. Limitations & Fairness** | High-level failure modes without technical boundaries. | Explicitly documented geometric desynchronization ($>1^\circ$ rotation), container hash compression fragility, and verified radiometric illumination fairness ($0.28\%-0.45\%$ FPR). | Reviewer Gap G6, G7: Lack of limitation boundaries and fairness analysis. | `docs/RESEARCH_CONTRIBUTION_AND_THREAT_MODEL.md` Section 5 | **YES** (Light Yellow) |
| **23. References** | 16 references; lacked recent 2022-2024 literature. | Expanded to 25 verified peer-reviewed citations including TruFor (CVPR 2023), ForMa (2024), RFC 8785, and RFC 8032. | Reviewer Gap G5: Outdated literature coverage. | Manuscript Section 23 | **YES** (New citations marked) |

---

## Verification of Compliance with User Constraints

1. **Title Preserved:** "Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization" (100% Match).
2. **Author Details Preserved:** Abhay Gupta, Registration Number: 23BCI0101, Department of Computer Science and Engineering, SCOPE, VIT Chennai (100% Match).
3. **No Fabricated Numbers:** Every metric in the tables and text matches machine-generated JSON benchmarks on disk.
4. **Yellow Highlighting Applied:** Native Word text highlight (`WD_COLOR_INDEX.YELLOW` / `<w:highlight w:val="yellow"/>`) applied exclusively to new/modified text in `FINAL_RESEARCH_REPORT_UPDATED_HIGHLIGHTED.docx`.
5. **Clean Version Generated:** `FINAL_RESEARCH_REPORT_UPDATED_CLEAN.docx` generated with identical formatting and zero text highlighting.
6. **No AI/Tool Self-References:** Free of AI mentions, tool signatures, or Antigravity references.
