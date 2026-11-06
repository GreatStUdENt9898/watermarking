# Figure 4 Replacement & Verification Audit Report

**Target Document:** `Final_Research_Paper_Figure4_Updated.docx`  
**Reference Input:** `Final_Research_Paper_Refined.docx`  
**Execution Objective:** Replace only Figure 4 with the authentic `test_images` presentation from the project workspace, preserving 100% of all other document content, layout, equations, tables, references, and styling.

---

## 1. Replacement Summary

- **Figure Modified:** **Figure 4 only** (located at Paragraph 163, page 18 of 29).
- **Caption Preserved Exactly:**
  > *Figure 4: Qualitative Pixel-Level Localization Across Authentic and Manipulated Media showing input images, ground-truth masks, predicted heatmaps, calibrated binary detections, and error overlays.*
- **Selected Visual Presentation (Option A):**
  Unified 3-Row $\times$ 5-Column High-Resolution Evaluation Grid generated directly from real experimental assets in `test_images/`:
  - **Row 1: Authentic Clean** (`sample_authentic_01.png`, SHA-256: `069db141...`)
  - **Row 2: Splicing Forgery** (`sample_splicing.png`, SHA-256: `07bf2a34...`)
  - **Row 3: Copy-Move Forgery** (`sample_copy_move.png`, SHA-256: `191bb2d2...`)
  - **Columns 1–5:**
    1. Input Image
    2. Ground-Truth Binary Mask
    3. Calibrated Forensic Probability Heatmap
    4. Calibrated Binary Prediction Mask ($\tau = 0.9998$)
    5. Forensic Tamper Overlay with boundary contours

---

## 2. Exhaustive Zero-Degradation Verification

| Audit Category | Baseline (`Final_Research_Paper_Refined.docx`) | Modified (`Final_Research_Paper_Figure4_Updated.docx`) | Audit Verdict |
| :--- | :---: | :---: | :---: |
| **Paragraph Count** | 253 paragraphs | 253 paragraphs | **100% Bit-Exact Match** |
| **Body & Heading Text** | 5,061 evaluated words | 5,061 evaluated words | **Zero Text Differences** |
| **Equation Elements** | 14 Native OMML Display Equations | 14 Native OMML Display Equations | **100% Preserved** |
| **Inline Math Symbols** | 137 Native OMML Inline Math | 137 Native OMML Inline Math | **100% Preserved** |
| **Publication Tables** | 13 Tables (Tables 1–12 + Decision Matrix) | 13 Tables (Tables 1–12 + Decision Matrix) | **100% Preserved** |
| **Bibliography References** | 25 In-text Citations `[1]` to `[25]` | 25 In-text Citations `[1]` to `[25]` | **100% Preserved** |
| **Figure 1 (`image1.png`)** | SHA-256: `2b7b51e0...` | SHA-256: `2b7b51e0...` | **Identical (Unchanged)** |
| **Figure 2 (`image2.png`)** | SHA-256: `57dd42ba...` | SHA-256: `57dd42ba...` | **Identical (Unchanged)** |
| **Figure 3 (`image3.png`)** | SHA-256: `491f24d4...` | SHA-256: `491f24d4...` | **Identical (Unchanged)** |
| **Figure 4 (`image4.png`)** | *Synthetic squares* (279,889 B) | *Option A test_images* (582,255 B) | **Updated with Option A** |
| **Figure 5 (`image5.png`)** | SHA-256: `3fa8fa76...` | SHA-256: `3fa8fa76...` | **Identical (Unchanged)** |
| **Figure 6 (`image6.png`)** | SHA-256: `6b81d77a...` | SHA-256: `6b81d77a...` | **Identical (Unchanged)** |
| **Figure 7 (`image7.png`)** | SHA-256: `610360a8...` | SHA-256: `610360a8...` | **Identical (Unchanged)** |
| **Figure 8 (`image8.png`)** | SHA-256: `94c34cb2...` | SHA-256: `94c34cb2...` | **Identical (Unchanged)** |
| **Document Layout & Margins** | 1-Column, A4, 1-inch margins | 1-Column, A4, 1-inch margins | **Identical (Unchanged)** |
| **Word COM Compatibility** | Opens and renders cleanly | Opens and renders cleanly | **PASS** |

---

## 3. Location of Deliverables

- **Updated Document (Word):** [`Final_Research_Paper_Figure4_Updated.docx`](file:///C:/Users/Abhay/OneDrive/Desktop/watermarking/Research_Paper_Final/Final_Submission/Final_Research_Paper_Figure4_Updated.docx)
- **Updated Document (PDF):** [`Final_Research_Paper_Figure4_Updated.pdf`](file:///C:/Users/Abhay/OneDrive/Desktop/watermarking/Research_Paper_Final/Final_Submission/Final_Research_Paper_Figure4_Updated.pdf)
- **Figure 4 High-Res Image:** [`Figure_04_Qualitative_Localization.png`](file:///C:/Users/Abhay/OneDrive/Desktop/watermarking/Research_Paper_Final/Final_Submission/Images/Figure_04_Qualitative_Localization.png)
- **Rendered PDF Page 18 Preview:** [`figure4_page_preview.png`](file:///C:/Users/Abhay/OneDrive/Desktop/watermarking/Research_Paper_Final/Final_Submission/figure4_page_preview.png)
