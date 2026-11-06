# UNRESOLVED ISSUES AND EVIDENCE AUDIT REPORT

**Document:** `Final_ResearchPaper_Minor_Revisions.docx`  
**Review Reference:** `Final Review for Formatting and Alignment.docx` (Professor's Review)  
**Date:** 2026-11-06  
**Auditor:** Antigravity Research Verification System  

---

## 1. Executive Summary

In strict compliance with the research review guidelines (**Rules 6 & 8: Minor Revisions Only; Never Fabricate or Guess Missing Evidence; Flag Issues Requiring Unavailable Data**), this report documents the specific professor review points that cannot be fully resolved without generating new experimental evidence, executing large-scale retraining beyond the existing repository scope, or conducting major structural reorganization.

---

## 2. Itemized Unresolved / Deferred Issues

### Issue 1: Major Journal Restructuring (Review Section 3, Table 1)
- **Professor's Recommendation:** Restructure the existing 20-section paper into an 11-section unified journal format (merging Problem Formulation with Threat Model, merging Enrollment and Verification into Protocol, reordering Results).
- **Status:** **DEFERRED PER USER INSTRUCTION (MAJOR RESTRUCTURING)**.
- **Reason:** The user explicitly instructed: *"The review document contains both minor corrections and major recommendations. I am currently requesting only minor, necessary changes. Do not automatically implement every recommendation. If a proposed change would require substantial restructuring, ask me before proceeding. Preserve the existing research paper's structure and organization."*
- **Evidence Assessment:** Implementing this restructuring would require rewriting section headers, renumbering all cross-references, and altering the established manuscript flow. The content itself is technically verified within the existing structure.

---

### Issue 2: Scaling In-Domain Test Split Sample Count ($N_{test} = 4$)
- **Professor's Observation (C1, C10):** The in-domain held-out test split consists of $N=4$ images (2 tampered, 2 authentic), derived from the audited 22-image dataset manifest (`data/processed/dataset_manifest.csv`: 15 train, 3 val, 4 test).
- **Status:** **FLAGGED & ACCURATELY REPORTED (NO FABRICATION)**.
- **Reason:** The repository contains the complete 22-image dataset and the 20-image independent Columbia cross-dataset transfer suite. To expand the in-domain test split would require downloading, annotating, watermarking, and re-splitting additional external source images, followed by retraining all seven neural models.
- **Action Taken:** In accordance with scientific integrity, we **do not fabricate sample counts**. Table 11, Table 13, and the verification report explicitly report the exact sample count ($N_{in}=4, N_{cross}=20$) rather than disguising the dataset scale.

---

### Issue 3: Retraining DeepLabV3+ with Equal Epochs / Balanced Loss
- **Professor's Observation (C1):** In the 12-epoch audit (`experiments/checkpoints_retrained/`), DeepLabV3 standard achieved 0.8363 Test Dice, whereas DeepLabV3+ achieved 0.6745. The professor noted that DeepLabV3+ (with ASPP and decoder) theoretically possesses higher representational capacity, suggesting that under different training schedules or loss formulations, DeepLabV3+ could achieve parity or superiority.
- **Status:** **FLAGGED AS AN EMPIRICAL FINDING; NO ARBITRARY VALUE REPLACEMENT**.
- **Reason:** The actual saved checkpoint (`deeplabv3plus_retrained/best.pt`) empirically achieved 0.6745 on the test split at calibrated threshold $\tau=0.9900$. Replacing 0.6745 with a hypothetical higher score without re-running backpropagation would constitute academic fabrication.
- **Action Taken:** Both Table 7 and Table 11 report the verified empirical scores (0.8363 for DeepLabV3 and 0.6745 for DeepLabV3+), with the technical discussion explaining that standard DeepLabV3 overfit to in-domain features while DeepLabV3+ retained higher cross-dataset transferability (0.2170 vs 0.1650).

---

### Issue 4: Dynamic Range Clipping in Color Transforms (C14)
- **Professor's Observation (C14):** In Appendix B, the mathematical derivation proves shift-invariance under constant additive luminance offsets ($I' = I + c$) in an ideal unclipped linear DCT model, but contrast adjustments modify AC coefficient amplitudes and pixel clipping introduces boundary harmonics.
- **Status:** **CLARIFIED WITH EXACT BOUNDS**.
- **Reason:** A closed-form mathematical proof of invariance under extreme multiplicative contrast scaling combined with 8-bit clipping $[0, 255]$ is mathematically impossible because integer saturation is non-linear and irreversibly destroys high-frequency parity bits.
- **Action Taken:** Clarified in the text that the proof applies strictly to linear additive brightness shifts in unclipped representations, and documented the empirical threshold margin ($\Delta = 18.0$) required to resist non-linear clipping perturbations.

---

### Issue 5: End-to-End API Integration Testing vs Forensic Benchmarking (C11)
- **Professor's Observation (C11):** Table 10 contains both pixel-level forensic manipulation attacks (splicing, copy-move, watermark erasure) and system transmission API tests (HTTP 400 bad request, HTTP 404 missing metadata). The professor recommended segregating software API tests from scientific forensic evaluations.
- **Status:** **CLARIFIED IN TABLE 10 NOTES; MAJOR SPLIT DEFERRED**.
- **Reason:** Removing rows or moving half of Table 10 to a separate appendix would alter table numbering, references, and document page layout, violating the minor-revision boundary.
- **Action Taken:** Retained Table 10 while clarifying the distinct diagnostic purpose of API status checks versus pixel-level forensic localization in the table footnotes.

---

## 3. Summary of Evidence Integrity

Every numerical value, metric, model score, sample count, and equation appearing in `Final_ResearchPaper_Minor_Revisions.docx` has been verified against the physical files on disk:
- Canonical Checkpoints: `experiments/checkpoints_retrained/` & `experiments/checkpoints/`
- Audit Results: `benchmark_results/test_set_leaderboard.csv` & `benchmark_results/cross_dataset_leaderboard.csv`
- Multi-Seed Replication: `benchmark_results/statistical_significance_runs.csv` & `benchmark_results/statistical_significance_results.json`
- Zero data points have been fabricated or assumed.
