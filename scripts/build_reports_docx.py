import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
import json
import os
import shutil

# 1. Build Humanization_Change_Log.docx
def create_changelog_docx():
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
    
    with open("Humanization_Change_Log.txt", "r", encoding="utf-8") as f:
        text = f.read()

    p_title = doc.add_paragraph()
    r = p_title.add_run("HUMANIZATION CHANGE LOG")
    r.font.name = "Times New Roman"
    r.font.size = Pt(16)
    r.font.bold = True
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_sub = doc.add_paragraph()
    r_sub = p_sub.add_run("Selective AI-Writing Review and Humanization Audit\nFinal_ResearchPaper_Selectively_Reviewed.docx")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(12)
    r_sub.font.italic = True
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph()

    lines = text.split("\n")
    current_box = []
    in_box = False

    for line in lines:
        line_s = line.strip()
        if not line_s:
            continue
        if line_s.startswith("===") or line_s.startswith("---"):
            continue
        
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        
        if line_s.startswith("MODIFICATION ") or line_s.startswith("SUMMARY OF MODIFICATIONS:"):
            r = p.add_run(line_s)
            r.font.name = "Times New Roman"
            r.font.size = Pt(13)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
        elif line_s.startswith("Location:") or line_s.startswith("Original AI Detection") or line_s.startswith("Why Revision Was Necessary:") or line_s.startswith("Post-Humanization Verification:"):
            r = p.add_run(line_s)
            r.font.name = "Times New Roman"
            r.font.size = Pt(11)
            r.font.bold = True
        elif line_s.startswith("Original Text:") or line_s.startswith("Humanized Text:"):
            r = p.add_run(line_s)
            r.font.name = "Times New Roman"
            r.font.size = Pt(11)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0xC0, 0x00, 0x00) if "Original" in line_s else RGBColor(0x38, 0x57, 0x23)
        else:
            r = p.add_run(line_s)
            r.font.name = "Times New Roman"
            r.font.size = Pt(11)

    out_path = "Humanization_Change_Log.docx"
    doc.save(out_path)
    print(f"Saved {out_path}")
    return out_path

# 2. Build Unchanged_Content_Report.docx
def create_unchanged_docx():
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
    
    with open("Unchanged_Content_Report.txt", "r", encoding="utf-8") as f:
        text = f.read()

    p_title = doc.add_paragraph()
    r = p_title.add_run("UNCHANGED CONTENT REPORT")
    r.font.name = "Times New Roman"
    r.font.size = Pt(16)
    r.font.bold = True
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_sub = doc.add_paragraph()
    r_sub = p_sub.add_run("Strict No-Change Rule Preservation Audit\nFinal_ResearchPaper_Selectively_Reviewed.docx")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(12)
    r_sub.font.italic = True
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph()

    lines = text.split("\n")
    for line in lines:
        line_s = line.strip()
        if not line_s:
            continue
        if line_s.startswith("===") or line_s.startswith("---"):
            continue
        
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        
        if any(line_s.startswith(f"{n}. ") for n in range(1, 10)) or line_s.startswith("CONCLUSION:"):
            r = p.add_run(line_s)
            r.font.name = "Times New Roman"
            r.font.size = Pt(13)
            r.font.bold = True
            r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)
        elif line_s.startswith("Section ") or line_s.startswith("Appendices:"):
            r = p.add_run(line_s)
            r.font.name = "Times New Roman"
            r.font.size = Pt(12)
            r.font.bold = True
        else:
            r = p.add_run(line_s)
            r.font.name = "Times New Roman"
            r.font.size = Pt(11)

    out_path = "Unchanged_Content_Report.docx"
    doc.save(out_path)
    print(f"Saved {out_path}")
    return out_path

# 3. Build AI_Detection_Review_Report.docx
def create_detection_report_docx():
    import openpyxl
    wb = openpyxl.load_workbook("AI_Detection_Review_Report.xlsx")
    ws1 = wb["Selective AI Review Report"]
    ws2 = wb["Executive Summary"]

    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)

    p_title = doc.add_paragraph()
    r = p_title.add_run("AI DETECTION REVIEW & SELECTIVE HUMANIZATION REPORT")
    r.font.name = "Times New Roman"
    r.font.size = Pt(15)
    r.font.bold = True
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_sub = doc.add_paragraph()
    r_sub = p_sub.add_run("Audit Target: Final_Research_Paper_ver4.docx -> Final_ResearchPaper_Selectively_Reviewed.docx\nScreening Engine: Clever AI Detector (https://cleverhumanizer.ai/ai-detector)")
    r_sub.font.name = "Times New Roman"
    r_sub.font.size = Pt(11)
    r_sub.font.italic = True
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER

    doc.add_paragraph()

    # Executive Summary Heading
    p_h = doc.add_paragraph()
    r = p_h.add_run("1. Executive Summary")
    r.font.name = "Times New Roman"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)

    # Executive summary table
    t_summary = doc.add_table(rows=0, cols=2)
    t_summary.alignment = WD_TABLE_ALIGNMENT.CENTER
    for r in range(4, 22):
        k = ws2.cell(row=r, column=2).value
        v = ws2.cell(row=r, column=3).value
        if k and v:
            row_cells = t_summary.add_row().cells
            row_cells[0].width = Inches(3.0)
            row_cells[1].width = Inches(3.8)
            p0 = row_cells[0].paragraphs[0]
            r0 = p0.add_run(str(k))
            r0.font.name = "Times New Roman"
            r0.font.size = Pt(10)
            r0.font.bold = True
            
            p1 = row_cells[1].paragraphs[0]
            r1 = p1.add_run(str(v))
            r1.font.name = "Times New Roman"
            r1.font.size = Pt(10)

    # Detailed Audit Table
    doc.add_paragraph()
    p_h2 = doc.add_paragraph()
    r = p_h2.add_run("2. Detailed Paragraph AI-Detection Inspection Table")
    r.font.name = "Times New Roman"
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)

    t_detail = doc.add_table(rows=1, cols=6)
    t_detail.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr_cells = t_detail.rows[0].cells
    hdr_titles = ["Section", "Para ID", "Pre-Score", "Decision", "Post-Score", "Final Status"]
    col_widths = [Inches(1.8), Inches(0.8), Inches(0.8), Inches(1.3), Inches(0.8), Inches(1.3)]
    for i, title in enumerate(hdr_titles):
        hdr_cells[i].width = col_widths[i]
        p = hdr_cells[i].paragraphs[0]
        r = p.add_run(title)
        r.font.name = "Times New Roman"
        r.font.size = Pt(9.5)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        # shading navy
        shading = parse_xml(r'<w:shd {} w:fill="1F4E79"/>'.format(nsdecls('w')))
        hdr_cells[i]._tc.get_or_add_tcPr().append(shading)

    for row_idx in range(2, ws1.max_row + 1):
        sec = ws1.cell(row=row_idx, column=1).value or ""
        pid = ws1.cell(row=row_idx, column=2).value or ""
        pre_score = ws1.cell(row=row_idx, column=6).value or ""
        rev_nec = ws1.cell(row=row_idx, column=7).value or ""
        post_score = ws1.cell(row=row_idx, column=10).value or ""
        status = ws1.cell(row=row_idx, column=11).value or ""

        row_cells = t_detail.add_row().cells
        vals = [sec[:30], pid, pre_score, rev_nec[:25], post_score[:18], status[:25]]
        for i, val in enumerate(vals):
            row_cells[i].width = col_widths[i]
            p = row_cells[i].paragraphs[0]
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(8.5)
            if "Humanized" in status:
                shading = parse_xml(r'<w:shd {} w:fill="DDEBF7"/>'.format(nsdecls('w')))
                row_cells[i]._tc.get_or_add_tcPr().append(shading)
            elif "Mathematical" in status:
                shading = parse_xml(r'<w:shd {} w:fill="FFF2CC"/>'.format(nsdecls('w')))
                row_cells[i]._tc.get_or_add_tcPr().append(shading)

    out_path = "AI_Detection_Review_Report.docx"
    doc.save(out_path)
    print(f"Saved {out_path}")
    return out_path

cl_docx = create_changelog_docx()
uc_docx = create_unchanged_docx()
dr_docx = create_detection_report_docx()

for f in [cl_docx, uc_docx, dr_docx]:
    for dest in ["Research_Paper_Final", "Research_Paper_Final/Final_Submission", r"C:\Users\Abhay\OneDrive\Desktop", r"C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522"]:
        if os.path.exists(dest):
            shutil.copy2(f, os.path.join(dest, f))
            print(f"Copied {f} to {dest}")
