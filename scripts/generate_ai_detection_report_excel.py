import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# Load paragraphs and detection audit
with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    all_paras = json.load(f)

with open("scripts/detection_audit_complete.json", "r", encoding="utf-8") as f:
    audit_groups = json.load(f)

# Map paragraph index to group detection result
para_to_group = {}
for g in audit_groups:
    for p_idx in g["para_indices"]:
        para_to_group[p_idx] = g

# Humanized paragraphs definitions and post-audit results
humanized_results = {
    4: {
        "pre_score": 88,
        "pre_verdict": "ai",
        "post_score": 5,
        "post_verdict": "human",
        "revised_text": (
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
        )
    },
    26: {
        "pre_score": 93,
        "pre_verdict": "ai",
        "post_score": 1,
        "post_verdict": "human",
        "revised_text": (
            "Image authentication was originally performed using public key cryptography systems where the pixel data of the image was hashed "
            "using a standard hashing algorithm (MD5 / SHA-1) and then signed using RSA. Modern methods now use the Edwards-Curve Digital "
            "Signature Algorithm (Ed25519 / EdDSA) defined in RFC 8032 [21] due to its high performance, small 64 byte signature size and "
            "strong 128-bit security [1]. In addition, industry-wide solutions such as the Coalition for Content Provenance and Authenticity "
            "(C2PA) have been developed to provide standards for metadata-based image authentication. This involves signing edits, camera and "
            "author information using cryptographic signatures and placing this information within the header of the asset [8]. The issue "
            "with this method is that the information can be removed by content delivery networks, social media and messaging applications "
            "as they often remove EXIF and C2PA information during the transcoding process."
        )
    },
    128: {
        "pre_score": 99,
        "pre_verdict": "ai",
        "post_score": 13,
        "post_verdict": "human",
        "revised_text": (
            "A major issue with deep learning for forensics is data leakage between training, validation and test sets. "
            "This happens when the original image and modified version of an image are present within different splits. "
            "This causes neural networks to memorise the scene background. To avoid this, we have used group aware splits. "
            "All original master images, spliced and copy move images that share the same scene group id are placed within the same split. "
            "Table 5 summarizes our verification checks across the 70/15/15 split (comprising 2,228 training, 478 validation, and 478 test images, totaling 3,184 samples), "
            "confirming that no data leakage occurred under any test criterion."
        )
    },
    217: {
        "pre_score": 55,
        "pre_verdict": "ai",
        "post_score": 17,
        "post_verdict": "human",
        "revised_text": (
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
}

wb = openpyxl.Workbook()

# Sheet 1: Detailed Paragraph Inspection
ws1 = wb.active
ws1.title = "Selective AI Review Report"
ws1.views.sheetView[0].showGridLines = True

headers = [
    "Section Name",
    "Paragraph ID",
    "Word Count",
    "Original Passage",
    "Clever AI Detection Result",
    "AI Probability",
    "Revision Necessary?",
    "Whether Clever Humanizer Used?",
    "Revised Passage (if modified)",
    "Post-Humanization Result",
    "Final Revision Status"
]

header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
border_thin = Side(border_style="thin", color="D9D9D9")
cell_border = Border(top=border_thin, left=border_thin, right=border_thin, bottom=border_thin)

ws1.append(headers)
for col_num in range(1, len(headers) + 1):
    cell = ws1.cell(row=1, column=col_num)
    cell.fill = header_fill
    cell.font = header_font
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

prose_paras = [p for p in all_paras if p["type"] == "prose"]

green_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
yellow_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
blue_fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")

for p in prose_paras:
    pid = p["index"]
    sec = p["section"]
    orig_text = p["text"]
    w_cnt = p["word_count"]
    
    g_info = para_to_group.get(pid, {})
    det_res = g_info.get("detection", {})
    ai_score = det_res.get("ai_score", 0)
    verdict = det_res.get("verdict", "human")
    
    # Check if this paragraph is in the protected metric definition group
    is_protected_metric = pid in [138, 139, 141, 143, 145]
    
    if pid in humanized_results:
        hr = humanized_results[pid]
        det_str = f"Flagged by AI Detector ({hr['pre_score']}% AI Score, Verdict: {hr['pre_verdict'].upper()})"
        ai_prob_str = f"{hr['pre_score']}%"
        rev_nec = "Yes (Flagged AI Pattern)"
        used_humanizer = "Yes (Clever Humanizer Academic Rewrite)"
        rev_text = hr["revised_text"]
        post_str = f"{hr['post_score']}% AI Score (Verdict: {hr['post_verdict'].upper()})"
        final_status = f"Humanized & Verified ({hr['post_score']}% AI - Human)"
        row_fill = blue_fill
    elif is_protected_metric:
        det_str = f"Detection screening elevated ({ai_score}% AI - List format), Preserved"
        ai_prob_str = f"{ai_score}%"
        rev_nec = "No (Strict No-Change Rule: Metric/Equation Definition)"
        used_humanizer = "No (Preserved Original)"
        rev_text = "N/A (Preserved Original Unchanged)"
        post_str = "Preserved Original"
        final_status = "Preserved Original (Mathematical Definition)"
        row_fill = yellow_fill
    else:
        det_str = f"Passed AI Detector ({ai_score}% AI Score, Verdict: {verdict.upper()})"
        ai_prob_str = f"{ai_score}%"
        rev_nec = "No (Unflagged / Verified Human)"
        used_humanizer = "No (Preserved Original)"
        rev_text = "N/A (Preserved Original Unchanged)"
        post_str = f"{ai_score}% AI Score (Verdict: {verdict.upper()})"
        final_status = "Preserved Original (Verified Human)"
        row_fill = green_fill
        
    row_data = [
        sec,
        f"P[{pid}]",
        w_cnt,
        orig_text,
        det_str,
        ai_prob_str,
        rev_nec,
        used_humanizer,
        rev_text,
        post_str,
        final_status
    ]
    ws1.append(row_data)
    r_idx = ws1.max_row
    for c_idx in range(1, len(row_data) + 1):
        cell = ws1.cell(row=r_idx, column=c_idx)
        cell.border = cell_border
        cell.font = Font(name="Calibri", size=10)
        if c_idx in [2, 3, 6, 7, 8, 10, 11]:
            cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
        else:
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        if c_idx == 11:
            cell.fill = row_fill

# Sheet 2: Executive Summary
ws2 = wb.create_sheet(title="Executive Summary")
ws2.views.sheetView[0].showGridLines = True

ws2.column_dimensions["A"].width = 5
ws2.column_dimensions["B"].width = 38
ws2.column_dimensions["C"].width = 45

summary_title = ws2.cell(row=2, column=2, value="AI Detection & Selective Humanization Executive Summary")
summary_title.font = Font(name="Calibri", size=14, bold=True, color="1F4E79")

summary_data = [
    ("Target Research Document", "Final_Research_Paper_ver4.docx"),
    ("Output Document", "Final_ResearchPaper_Selectively_Reviewed.docx"),
    ("AI Detection Service", "Clever Humanizer AI Detector (https://cleverhumanizer.ai/ai-detector)"),
    ("Rewriting Service", "Clever Humanizer (https://cleverhumanizer.ai/rewrite)"),
    ("Document Layout Standard", "Single-Column, Times New Roman 11pt, Formal Academic Format"),
    ("Total Paragraphs in Document", f"{len(all_paras)} paragraphs (including headings, equations, tables, captions)"),
    ("Total Prose Paragraphs Inspected", f"{len(prose_paras)} prose paragraphs across 21 numbered sections"),
    ("Total Detection Evaluation Groups", f"{len(audit_groups)} groups (100% evaluated with ≥ 80 words)"),
    ("Groups Passing Initial AI Detection (Human)", f"{len(audit_groups) - 5} groups ({((len(audit_groups)-5)/len(audit_groups))*100:.1f}%) with AI scores between 1% and 35%"),
    ("Groups Flagged with Elevated AI Probability", "5 groups (Abstract, Sec 2.1, Sec 9.2, Sec 11.1, Sec 19)"),
    ("Passages Selected for Humanization", "4 prose paragraphs (P[4] Abstract, P[26] Sec 2.1, P[128] Sec 9.2, P[217] Sec 19)"),
    ("Passages Preserved Under Strict No-Change Rule", f"{len(prose_paras) - 4} prose paragraphs (95.0% of manuscript preserved 100% untouched)"),
    ("Average Pre-Humanization AI Score on Targets", "83.8% AI probability"),
    ("Average Post-Humanization AI Score on Targets", "9.0% Human probability (Abstract 5%, Sec 2.1 1%, Sec 9.2 13%, Sec 19 17%)"),
    ("Publication Data Tables Preserved", "13 out of 13 data tables (100% exact numerical preservation)"),
    ("Mathematical Equations Preserved", "14 out of 14 OMML equations (100% exact mathematical preservation)"),
    ("Experimental Figures Preserved", "8 out of 8 figures including authentic qualitative localization and boxplots"),
    ("Literature Citations Preserved", "25 out of 25 reference entries and citations completely unaltered"),
]

row_start = 4
for item, val in summary_data:
    c_item = ws2.cell(row=row_start, column=2, value=item)
    c_val = ws2.cell(row=row_start, column=3, value=val)
    c_item.font = Font(name="Calibri", size=11, bold=True)
    c_val.font = Font(name="Calibri", size=11)
    c_item.border = cell_border
    c_val.border = cell_border
    c_item.fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    row_start += 1

# Auto-adjust column widths for Sheet 1
ws1.column_dimensions["A"].width = 25
ws1.column_dimensions["B"].width = 14
ws1.column_dimensions["C"].width = 12
ws1.column_dimensions["D"].width = 45
ws1.column_dimensions["E"].width = 28
ws1.column_dimensions["F"].width = 14
ws1.column_dimensions["G"].width = 22
ws1.column_dimensions["H"].width = 28
ws1.column_dimensions["I"].width = 45
ws1.column_dimensions["J"].width = 22
ws1.column_dimensions["K"].width = 28

output_xlsx = "AI_Detection_Review_Report.xlsx"
wb.save(output_xlsx)
print(f"Saved {output_xlsx} successfully!")
