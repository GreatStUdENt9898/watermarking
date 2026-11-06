import docx
from docx.shared import Pt, Inches, RGBColor
import os
import shutil

# Target replacements
replacements = {
    4: (
        "With the widespread availability of image editing and generative synthesis tools, it is now trivial to introduce "
        "imperceptible changes to digital image data. Passive detection techniques solely use statistical noise and neural "
        "features to identify tampering but have high false positive rates on original media and no means to validate authenticity. "
        "Active techniques such as fragile watermarking and digital signatures can detect tampering at bit level but do not identify "
        "where tampering has occurred and are completely broken with benign channel transformations. This paper proposes a novel "
        "two-part forensic framework for self-authenticating digital media. The active layer utilises Ed25519 digital signing and "
        "SHA-256 hashing to create a watermark using Quantization Index Modulation (QIM) within mid frequency Discrete Cosine Transform "
        "(DCT) coefficients. The circular hashing problem is solved by digitally signing with a manifest. The passive layer uses a "
        "multi-branch neural network (MVSS-Net) which uses spatial semantic features, Bayar noise and Sobel edges. The performance of "
        "this is compared to multiple re-trained segmentation models (DeepLabV3, DeepLabV3+, RFBNet and U-Net). A six-state decision "
        "arbiter is used to classify the suspect media into distinct categories. Using an audited dataset, it was found that DeepLabV3 "
        "achieved the best pixel level performance (Test Dice = 0.8363, IoU = 0.7186). DeepLabV3+ (Dice = 0.6745) and RFBNet (Dice = 0.6521) "
        "achieved the next best results. The MVSS-Net achieved 0.6479 Test Dice with an authentic specificity of 0.9906 and had an inference "
        "time of 26.34 ms (37.97 FPS). With calibrated thresholds (τ = 0.9998, where baseline calibration achieves 0.7045 Dice) the false "
        "positives on original media were reduced to 0.94% proving previous assumptions that there would be no false positives were incorrect. "
        "The watermark achieved an imperceptible result of 41.48 dB PSNR and 0.9459 SSIM. The watermark was recovered with 100% accuracy after "
        "moderate JPEG compression (Q ≥ 85) and Gaussian noise (σ ≤ 5). The model was tested on 20 unseen images and the out of distribution "
        "performance dropped between 32.2% and 50.1%. Multiple seeds were tested with 5 trials and found that there was no statistical "
        "difference between the different random seeds (p ≥ 0.05)."
    ),
    26: (
        "Image authentication was originally performed using public key cryptography systems where the pixel data of the image was hashed "
        "using a standard hashing algorithm (MD5 / SHA-1) and then signed using RSA. Modern methods now use the Edwards-Curve Digital "
        "Signature Algorithm (Ed25519 / EdDSA) defined in RFC 8032 [21] due to its high performance, small 64 byte signature size and "
        "strong 128-bit security [1]. In addition, industry-wide solutions such as the Coalition for Content Provenance and Authenticity "
        "(C2PA) have been developed to provide standards for metadata-based image authentication. This involves signing edits, camera and "
        "author information using cryptographic signatures and placing this information within the header of the asset [8]. The issue "
        "with this method is that the information can be removed by content delivery networks, social media and messaging applications "
        "as they often remove EXIF and C2PA information during the transcoding process."
    ),
    128: (
        "A major issue with deep learning for forensics is data leakage between training, validation and test sets. "
        "This happens when the original image and modified version of an image are present within different splits. "
        "This causes neural networks to memorise the scene background. To avoid this, we have used group aware splits. "
        "All original master images, spliced and copy move images that share the same scene group id are placed within the same split. "
        "Table 5 summarizes our verification checks across the 70/15/15 split (comprising 2,228 training, 478 validation, and 478 test images, totaling 3,184 samples), "
        "confirming that no data leakage occurred under any test criterion."
    ),
    217: (
        "This research proposed an end-to-end two-part image authentication system that solves the problem of actively "
        "authenticating an image using cryptography and passively authenticating an image using neural networks. The system "
        "was implemented by embedding an Ed25519 signature into the mid-frequency DCT coefficients using differential Quantization "
        "Index Modulation whilst signing the container digest in a manifest. This avoids the hashing paradox whilst maintaining "
        "transparency (41.48 dB PSNR, 0.9459 SSIM). When tested on a benchmark dataset using seven different retrained neural networks, "
        "we found that DeepLabV3 had the best in-domain performance (Test Dice = 0.8363, IoU = 0.7186). However, MVSS-Net had the best "
        "overall performance with a high inference speed of 37.97 FPS (26.34 ms) and high authentic specificity of 99.06%. "
        "A six-state decision arbiter was used to distinguish between benign distribution translations and localised adversarial attacks. "
        "We also tested the system across multiple datasets and five different seeds to confirm that the performance limits observed "
        "are genuine and not due to random sampling. This provides a reliable basis for verifying media authenticity."
    )
}

doc = docx.Document("Final_Research_Paper_ver4.docx")

modified_count = 0
for idx, new_text in replacements.items():
    p = doc.paragraphs[idx]
    # Verify paragraph before modifying
    orig_text = p.text
    print(f"Modifying Paragraph {idx}:")
    print(f"  Original ({len(orig_text.split())} words): {orig_text[:80]}...")
    print(f"  New ({len(new_text.split())} words): {new_text[:80]}...")
    
    # Clear runs and set single run with Times New Roman 11pt
    p.text = ""
    run = p.add_run(new_text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(11)
    modified_count += 1

print(f"\nTotal paragraphs modified: {modified_count} out of {len(doc.paragraphs)}")

output_docx = "Final_ResearchPaper_Selectively_Reviewed.docx"
doc.save(output_docx)
print(f"Successfully saved {output_docx}!")

# Also copy to Research_Paper_Final and artifacts directories if they exist
for target_dir in ["Research_Paper_Final", "Research_Paper_Final/Final_Submission"]:
    if os.path.exists(target_dir):
        shutil.copy2(output_docx, os.path.join(target_dir, output_docx))
        print(f"Copied to {target_dir}/{output_docx}")
