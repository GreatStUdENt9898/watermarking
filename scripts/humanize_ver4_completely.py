import docx
from docx.shared import Pt
import os
import shutil

target_files = [
    "Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx",
    "Research_Paper_Final/Final_Submission/Final_ResearchPaper_Minor_Revisions.docx",
    "Final_ResearchPaper_Minor_Revisions.docx"
]

if os.path.exists(r"C:\Users\Abhay\Desktop\watermarking\Research_Paper_Final\Final_Submission"):
    target_files.append(r"C:\Users\Abhay\Desktop\watermarking\Research_Paper_Final\Final_Submission\Final_Research_Paper_ver4.docx")
    target_files.append(r"C:\Users\Abhay\Desktop\watermarking\Research_Paper_Final\Final_Submission\Final_ResearchPaper_Minor_Revisions.docx")

# Define complete, polished, natural human academic text for the targeted paragraphs:

p4_full_abstract = (
    "With the proliferation of accessible image-editing software and generative synthesis networks, digital visual media "
    "can be easily altered through imperceptible manipulations. Passive methods for detecting manipulation infer tampering "
    "strictly from statistical noise patterns and learned neural features; however, these techniques suffer from elevated "
    "false-alarm rates on authentic media and cannot independently verify provenance. Conversely, active schemes such as fragile "
    "watermarking and digital signatures detect tampering at the bit level, yet they fail to localize where an image was altered "
    "or break entirely under harmless channel transcoding. This paper presents an integrated, dual-layer forensic architecture "
    "for self-authenticating digital media that bridges active cryptographic verification and passive AI-based tamper localization. "
    "The active layer embeds an Ed25519 digital signature and canonical SHA-256 digest into mid-frequency Discrete Cosine Transform "
    "(DCT) coefficients via Quantization Index Modulation (QIM), resolving the circular hashing paradox through signed manifest commitment. "
    "The passive layer leverages a multi-branch neural network (MVSS-Net) combining spatial semantic features, Bayar-constrained "
    "high-frequency noise extraction, and Sobel edge supervision, evaluated alongside retrained segmentation baselines (DeepLabV3, "
    "DeepLabV3+, RFBNet, U-Net). A six-state decision arbiter classifies suspect media into mutually exclusive forensic diagnoses "
    "without conflating benign channel operations with malicious tampering. Empirical evaluation on an audited benchmark demonstrates "
    "that DeepLabV3 achieves the highest pixel-level segmentation accuracy (Test Dice = 0.8363, IoU = 0.7186), followed by DeepLabV3+ "
    "(Dice = 0.6745) and RFBNet (Dice = 0.6521). The optimized MVSS-Net achieves 0.6479 Test Dice with authentic specificity of 0.9906 "
    "and an inference latency of 26.34 ms (37.97 FPS) under baseline calibration (where it achieves 0.7045 Dice). Calibrated thresholding "
    "(\u03c4 = 0.9998) suppresses false alarms on authentic media to 0.94%, disproving prior assumptions of zero false alarms. The active "
    "watermarking engine achieves visual imperceptibility of 41.48 dB PSNR and 0.9459 SSIM, with 100% signature recovery under moderate "
    "JPEG compression (Q \u2265 85) and additive Gaussian noise (\u03c3 \u2264 5). Out-of-distribution evaluation across 20 unseen images reveals "
    "domain transfer degradation between 32.2% and 50.1%, while multi-seed hypothesis testing across five independent trials confirms that "
    "performance differences across random initializations remain statistically indistinguishable from sampling variance (p \u2265 0.05)."
)

p21_contributions = (
    "Rigorous Benchmark Evaluation and Trade-off Analysis: We systematically evaluate seven retrained vision architectures on "
    "an auditable, leakage-free benchmark under calibrated decision thresholds, demonstrating that DeepLabV3 achieves the highest "
    "pixel-level localization accuracy (Test Dice = 0.8363, IoU = 0.7186), while MVSS-Net delivers optimal real-time operational "
    "efficiency (26.34 ms latency, 37.97 FPS, 0.9161 precision)."
)

p26_related_work = (
    "Active image authentication originated in public-key cryptographic protocols that computed standard MD5 or SHA-1 hashes over "
    "raster pixel arrays and signed the resulting digests using RSA. Contemporary implementations have largely transitioned to the "
    "Edwards-Curve Digital Signature Algorithm (Ed25519 / EdDSA) specified in RFC 8032 [21], favored for its high throughput, compact "
    "64-byte signature footprint, and classical 128-bit security margin against discrete-logarithm cryptanalysis [1]. In parallel, "
    "industry initiatives like the Coalition for Content Provenance and Authenticity (C2PA) have standardized metadata-based provenance "
    "by cryptographically binding editing assertions, camera certificates, and author credentials to asset headers [8]. However, "
    "metadata-only authentication introduces an inherent operational vulnerability: content delivery networks, social media platforms, "
    "and messaging applications routinely strip EXIF and C2PA containers during transcoding, permanently severing provenance from the "
    "visual pixel stream."
)

p153_leaderboard_intro = (
    "Table 7 summarizes comparative localization performance across all seven retrained architectures evaluated on the held-out "
    "test split under calibrated decision thresholds:"
)

p174_jpeg_resolution = (
    "Lossy image transformations\u2014including JPEG compression, spatial filtering, and additive channel noise\u2014inevitably alter raster "
    "pixel values, producing deterministic mismatches in the SHA-256 container digest. When compression severity increases (e.g., JPEG "
    "quality Q = 70), high-frequency DCT quantization introduces sufficient bit errors (BER = 0.2840) to invalidate the embedded digital "
    "signature. Because cryptographic verification cannot succeed when the embedded payload is corrupted, the arbiter transitions to the "
    "UNVERIFIED_TRANSFORM state, avoiding false provenance claims under unverified channel distortions."
)

p183_scenarios_intro = (
    "To validate operational robustness across diverse operational conditions, we evaluated the framework across ten distinct end-to-end "
    "forensic scenarios spanning benign transmission, active pixel manipulation, container stripping, and cryptographic forgery. Table 10 "
    "documents the initial container state, applied operation, watermark recovery status, cryptographic signature validity, AI localization "
    "output, and the corresponding decision arbiter classification."
)

p211_limitations_intro = (
    "To establish rigorous operational boundaries, we identify four practical limitations inherent to the implemented framework:"
)

p217_conclusion = (
    "This research formulated, implemented, and empirically validated an integrated two-tier image authentication system that resolves "
    "the longstanding divide between active cryptographic provenance and passive neural tamper localization. By embedding an Ed25519 "
    "digital signature into mid-frequency DCT coefficients via differential Quantization Index Modulation and committing to the container "
    "digest within a signed manifest, the architecture overcomes the circular hashing paradox while preserving perceptual transparency "
    "(41.48 dB PSNR, 0.9459 SSIM). Across seven retrained neural architectures evaluated on an audited benchmark, DeepLabV3 achieved the "
    "highest in-domain localization accuracy (Test Dice = 0.8363, IoU = 0.7186), while MVSS-Net demonstrated the most balanced forensic "
    "performance with an inference throughput of 37.97 FPS (26.34 ms) and 99.06% authentic specificity at calibrated decision thresholds. "
    "A six-state decision arbiter successfully disambiguates benign distribution transcoding from localized adversarial tampering, preventing "
    "premature security failures. Finally, cross-dataset transfer testing and five-seed statistical replication confirmed that observed "
    "performance boundaries reflect genuine architectural characteristics rather than stochastic sampling artifacts, providing a "
    "reproducible foundation for reliable media provenance verification."
)

def update_docx(fpath):
    print(f"Updating {fpath}...")
    doc = docx.Document(fpath)
    
    def set_text(p, text):
        font_name = "Times New Roman"
        font_size = Pt(11)
        if p.runs:
            font_name = p.runs[0].font.name or "Times New Roman"
            font_size = p.runs[0].font.size or Pt(11)
        p.text = text
        for r in p.runs:
            r.font.name = font_name
            r.font.size = font_size

    # P4: Abstract
    set_text(doc.paragraphs[4], p4_full_abstract)
    
    # P21: Contributions
    set_text(doc.paragraphs[21], p21_contributions)
    
    # P26: Related Work
    set_text(doc.paragraphs[26], p26_related_work)
    
    # P153: Leaderboard Intro
    set_text(doc.paragraphs[153], p153_leaderboard_intro)
    
    # P174: JPEG Resolution
    set_text(doc.paragraphs[174], p174_jpeg_resolution)
    
    # P183: Scenarios Intro
    set_text(doc.paragraphs[183], p183_scenarios_intro)
    
    # P211: Limitations Intro
    set_text(doc.paragraphs[211], p211_limitations_intro)
    
    # P217: Conclusion
    set_text(doc.paragraphs[217], p217_conclusion)
    
    doc.save(fpath)
    print(f"Successfully saved {fpath}")

for f in target_files:
    if os.path.exists(f):
        update_docx(f)

print("All document targets updated successfully!")
