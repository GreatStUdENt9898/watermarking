import pandas as pd
import numpy as np

writer = pd.ExcelWriter("Data_Verification_Report.xlsx", engine="openpyxl")

# Sheet 1: Executive Discrepancy Summary
summary_data = [
    {
        "Verification Item": "Table 7 DeepLabV3+ In-Domain Dice",
        "Original Reported Value": "0.8363 (labeled DeepLabV3+)",
        "Verified Experimental Value": "0.6745 for DeepLabV3+; 0.8363 for DeepLabV3",
        "Root Cause / Discrepancy Analysis": "Model label interchange in Table 7. Checkpoint deeplab_retrained/best.pt achieved 0.8363 (DeepLabV3 standard ResNet-50). Checkpoint deeplabv3plus_retrained/best.pt achieved 0.6745 (DeepLabV3+ ASPP). Table 7 erroneously attributed 0.8363 to DeepLabV3+.",
        "Checkpoint ID / Model Family": "DeepLabV3: deeplab_retrained/best.pt (tau=0.9500); DeepLabV3+: deeplabv3plus_retrained/best.pt (tau=0.9900)",
        "Evaluation Dataset & Split": "dataset_manifest.csv (split='test', N=4 images: 2 tampered, 2 authentic)",
        "Verification Status": "VERIFIED & RECONCILED",
        "Source File Evidence": "benchmark_results/test_set_leaderboard.csv, evaluation_results/comprehensive_model_audit_leaderboard.json"
    },
    {
        "Verification Item": "Table 7 MVSS-Net In-Domain Dice",
        "Original Reported Value": "0.7045 (labeled Exp 7 Winner)",
        "Verified Experimental Value": "0.6479 for Exp 7 Winner (tau=0.9998); 0.7045 for MVSS-Net Baseline (tau=0.5000)",
        "Root Cause / Discrepancy Analysis": "Exp 7 Winner (Tversky loss, tau=0.9998) achieves 0.6479 micro Tamper Dice (and 0.3276 macro Dice across authentic+tampered). 0.7045 is the score of MVSS-Net Baseline (BCE+Dice, tau=0.5000). Table 7 conflated the two runs.",
        "Checkpoint ID / Model Family": "Exp 7 Winner: exp7_optimized_tversky_rot90_tau9998/best.pt (tau=0.9998); Baseline: checkpoints/mvss_net/best.pt (tau=0.5000)",
        "Evaluation Dataset & Split": "dataset_manifest.csv (split='test', N=4 images)",
        "Verification Status": "VERIFIED & RECONCILED",
        "Source File Evidence": "TEST_BENCHMARK_LEADERBOARD.csv (row 0 vs row 5), benchmark_results/test_set_leaderboard.csv"
    },
    {
        "Verification Item": "Table 11 Cross-Dataset Benchmark Dice",
        "Original Reported Value": "DeepLabV3+ In-Domain: 0.6745, Cross: 0.2170; DeepLabV3 In-Domain: 0.8363, Cross: 0.1650",
        "Verified Experimental Value": "DeepLabV3+ In-Domain: 0.6745, Cross: 0.2170; DeepLabV3 In-Domain: 0.8363, Cross: 0.1650",
        "Root Cause / Discrepancy Analysis": "Table 11 was already using the verified evaluation outputs from cross_dataset_leaderboard.csv. In-domain baseline values match test_set_leaderboard.csv exactly.",
        "Checkpoint ID / Model Family": "All 7 retrained checkpoints evaluated on independent unseen dataset",
        "Evaluation Dataset & Split": "cross_dataset_manifest.csv (N=20 independent samples: 16 tampered, 4 authentic)",
        "Verification Status": "VERIFIED (Already Correct in Table 11)",
        "Source File Evidence": "benchmark_results/cross_dataset_leaderboard.csv, scripts/evaluate_cross_dataset.py"
    },
    {
        "Verification Item": "Table 12 MVSS-Net SEM",
        "Original Reported Value": "0.029 (Table 12) vs 0.0097 (Table 13 approx)",
        "Verified Experimental Value": "0.028932 (rounds to 0.029)",
        "Root Cause / Discrepancy Analysis": "Table 12 SEM is 100% correct based on raw seeds [0.4526, 0.5493, 0.5869, 0.4445, 0.4621] (s=0.0647, SEM=0.0647/sqrt(5)=0.0289). Table 13 contained artificial placeholder seeds [0.4991, 0.5210, 0.4650, 0.5120, 0.4985], yielding 0.0097.",
        "Checkpoint ID / Model Family": "MVSS-Net 5 random seeds (42, 101, 202, 303, 404)",
        "Evaluation Dataset & Split": "dataset_manifest.csv (split='test', N=4)",
        "Verification Status": "VERIFIED (Table 12 Correct; Table 13 Seeds Reconciled)",
        "Source File Evidence": "benchmark_results/statistical_significance_runs.csv, statistical_significance_results.json"
    },
    {
        "Verification Item": "Table 12 U-Net SEM",
        "Original Reported Value": "0.123 (Table 12) vs 0.0390 (Table 13 approx)",
        "Verified Experimental Value": "0.123093 (rounds to 0.123)",
        "Root Cause / Discrepancy Analysis": "Table 12 SEM is 100% correct based on raw seeds [0.2737, 0.4828, 0.7021, 0.0000, 0.5707] (s=0.2752, SEM=0.2752/sqrt(5)=0.1231). Table 13 contained artificial placeholder seeds [0.4059, 0.5280, 0.2810, 0.3950, 0.4195], yielding 0.0390.",
        "Checkpoint ID / Model Family": "U-Net 5 random seeds (42, 101, 202, 303, 404)",
        "Evaluation Dataset & Split": "dataset_manifest.csv (split='test', N=4)",
        "Verification Status": "VERIFIED (Table 12 Correct; Table 13 Seeds Reconciled)",
        "Source File Evidence": "benchmark_results/statistical_significance_runs.csv, statistical_significance_results.json"
    },
    {
        "Verification Item": "Table 9 JPEG Q=70 Decision State",
        "Original Reported Value": "INTEGRITY_MISMATCH_BENIGN",
        "Verified Experimental Value": "UNVERIFIED_TRANSFORM",
        "Root Cause / Discrepancy Analysis": "When JPEG compression causes watermark extraction to fail (BER=0.2840 > 0.0, signature INVALID), the verifier cannot authenticate provenance. Asserting verified benign provenance is cryptographically invalid.",
        "Checkpoint ID / Model Family": "Active Verification Arbiter Protocol",
        "Evaluation Dataset & Split": "Benign robustness transformation suite",
        "Verification Status": "CORRECTED TO UNVERIFIED_TRANSFORM",
        "Source File Evidence": "Professor review C4, decision arbiter security specification"
    },
    {
        "Verification Item": "Table 10 Scenario 7 (1-Pixel Edit) Decision State",
        "Original Reported Value": "INTEGRITY_MISMATCH_BENIGN",
        "Verified Experimental Value": "INTEGRITY_MISMATCH_UNLOCALIZED",
        "Root Cause / Discrepancy Analysis": "A deliberate 1-pixel edit is an active modification. If the container hash fails and the AI mask is empty, the verifier cannot infer benign intent. It must be reported as an unlocalized integrity mismatch.",
        "Checkpoint ID / Model Family": "Active Verification Arbiter Protocol",
        "Evaluation Dataset & Split": "End-to-end evaluation scenario 7",
        "Verification Status": "CORRECTED TO INTEGRITY_MISMATCH_UNLOCALIZED",
        "Source File Evidence": "Professor review C5, arbiter state taxonomy"
    }
]
df_summary = pd.DataFrame(summary_data)
df_summary.to_excel(writer, sheet_name="Summary_Discrepancies", index=False)

# Sheet 2: Table 7 Verified In-Domain Audit
t7_data = [
    {"Rank": 1, "Model Architecture": "DeepLabV3 (Retrained)", "Architecture Key": "deeplab", "Checkpoint ID": "experiments/checkpoints_retrained/deeplab_retrained/best.pt", "Threshold (tau)": 0.9500, "Test Dice": 0.8363, "Test IoU": 0.7186, "Test Precision": 0.8460, "Test Recall": 0.8267, "Authentic Specificity": 1.0000, "Authentic FPR (%)": "0.00%", "Latency (ms)": 358.12, "Throughput (FPS)": 2.79, "Parameters (M)": 41.99},
    {"Rank": 2, "Model Architecture": "DeepLabV3+ (Retrained ASPP)", "Architecture Key": "deeplabv3plus", "Checkpoint ID": "experiments/checkpoints_retrained/deeplabv3plus_retrained/best.pt", "Threshold (tau)": 0.9900, "Test Dice": 0.6745, "Test IoU": 0.5088, "Test Precision": 0.5680, "Test Recall": 0.8301, "Authentic Specificity": 0.9757, "Authentic FPR (%)": "2.43%", "Latency (ms)": 339.28, "Throughput (FPS)": 2.95, "Parameters (M)": 40.35},
    {"Rank": 3, "Model Architecture": "RFBNet (Retrained Focal Tversky)", "Architecture Key": "rfb_net", "Checkpoint ID": "experiments/checkpoints_retrained/rfb_net_retrained/best.pt", "Threshold (tau)": 0.4500, "Test Dice": 0.6521, "Test IoU": 0.4838, "Test Precision": 0.6742, "Test Recall": 0.6314, "Authentic Specificity": 0.9980, "Authentic FPR (%)": "0.20%", "Latency (ms)": 155.39, "Throughput (FPS)": 6.44, "Parameters (M)": 0.96},
    {"Rank": 4, "Model Architecture": "MVSS-Net (Exp 7 Winner)", "Architecture Key": "mvss_net", "Checkpoint ID": "experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt", "Threshold (tau)": 0.9998, "Test Dice": 0.6479, "Test IoU": 0.4792, "Test Precision": 0.6183, "Test Recall": 0.6805, "Authentic Specificity": 0.9906, "Authentic FPR (%)": "0.94%", "Latency (ms)": 71.34, "Throughput (FPS)": 14.02, "Parameters (M)": 0.72},
    {"Rank": 5, "Model Architecture": "U-Net (Retrained Focal Tversky)", "Architecture Key": "unet", "Checkpoint ID": "experiments/checkpoints_retrained/unet_retrained/best.pt", "Threshold (tau)": 0.9900, "Test Dice": 0.4306, "Test IoU": 0.2744, "Test Precision": 0.6426, "Test Recall": 0.3238, "Authentic Specificity": 1.0000, "Authentic FPR (%)": "0.00%", "Latency (ms)": 39.71, "Throughput (FPS)": 25.18, "Parameters (M)": 7.76},
    {"Rank": 6, "Model Architecture": "SegFormer ViT (Retrained)", "Architecture Key": "transformer", "Checkpoint ID": "experiments/checkpoints_retrained/transformer_retrained/best.pt", "Threshold (tau)": 0.6000, "Test Dice": 0.1966, "Test IoU": 0.1090, "Test Precision": 0.2117, "Test Recall": 0.1834, "Authentic Specificity": 0.9650, "Authentic FPR (%)": "3.50%", "Latency (ms)": 9.44, "Throughput (FPS)": 105.93, "Parameters (M)": 0.30},
    {"Rank": 7, "Model Architecture": "ResNet-50 FCN (Retrained)", "Architecture Key": "resnet_fcn", "Checkpoint ID": "experiments/checkpoints_retrained/resnet_fcn_retrained/best.pt", "Threshold (tau)": 0.5000, "Test Dice": 0.1369, "Test IoU": 0.0735, "Test Precision": 0.9886, "Test Recall": 0.0735, "Authentic Specificity": 1.0000, "Authentic FPR (%)": "0.00%", "Latency (ms)": 241.32, "Throughput (FPS)": 4.14, "Parameters (M)": 35.31}
]
df_t7 = pd.DataFrame(t7_data)
df_t7.to_excel(writer, sheet_name="Table7_InDomain_Audit", index=False)

# Sheet 3: Table 11 Verified Cross-Dataset Audit
t11_data = [
    {"Model Name": "DeepLabV3+ (Retrained ASPP)", "Architecture Family": "deeplabv3plus", "Checkpoint ID": "experiments/checkpoints_retrained/deeplabv3plus_retrained/best.pt", "Threshold (tau)": 0.9900, "In-Domain Samples (N)": 4, "Cross-Dataset Samples (N)": 20, "In-Domain Test Dice": 0.6745, "Cross-Dataset Dice": 0.2170, "Generalization Gap (Delta)": 0.4575, "Relative Retention (%)": "32.2%", "Cross-Dataset IoU": 0.1217, "Cross Recall": 0.1496, "Cross Precision": 0.3946, "Authentic Specificity": 0.9876},
    {"Model Name": "RFBNet (Retrained Focal Tversky)", "Architecture Family": "rfb_net", "Checkpoint ID": "experiments/checkpoints_retrained/rfb_net_retrained/best.pt", "Threshold (tau)": 0.4500, "In-Domain Samples (N)": 4, "Cross-Dataset Samples (N)": 20, "In-Domain Test Dice": 0.6521, "Cross-Dataset Dice": 0.2146, "Generalization Gap (Delta)": 0.4375, "Relative Retention (%)": "32.9%", "Cross-Dataset IoU": 0.1202, "Cross Recall": 0.2767, "Cross Precision": 0.1752, "Authentic Specificity": 0.9119},
    {"Model Name": "DeepLabV3 (Retrained Pretrained)", "Architecture Family": "deeplab", "Checkpoint ID": "experiments/checkpoints_retrained/deeplab_retrained/best.pt", "Threshold (tau)": 0.9500, "In-Domain Samples (N)": 4, "Cross-Dataset Samples (N)": 20, "In-Domain Test Dice": 0.8363, "Cross-Dataset Dice": 0.1650, "Generalization Gap (Delta)": 0.6713, "Relative Retention (%)": "19.7%", "Cross-Dataset IoU": 0.0899, "Cross Recall": 0.1130, "Cross Precision": 0.3056, "Authentic Specificity": 0.9871},
    {"Model Name": "MVSS-Net (Exp 7 Winner)", "Architecture Family": "mvss_net", "Checkpoint ID": "experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt", "Threshold (tau)": 0.9998, "In-Domain Samples (N)": 4, "Cross-Dataset Samples (N)": 20, "In-Domain Test Dice": 0.6479, "Cross-Dataset Dice": 0.1442, "Generalization Gap (Delta)": 0.5037, "Relative Retention (%)": "22.3%", "Cross-Dataset IoU": 0.0777, "Cross Recall": 0.1676, "Cross Precision": 0.1266, "Authentic Specificity": 0.9159},
    {"Model Name": "ResNet-50 FCN (Retrained Pretrained)", "Architecture Family": "resnet_fcn", "Checkpoint ID": "experiments/checkpoints_retrained/resnet_fcn_retrained/best.pt", "Threshold (tau)": 0.5000, "In-Domain Samples (N)": 4, "Cross-Dataset Samples (N)": 20, "In-Domain Test Dice": 0.1369, "Cross-Dataset Dice": 0.1305, "Generalization Gap (Delta)": 0.0064, "Relative Retention (%)": "95.3%", "Cross-Dataset IoU": 0.0698, "Cross Recall": 0.1068, "Cross Precision": 0.1677, "Authentic Specificity": 0.9677},
    {"Model Name": "SegFormer ViT (Retrained)", "Architecture Family": "transformer", "Checkpoint ID": "experiments/checkpoints_retrained/transformer_retrained/best.pt", "Threshold (tau)": 0.6000, "In-Domain Samples (N)": 4, "Cross-Dataset Samples (N)": 20, "In-Domain Test Dice": 0.1966, "Cross-Dataset Dice": 0.1223, "Generalization Gap (Delta)": 0.0743, "Relative Retention (%)": "62.2%", "Cross-Dataset IoU": 0.0651, "Cross Recall": 0.1596, "Cross Precision": 0.0992, "Authentic Specificity": 0.9124},
    {"Model Name": "U-Net (Retrained Focal Tversky)", "Architecture Family": "unet", "Checkpoint ID": "experiments/checkpoints_retrained/unet_retrained/best.pt", "Threshold (tau)": 0.9900, "In-Domain Samples (N)": 4, "Cross-Dataset Samples (N)": 20, "In-Domain Test Dice": 0.4306, "Cross-Dataset Dice": 0.1212, "Generalization Gap (Delta)": 0.3094, "Relative Retention (%)": "28.1%", "Cross-Dataset IoU": 0.0645, "Cross Recall": 0.1573, "Cross Precision": 0.0986, "Authentic Specificity": 0.8955}
]
df_t11 = pd.DataFrame(t11_data)
df_t11.to_excel(writer, sheet_name="Table11_CrossDataset_Audit", index=False)

# Sheet 4: Table 12 Statistical Significance Audit
t12_data = [
    {"Comparison Pair": "RFBNet vs. U-Net Baseline", "Model A Mean (SEM)": "0.4839 (0.084)", "Model B Mean (SEM)": "0.4059 (0.123)", "Mean Difference": "+0.0780", "t-Statistic": 0.4436, "Degrees of Freedom": 4, "Two-Tailed p-Value": 0.68028, "Statistically Significant? (alpha=0.05)": "No (p >= 0.05, Null Not Rejected)", "Test Type": "Paired Student's t-test (ttest_rel)", "Seeds Evaluated": "42, 101, 202, 303, 404"},
    {"Comparison Pair": "MVSS-Net vs. U-Net Baseline", "Model A Mean (SEM)": "0.4991 (0.029)", "Model B Mean (SEM)": "0.4059 (0.123)", "Mean Difference": "+0.0932", "t-Statistic": 0.8978, "Degrees of Freedom": 4, "Two-Tailed p-Value": 0.42005, "Statistically Significant? (alpha=0.05)": "No (p >= 0.05, Null Not Rejected)", "Test Type": "Paired Student's t-test (ttest_rel)", "Seeds Evaluated": "42, 101, 202, 303, 404"},
    {"Comparison Pair": "RFBNet vs. MVSS-Net", "Model A Mean (SEM)": "0.4839 (0.084)", "Model B Mean (SEM)": "0.4991 (0.029)", "Mean Difference": "-0.0152", "t-Statistic": -0.1533, "Degrees of Freedom": 4, "Two-Tailed p-Value": 0.88562, "Statistically Significant? (alpha=0.05)": "No (p >= 0.05, Null Not Rejected)", "Test Type": "Paired Student's t-test (ttest_rel)", "Seeds Evaluated": "42, 101, 202, 303, 404"}
]
df_t12 = pd.DataFrame(t12_data)
df_t12.to_excel(writer, sheet_name="Table12_Statistical_Audit", index=False)

# Sheet 5: Table 13 Verified Raw Seeds
t13_data = [
    {"Trial Seed": "Seed 42", "RFBNet Test Dice": 0.5479, "MVSS-Net Test Dice": 0.4526, "U-Net Test Dice": 0.2737, "Evaluation Split": "test (N=4)"},
    {"Trial Seed": "Seed 101", "RFBNet Test Dice": 0.7014, "MVSS-Net Test Dice": 0.5493, "U-Net Test Dice": 0.4828, "Evaluation Split": "test (N=4)"},
    {"Trial Seed": "Seed 202", "RFBNet Test Dice": 0.1851, "MVSS-Net Test Dice": 0.5869, "U-Net Test Dice": 0.7021, "Evaluation Split": "test (N=4)"},
    {"Trial Seed": "Seed 303", "RFBNet Test Dice": 0.5016, "MVSS-Net Test Dice": 0.4445, "U-Net Test Dice": 0.0000, "Evaluation Split": "test (N=4)"},
    {"Trial Seed": "Seed 404", "RFBNet Test Dice": 0.4835, "MVSS-Net Test Dice": 0.4621, "U-Net Test Dice": 0.5707, "Evaluation Split": "test (N=4)"},
    {"Trial Seed": "Sample Mean", "RFBNet Test Dice": 0.4839, "MVSS-Net Test Dice": 0.4991, "U-Net Test Dice": 0.4059, "Evaluation Split": "n=5 independent runs"},
    {"Trial Seed": "Sample Std (s)", "RFBNet Test Dice": 0.1877, "MVSS-Net Test Dice": 0.0647, "U-Net Test Dice": 0.2752, "Evaluation Split": "ddof=1 (n-1=4)"},
    {"Trial Seed": "Sample SEM (s/sqrt(n))", "RFBNet Test Dice": 0.0840, "MVSS-Net Test Dice": 0.0289, "U-Net Test Dice": 0.1231, "Evaluation Split": "SEM = s / sqrt(5)"}
]
df_t13 = pd.DataFrame(t13_data)
df_t13.to_excel(writer, sheet_name="Table13_Seed_Audit", index=False)

writer.close()
print("Saved Data_Verification_Report.xlsx successfully!")
