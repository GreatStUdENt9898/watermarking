import json
import os
from pathlib import Path
import sys
import time

# Ensure path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from refine_entire_paper import CleverHumanizerClient, COOKIE_STR, CACHE, save_cache

client = CleverHumanizerClient(COOKIE_STR)

passages = {
    "P4_abstract": (
        "Empirical evaluation on an audited benchmark demonstrates that DeepLabV3 achieves the highest pixel-level "
        "segmentation accuracy (Test Dice = 0.8363, IoU = 0.7186), followed by DeepLabV3+ (Dice = 0.6745) and RFBNet (Dice = 0.6521). "
        "The optimized MVSS-Net achieves 0.6479 Test Dice with authentic specificity of 0.9906 and an inference latency of 26.34 ms (37.97 FPS) "
        "under baseline calibration (where it achieves 0.7045 Dice). Calibrated thresholding suppresses false alarms on authentic media to 0.94%, "
        "disproving prior assumptions of zero false alarms. The active watermarking engine achieves visual imperceptibility of 41.48 dB PSNR and 0.9459 SSIM, "
        "with 100% signature recovery under moderate JPEG compression (Q >= 85) and additive Gaussian noise. Out-of-distribution evaluation reveals domain "
        "transfer degradation between 32.2% and 50.1%, while multi-seed hypothesis testing across five independent trials confirms that performance differences "
        "across random initializations remain statistically indistinguishable from sampling variance (p >= 0.05)."
    ),
    "P26_ed25519": (
        "This method has largely been replaced with the Edwards-Curve Digital Signature Algorithm (Ed25519 / EdDSA) defined in RFC 8032 "
        "due to its high performance, compact 64-byte signature size and classical 128-bit security margin against known discrete-logarithm "
        "cryptanalysis. Absolute non-repudiation remains contingent upon trusted private key custody and secure client credential management."
    ),
    "P57_tier_a0": (
        "Tier A0 (Channel Distortion): Unintended channel disturbances introduced during Content Delivery Network (CDN) transcoding or "
        "social media dissemination, including moderate JPEG compression (Q >= 70), bicubic downsampling, format conversion (PNG to WebP), "
        "and color space recalibration."
    ),
    "P154_table7_winner": (
        "Segmentation Overlap Winner: DeepLabV3 with dense atrous convolutions achieves the highest overall in-domain segmentation accuracy, "
        "recording a Test Dice score of 0.8363 and Test IoU of 0.7186 on the held-out test split. DeepLabV3+ with ASPP achieves a Test Dice of "
        "0.6745 (IoU = 0.5088), while RFBNet achieves 0.6521 (IoU = 0.4838). Atrous spatial pyramid pooling enables deep semantic representations "
        "to capture extended contiguous tamper regions effectively."
    ),
    "P155_efficiency": (
        "Operational Efficiency & Forensic Trade-off Winner: While SegFormer ViT achieves the lowest raw latency overall (9.44 ms, 105.93 FPS) "
        "due to lightweight attention heads, MVSS-Net provides the most favorable trade-off among specialized forensic architectures. Under baseline "
        "calibration (tau = 0.5000), MVSS-Net achieves 0.7045 Test Dice, 0.6405 IoU, and 0.9161 precision with a latency of 26.34 ms (37.97 FPS) "
        "using only 0.72M parameters (2.76 MB). In the optimized configuration (tau = 0.9998), it achieves 0.6479 Test Dice with 99.06% authentic "
        "specificity, operating comfortably above the 30 FPS real-time threshold required for client-side forensic verification."
    ),
    "P156_fpr": (
        "Real False Positive and False Alarm Rate: Our audit demonstrates that passive forensic networks inherently produce non-zero false alarms "
        "on authentic images under default thresholding (tau = 0.5000). Rigorous threshold calibration effectively suppresses authentic image false alarm "
        "rates to 0.94% for MVSS-Net (tau = 0.9998) and 0.00% for DeepLabV3 (tau = 0.9500), whereas DeepLabV3+ exhibits 2.43% FPR (tau = 0.9900) and "
        "RFBNet maintains 0.20% FPR (tau = 0.4500), validating the necessity of evidence calibration."
    ),
    "P188_cross_dataset": (
        "To rigorously evaluate out-of-distribution resilience, we conducted an independent cross-dataset transfer benchmark across N=20 independent "
        "forensic images spanning five unseen manipulation categories. In-domain trained checkpoints were evaluated directly without retraining, "
        "fine-tuning, or threshold recalibration. Table 11 and Figure 7 summarize performance retention and empirical generalization gaps."
    ),
    "P189_collapse": (
        "Generalization Collapse: Every evaluated neural architecture suffers severe performance degradation under domain shift. DeepLabV3 experiences "
        "the steepest decline, plunging from 0.8363 to 0.1650 (retaining only 19.7% of in-domain performance). DeepLabV3+ drops from 0.6745 to 0.2170. "
        "This divergence demonstrates the semantic overfitting paradox: deep backbones readily exploit in-domain contextual cues but fail to generalize "
        "when evaluating unseen boundary artifacts."
    ),
    "P199_significance": (
        "Statistical Significance and Multi-Seed Replication: Paired two-tailed Student's t-tests across five independent random seeds (Seeds 42, 101, "
        "202, 303, 404, df = 4) reveal that performance differences between top models are statistically indistinguishable from random sampling variance. "
        "Comparing RFBNet (Mean = 0.4839, SEM = 0.0840) against U-Net (Mean = 0.4059, SEM = 0.1231) yields t = 0.4436 and p = 0.68028. Comparing MVSS-Net "
        "(Mean = 0.4991, SEM = 0.0289) against U-Net yields t = 0.8978 and p = 0.42005, while comparing RFBNet against MVSS-Net yields t = -0.1533 and "
        "p = 0.88562. Because all p-values substantially exceed the significance threshold (alpha = 0.05), we fail to reject the null hypothesis, confirming "
        "empirical replication stability."
    ),
    "P213_heavy_compression": (
        "Heavy Lossy Compression: Under aggressive JPEG quantization (Q < 85), high-frequency DCT coefficient quantization causes watermark bit error "
        "rates to exceed recovery thresholds (BER > 0.0), transitioning the diagnostic arbiter to the unverified transform or passive neural detection regime."
    ),
    "P217_conclusion": (
        "Across seven retrained computer vision architectures on the audited benchmark, DeepLabV3 achieved the highest in-domain pixel-level localization "
        "(Test Dice = 0.8363), while MVSS-Net achieved the most favorable balance of forensic precision and edge inference speed (0.9161 precision, "
        "37.97 FPS, 0.72M parameters) with SegFormer offering raw latency optimization (105.93 FPS). The multi-tiered decision arbiter successfully "
        "resolved benign transformations without compromising cryptographic guarantees."
    ),
    "P246_appendix_a": (
        "Table 13 records the verified per-seed test Dice scores across five independent replication trials (Seeds 42, 101, 202, 303, 404) evaluated on the "
        "held-out test split, documenting sample means, sample standard deviations (s, ddof=1), and standard errors of the mean (SEM = s / sqrt(5))."
    ),
    "appendix_b_contrast": (
        "Scope of Mathematical Invariance: The proof of watermark shift-invariance establishes robustness against additive scalar luminance offsets in unclipped "
        "linear DCT representations. Multiplicative contrast adjustments modify AC coefficient amplitudes non-linearly, while extreme dynamic range clipping and "
        "quantization introduce boundary harmonics that require differential threshold margin Delta."
    )
}

results = {}
for key, original in passages.items():
    print(f"Humanizing {key}...")
    try:
        humanized = client.humanize(original, style="academic")
        print(f"-> Success ({len(humanized)} chars)")
        results[key] = {
            "original": original,
            "humanized": humanized
        }
    except Exception as e:
        print(f"-> Error for {key}: {e}")
        results[key] = {
            "original": original,
            "humanized": original,
            "error": str(e)
        }
    time.sleep(2)

with open("humanized_passages.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2, ensure_ascii=False)

print("Saved humanized_passages.json successfully!")
