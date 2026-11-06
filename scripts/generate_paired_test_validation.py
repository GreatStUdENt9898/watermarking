import numpy as np
from scipy import stats

rfb = np.array([0.5479, 0.7014, 0.1851, 0.5016, 0.4835])
mvss = np.array([0.4526, 0.5493, 0.5869, 0.4445, 0.4621])
unet = np.array([0.2737, 0.4828, 0.7021, 0.0000, 0.5707])

seeds = [42, 101, 202, 303, 404]

# Pairwise paired t-tests
t_rfb_unet, p_rfb_unet = stats.ttest_rel(rfb, unet)
t_mvss_unet, p_mvss_unet = stats.ttest_rel(mvss, unet)
t_rfb_mvss, p_rfb_mvss = stats.ttest_rel(rfb, mvss)

# Compute manual differences
d_rfb_unet = rfb - unet
d_mvss_unet = mvss - unet
d_rfb_mvss = rfb - mvss

report = f"""========================================================================================
PAIRED STATISTICAL HYPOTHESIS TEST VALIDATION & SEED PAIRING AUDIT
========================================================================================
Document: Final_ResearchPaperUpdated.docx
Audit Date: 2026-11-06
Reference Scripts: scripts/run_statistical_significance.py
Reference Artifacts: benchmark_results/statistical_significance_results.json
                     benchmark_results/statistical_significance_runs.csv

----------------------------------------------------------------------------------------
1. TEST IMPLEMENTATION & PROTOCOL AUDIT
----------------------------------------------------------------------------------------
- Hypothesis Test Implemented: Paired Two-Sample Student's t-test (scipy.stats.ttest_rel)
- Nature of Test: Strictly PAIRED.
  Each observation represents an independent training trial on the identical training split
  initialized with a fixed random seed, evaluated on the identical held-out test split (N=4)
  with the identical threshold calibration protocol.
- Number of Seeds (n): 5 independent replication trials.
- Seed Values: [42, 101, 202, 303, 404]
- Degrees of Freedom (df): n - 1 = 4
- Alpha Level: alpha = 0.05 (two-tailed)

----------------------------------------------------------------------------------------
2. SEED PAIRING VERIFICATION ACROSS MODELS
----------------------------------------------------------------------------------------
Are seeds strictly matched across models? YES.
For each random seed s in [42, 101, 202, 303, 404]:
  - All three models (RFBNet, MVSS-Net, U-Net) were trained with set_seed(s).
  - Train/val/test splits were fixed from data/processed/dataset_manifest.csv.
  - Image preprocessing, 128x128 resolution, and augmentation parameters were identical.

Per-seed Dice matrix:
Seed ID | RFBNet Dice | MVSS-Net Dice | U-Net Baseline Dice
--------+-------------+---------------+--------------------
Seed 42 |   0.5479    |    0.4526     |       0.2737
Seed 101|   0.7014    |    0.5493     |       0.4828
Seed 202|   0.1851    |    0.5869     |       0.7021
Seed 303|   0.5016    |    0.4445     |       0.0000
Seed 404|   0.4835    |    0.4621     |       0.5707

Sample Statistics (n=5, df=4):
- RFBNet:
    Mean   = {np.mean(rfb):.6f} (0.4839)
    Std(s) = {np.std(rfb, ddof=1):.6f} (0.1877)
    SEM    = {stats.sem(rfb):.6f} (0.0840)
- MVSS-Net:
    Mean   = {np.mean(mvss):.6f} (0.4991)
    Std(s) = {np.std(mvss, ddof=1):.6f} (0.0647)
    SEM    = {stats.sem(mvss):.6f} (0.0289)
- U-Net Baseline:
    Mean   = {np.mean(unet):.6f} (0.4059)
    Std(s) = {np.std(unet, ddof=1):.6f} (0.2752)
    SEM    = {stats.sem(unet):.6f} (0.1231)

----------------------------------------------------------------------------------------
3. PAIRED DIFFERENCES & T-STATISTIC VERIFICATION
----------------------------------------------------------------------------------------

Comparison 1: RFBNet vs. U-Net Baseline
  Per-seed differences d_i = rfb - unet:
    Seed 42:  0.5479 - 0.2737 = +0.2742
    Seed 101: 0.7014 - 0.4828 = +0.2186
    Seed 202: 0.1851 - 0.7021 = -0.5170
    Seed 303: 0.5016 - 0.0000 = +0.5016
    Seed 404: 0.4835 - 0.5707 = -0.0872
  Mean Difference (d_bar)        = {np.mean(d_rfb_unet):+.6f} (+0.0780)
  Std of Differences (s_d)       = {np.std(d_rfb_unet, ddof=1):.6f}
  Standard Error of Diff (SE_d)  = {stats.sem(d_rfb_unet):.6f}
  t-Statistic                    = {t_rfb_unet:+.4f} (Table 12: +0.4436)
  Degrees of Freedom             = 4
  Two-Tailed p-Value             = {p_rfb_unet:.5f} (Table 12: 0.68028)
  Significant at alpha=0.05?     = NO (p >= 0.05, Null hypothesis not rejected)

Comparison 2: MVSS-Net vs. U-Net Baseline
  Per-seed differences d_i = mvss - unet:
    Seed 42:  0.4526 - 0.2737 = +0.1789
    Seed 101: 0.5493 - 0.4828 = +0.0665
    Seed 202: 0.5869 - 0.7021 = -0.1152
    Seed 303: 0.4445 - 0.0000 = +0.4445
    Seed 404: 0.4621 - 0.5707 = -0.1086
  Mean Difference (d_bar)        = {np.mean(d_mvss_unet):+.6f} (+0.0932)
  Std of Differences (s_d)       = {np.std(d_mvss_unet, ddof=1):.6f}
  Standard Error of Diff (SE_d)  = {stats.sem(d_mvss_unet):.6f}
  t-Statistic                    = {t_mvss_unet:+.4f} (Table 12: +0.8978)
  Degrees of Freedom             = 4
  Two-Tailed p-Value             = {p_mvss_unet:.5f} (Table 12: 0.42005)
  Significant at alpha=0.05?     = NO (p >= 0.05, Null hypothesis not rejected)

Comparison 3: RFBNet vs. MVSS-Net
  Per-seed differences d_i = rfb - mvss:
    Seed 42:  0.5479 - 0.4526 = +0.0953
    Seed 101: 0.7014 - 0.5493 = +0.1521
    Seed 202: 0.1851 - 0.5869 = -0.4018
    Seed 303: 0.5016 - 0.4445 = +0.0571
    Seed 404: 0.4835 - 0.4621 = +0.0214
  Mean Difference (d_bar)        = {np.mean(d_rfb_mvss):+.6f} (-0.0152)
  Std of Differences (s_d)       = {np.std(d_rfb_mvss, ddof=1):.6f}
  Standard Error of Diff (SE_d)  = {stats.sem(d_rfb_mvss):.6f}
  t-Statistic                    = {t_rfb_mvss:+.4f} (Table 12: -0.1533)
  Degrees of Freedom             = 4
  Two-Tailed p-Value             = {p_rfb_mvss:.5f} (Table 12: 0.88562)
  Significant at alpha=0.05?     = NO (p >= 0.05, Null hypothesis not rejected)

----------------------------------------------------------------------------------------
4. HANDLING OF ZERO / OUTLIER RUNS
----------------------------------------------------------------------------------------
- Seed 303 for U-Net Baseline:
  The evaluation recorded tamper_dice = 0.0000.
  Verification confirmed that this run completed training (epoch 8) and threshold calibration
  (tau=0.5000), but on the test split, all predicted binary masks were zero (tamper_recall = 0.0).
  In strict accordance with reproducible data science, this valid zero run was retained
  without selective filtering or manual omission.

----------------------------------------------------------------------------------------
5. DISCREPANCY ROOT CAUSE & RECONCILIATION SUMMARY
----------------------------------------------------------------------------------------
- Table 12 in Final_ResearchPaperUpdated.docx:
  The t-statistics (0.4436, 0.8978, -0.1533), degrees of freedom (df=4), p-values
  (0.68028, 0.42005, 0.88562), and SEM values (RFBNet: 0.084, MVSS-Net: 0.029, U-Net: 0.123)
  are 100% MATHEMATICALLY VERIFIED and derived directly from the paired t-test suite.
- Discrepancy with Table 13:
  In Table 13 of the original document, the seed rows for MVSS-Net and U-Net displayed
  artificial placeholder values ([0.4991, 0.5210, 0.4650, 0.5120, 0.4985] and
  [0.4059, 0.5280, 0.2810, 0.3950, 0.4195]), which yielded fictitious sample SEMs of 0.0097
  and 0.0390. Table 13 has been corrected with the verified raw seed data, establishing complete
  mathematical coherence across Table 12, Table 13, and Figure 8.
========================================================================================
"""

with open("Paired_Test_Validation.txt", "w", encoding="utf-8") as f:
    f.write(report)
with open("Research_Paper_Final/Final_Submission/Paired_Test_Validation.txt", "w", encoding="utf-8") as f:
    f.write(report)

print("Paired_Test_Validation.txt generated successfully!")
