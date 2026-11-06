import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import json
import os
import shutil
import zipfile

src_path = "Research_Paper_Final/Final_Submission/Final_ResearchPaperUpdated.docx"
dst_path = "Research_Paper_Final/Final_Submission/Final_ResearchPaper_Minor_Revisions.docx"

doc = docx.Document(src_path)

with open("humanized_passages.json", "r", encoding="utf-8") as f:
    passages = json.load(f)

# -------------------------------------------------------------
# 1. Update Prose Passages
# -------------------------------------------------------------
def set_para_text(p, new_text):
    font_name = "Times New Roman"
    font_size = Pt(11)
    if p.runs:
        font_name = p.runs[0].font.name or "Times New Roman"
        font_size = p.runs[0].font.size or Pt(11)
    p.text = new_text
    for r in p.runs:
        r.font.name = font_name
        r.font.size = font_size

print("Updating targeted prose paragraphs...")

# P4: Abstract
set_para_text(doc.paragraphs[4], passages["P4_abstract"]["humanized"])

# P26: Ed25519
set_para_text(doc.paragraphs[26], passages["P26_ed25519"]["humanized"])

# P57: Channel Distortion
set_para_text(doc.paragraphs[57], passages["P57_tier_a0"]["humanized"])

# P154: Table 7 Winner
set_para_text(doc.paragraphs[154], passages["P154_table7_winner"]["humanized"])

# P155: Efficiency
set_para_text(doc.paragraphs[155], passages["P155_efficiency"]["humanized"])

# P156: FPR
set_para_text(doc.paragraphs[156], passages["P156_fpr"]["humanized"])

# P188: Cross-Dataset Intro
set_para_text(doc.paragraphs[188], passages["P188_cross_dataset"]["humanized"])

# P189: Generalization Collapse
set_para_text(doc.paragraphs[189], passages["P189_collapse"]["humanized"])

# P199: Statistical Significance
set_para_text(doc.paragraphs[199], passages["P199_significance"]["humanized"])

# P213: Heavy Compression
set_para_text(doc.paragraphs[213], passages["P213_heavy_compression"]["humanized"])

# P217: Conclusion
set_para_text(doc.paragraphs[217], passages["P217_conclusion"]["humanized"])

# P246: Appendix A Intro
set_para_text(doc.paragraphs[246], passages["P246_appendix_a"]["humanized"])

# -------------------------------------------------------------
# 2. Update Table 6 (Table 7: In-Domain Tamper Localization Benchmark)
# -------------------------------------------------------------
print("Updating Table 7 (Table index 6)...")
t7 = doc.tables[6]
t7_new_rows = [
    ["1", "DeepLabV3 (Retrained)", "0.8363", "0.7186", "0.8460", "0.8267", "1.0000", "0.00%", "358.12 ms", "2.79 FPS"],
    ["2", "DeepLabV3+ (Retrained ASPP)", "0.6745", "0.5088", "0.5680", "0.8301", "0.9757", "2.43%", "339.28 ms", "2.95 FPS"],
    ["3", "RFBNet (Retrained Focal Tversky)", "0.6521", "0.4838", "0.6742", "0.6314", "0.9980", "0.20%", "155.39 ms", "6.44 FPS"],
    ["4", "MVSS-Net (Exp 7 Winner)", "0.6479", "0.4792", "0.6183", "0.6805", "0.9906", "0.94%", "71.34 ms", "14.02 FPS"],
    ["5", "U-Net (Retrained Focal Tversky)", "0.4306", "0.2744", "0.6426", "0.3238", "1.0000", "0.00%", "39.71 ms", "25.18 FPS"],
    ["6", "SegFormer ViT (Retrained)", "0.1966", "0.1090", "0.2117", "0.1834", "0.9650", "3.50%", "9.44 ms", "105.93 FPS"],
    ["7", "ResNet-50 FCN (Retrained)", "0.1369", "0.0735", "0.9886", "0.0735", "1.0000", "0.00%", "241.32 ms", "4.14 FPS"],
]

for row_idx, data_row in enumerate(t7_new_rows):
    row_cells = t7.rows[row_idx + 1].cells
    for col_idx, val in enumerate(data_row):
        row_cells[col_idx].text = val
        for p in row_cells[col_idx].paragraphs:
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(9.5)

# -------------------------------------------------------------
# 3. Update Table 8 (Table 9: Robustness to Benign Operations) - C4
# -------------------------------------------------------------
print("Updating Table 9 (Table index 8) - C4 JPEG Q70...")
t9 = doc.tables[8]
for r in t9.rows:
    row_text = [c.text.strip() for c in r.cells]
    if "JPEG Compression Q=70" in row_text[0]:
        r.cells[6].text = "UNVERIFIED_TRANSFORM"
        for p in r.cells[6].paragraphs:
            for run in p.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(9.5)
                run.font.bold = True

# -------------------------------------------------------------
# 4. Update Table 9 (Table 10: End-to-End Scenarios) - C5
# -------------------------------------------------------------
print("Updating Table 10 (Table index 9) - C5 Scenario 7...")
t10 = doc.tables[9]
for r in t10.rows:
    row_text = [c.text.strip() for c in r.cells]
    if row_text[0] == "7" or "Subtle 1-Pixel Modification" in row_text[2]:
        r.cells[7].text = "INTEGRITY_MISMATCH_UNLOCALIZED"
        for p in r.cells[7].paragraphs:
            for run in p.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(9.5)
                run.font.bold = True

# -------------------------------------------------------------
# 5. Update Table 10 (Table 11: Cross-Dataset Generalization) - C1
# -------------------------------------------------------------
print("Updating Table 11 (Table index 10)...")
t11 = doc.tables[10]
t11_new_rows = [
    ["DeepLabV3+ (Retrained ASPP)", "0.6745", "0.2170", "0.4575", "32.2%", "0.1217", "0.1496", "0.3946"],
    ["RFBNet (Retrained Focal Tversky)", "0.6521", "0.2146", "0.4375", "32.9%", "0.1202", "0.2767", "0.1752"],
    ["DeepLabV3 (Retrained Pretrained)", "0.8363", "0.1650", "0.6713", "19.7%", "0.0899", "0.1130", "0.3056"],
    ["MVSS-Net (Exp 7 Winner)", "0.6479", "0.1442", "0.5037", "22.3%", "0.0777", "0.1676", "0.1266"],
    ["ResNet-50 FCN (Retrained Pretrained)", "0.1369", "0.1305", "0.0064", "95.3%", "0.0698", "0.1068", "0.1677"],
    ["SegFormer ViT (Retrained)", "0.1966", "0.1223", "0.0743", "62.2%", "0.0651", "0.1596", "0.0992"],
    ["U-Net (Retrained Focal Tversky)", "0.4306", "0.1212", "0.3094", "28.1%", "0.0645", "0.1573", "0.0986"]
]
for row_idx, data_row in enumerate(t11_new_rows):
    row_cells = t11.rows[row_idx + 1].cells
    for col_idx, val in enumerate(data_row):
        row_cells[col_idx].text = val
        for p in row_cells[col_idx].paragraphs:
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(9.5)

# -------------------------------------------------------------
# 6. Update Table 12 (Table 13: Multi-Seed Raw Test Dice) - C2
# -------------------------------------------------------------
print("Updating Table 13 (Table index 12) - Verified Raw Seeds...")
t13 = doc.tables[12]
t13_new_rows = [
    ["Seed 42", "0.5479", "0.4526", "0.2737"],
    ["Seed 101", "0.7014", "0.5493", "0.4828"],
    ["Seed 202", "0.1851", "0.5869", "0.7021"],
    ["Seed 303", "0.5016", "0.4445", "0.0000"],
    ["Seed 404", "0.4835", "0.4621", "0.5707"],
    ["Mean +/- SEM", "0.4839 +/- 0.084", "0.4991 +/- 0.029", "0.4059 +/- 0.123"]
]
for row_idx, data_row in enumerate(t13_new_rows):
    row_cells = t13.rows[row_idx + 1].cells
    for col_idx, val in enumerate(data_row):
        row_cells[col_idx].text = val
        for p in row_cells[col_idx].paragraphs:
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(9.5)
                if row_idx == 5:
                    r.font.bold = True

# Add sample standard deviation row if not present
if len(t13.rows) == 7:
    new_r = t13.add_row()
    new_cells = new_r.cells
    new_vals = ["Sample Std (s)", "0.1877", "0.0647", "0.2752"]
    for col_idx, val in enumerate(new_vals):
        new_cells[col_idx].text = val
        for p in new_cells[col_idx].paragraphs:
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(9.5)
                r.font.italic = True

doc.save(dst_path)
print(f"Document saved to {dst_path}")

# -------------------------------------------------------------
# 7. Replace Figure 8 image in zip package
# -------------------------------------------------------------
print("Replacing Figure 8 image in zip package...")
temp_docx = dst_path + ".temp.zip"
shutil.copy2(dst_path, temp_docx)

new_img_bytes = open("Figure8_Updated.png", "rb").read()

with zipfile.ZipFile(temp_docx, "r") as zin:
    with zipfile.ZipFile(dst_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "word/media/image8.png":
                zout.writestr(item, new_img_bytes)
                print(f"Replaced {item.filename} with Figure8_Updated.png ({len(new_img_bytes)} bytes)")
            else:
                zout.writestr(item, zin.read(item.filename))

os.remove(temp_docx)
print(f"Final revised document completed at {dst_path}")

# Also copy to root and destination paths
shutil.copy2(dst_path, "Final_ResearchPaper_Minor_Revisions.docx")
if os.path.exists(r"C:\Users\Abhay\Desktop\watermarking\Research_Paper_Final\Final_Submission"):
    shutil.copy2(dst_path, r"C:\Users\Abhay\Desktop\watermarking\Research_Paper_Final\Final_Submission\Final_ResearchPaper_Minor_Revisions.docx")
    print(r"Copied to C:\Users\Abhay\Desktop\watermarking\Research_Paper_Final\Final_Submission\Final_ResearchPaper_Minor_Revisions.docx")
