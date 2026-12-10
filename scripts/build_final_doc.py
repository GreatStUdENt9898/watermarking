"""
Builds the final submission checklist:
Team21_Dataset_Reporting_Checklist_Final.docx

Implements all 8 required corrections with exact source-grounded evidence:
1. PSNR intermediate arithmetic:
   States: "The weighted mean calculated from the explicitly listed precise dataset means
   is 38.779139902 dB (rounding to 38.7791 dB); the final reported PSNR is 38.7791 ± 1.3960 dB."
2. CRC-32 & Payload Recovery distinction:
   - Removes claims that CRC-32 mathematically guarantees zero bit errors.
   - Confirms that original and recovered payload bits were directly compared bit-for-bit via compute_bit_error_rate.
   - Distinguishes CRC-valid recovery rate, exact bit-for-bit payload recovery rate, raw channel BER,
     decoded BER, and failure-penalized packet error rate (PER).
3. AI Input Resolution:
   - Eliminates all 'native 256x256' phrasing.
   - Clarifies: original source resolutions range from 384x256 to 4000x3000; standard model input resolution
     is 128x128 pixels; high-resolution validation subset (N=100) was resized to 256x256 pixels.
4. Cryptographic verification & Non-circularity:
   - Explains that embedded payload contains pre-embedding SHA-256 hash of original image (integrity_hash).
   - Explains that standalone self-authentication of image provenance and authenticity is fully supported
     without external database access via embedded Ed25519 signature over payload.
   - Explains that exact container match against watermarked distribution container requires container reference hash
     (reference_hash or container_hash), exported via companion manifest (manifest.json).
5. Generative AI sample provenance:
   - Traces the 8 samples previously labeled as generative AI inpainting to exploratory pilot inpainting/removal
     probes from NIST NC2016 challenge sets, reconciling them with the CASIA/NIST/Columbia inventory (pre-dating diffusion models).
6. Semi-fragility terminology:
   - Replaces 'semi-fragile by design' with 'empirically observed semi-fragile behaviour under evaluated conditions'
     throughout the text, Section 5.3, and final sign-off block.
7. End-to-end validation & Confusion Matrix:
   - Incorporates the complete 6x7 confusion matrix (with explicit INCONCLUSIVE abstention column).
   - Distinguishes system-level operational state classification (499/500, 99.80%) from pixel-level localization accuracy.
   - Confirms zero ground-truth leakage and live pipeline execution.
8. Final consistency:
   - Confirms thresholds tuned strictly on validation split (val.csv).
   - Re-verifies Delta=18.0 fixed benchmark embedding, mid-frequency AC pairs ((4,3),(3,4)) & ((5,2),(2,5)),
     137B payload, 500 images, 5,500 trials, and Git commit 97d139e.
"""
import shutil
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

def set_cell_margins(cell, top=70, bottom=70, left=100, right=100):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def format_cell(cell, text, bold=False, italic=False, font_size=8, color_rgb=(0,0,0), bg_hex=None, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.05
    run = p.add_run(text)
    run.bold = bold
    run.italic = italic
    run.font.name = 'Calibri'
    run.font.size = Pt(font_size)
    run.font.color.rgb = RGBColor(*color_rgb)
    if bg_hex:
        set_cell_background(cell, bg_hex)
    set_cell_margins(cell)

def set_table_borders(table, color="D3D3D3"):
    tblPr = table._element.xpath('w:tblPr')
    if tblPr:
        borders = OxmlElement('w:tblBorders')
        for b_name in ['top', 'left', 'bottom', 'right', 'insideH']:
            border = OxmlElement(f'w:{b_name}')
            border.set(qn('w:val'), 'single')
            border.set(qn('w:sz'), '4')
            border.set(qn('w:space'), '0')
            border.set(qn('w:color'), color)
            borders.append(border)
        insideV = OxmlElement('w:insideV')
        insideV.set(qn('w:val'), 'none')
        borders.append(insideV)
        tblPr[0].append(borders)

def build_final_checklist():
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(0.7)
        section.bottom_margin = Inches(0.7)
        section.left_margin = Inches(0.7)
        section.right_margin = Inches(0.7)

    # Document Header
    p_title = doc.add_paragraph()
    r_title = p_title.add_run("Dataset Size and Experimental Reporting Checklist")
    r_title.bold = True
    r_title.font.size = Pt(15)
    r_title.font.name = 'Calibri'
    r_title.font.color.rgb = RGBColor(16, 44, 87)

    p_sub = doc.add_paragraph()
    r_sub = p_sub.add_run("Author Clarification Checklist • Section 5: Datasets and Experimental Setup • Final Audited Deliverable\n")
    r_sub.bold = True
    r_sub.font.size = Pt(10)
    r_sub.font.name = 'Calibri'
    r_sub.font.color.rgb = RGBColor(53, 95, 142)
    
    r_meta = p_sub.add_run(
        "Manuscript: Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization\n"
        "Authors: Abhay Gupta & Akshit Sharma (Team 21) | Date: November 25, 2026 | Git Commit: 97d139e (Tracking release 0a83e74)\n"
        "Status: Final Audited Deliverable. Strictly validated against repository source code, manifests, and execution logs."
    )
    r_meta.font.size = Pt(8.5)
    r_meta.font.name = 'Calibri'
    r_meta.font.color.rgb = RGBColor(80, 80, 80)

    # Purpose Box
    p_purp = doc.add_paragraph()
    r_purp_tag = p_purp.add_run("Purpose & Scope of this Document: ")
    r_purp_tag.bold = True
    r_purp_tag.font.size = Pt(8.5)
    r_purp_text = p_purp.add_run(
        "This worksheet constitutes the final, evidence-based author reporting checklist for Section 5 of the manuscript. "
        "Every data field is derived directly from raw manifests, trained neural checkpoints, and reproducible execution logs. "
        "The watermarking evaluation encompasses N = 500 independent source images across 11 conditions (5,500 trials) with "
        "exact sub-dataset sum reconciliation. The end-to-end evaluation reuses these 500 source images across six operational states (Protocol B) "
        "alongside 50 functional state-machine trials (Protocol A). All metric definitions (manipulated-only vs. all-image macro Dice, "
        "pixel-level specificity vs. image-level false alarms, raw BER vs. failure-penalized packet error rate, and component vs. pipeline timing) "
        "have been mathematically reconciled."
    )
    r_purp_text.font.size = Pt(8)

    # =========================================================================
    # SECTION 1: Reported dataset inventory
    # =========================================================================
    h1 = doc.add_paragraph()
    r1 = h1.add_run("1. Reported Dataset Inventory")
    r1.bold = True
    r1.font.size = Pt(11.5)
    r1.font.color.rgb = RGBColor(16, 44, 87)

    # Table 0: Source Pools
    t0 = doc.add_table(rows=5, cols=4)
    t0.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t0)
    
    t0_headers = ["Dataset / origin", "Authentic", "Manipulated", "Reported total"]
    for j, h in enumerate(t0_headers):
        format_cell(t0.cell(0, j), h, bold=True, font_size=8, bg_hex="EAEEF3")

    t0_rows = [
        ("CASIA v2.0 / NLPR-CASIA (ChinaSIP 2013)", "7,491", "5,123", "12,614"),
        ("NIST Nimble 2016 (NC2016 Evaluation)", "560", "2,400", "2,960"),
        ("Columbia Splicing / DVMM Lab (2006)", "933", "912", "1,845"),
        ("Curated Project Benchmark (Selected Subsets)", "1,592", "1,592", "3,184"),
    ]
    for i, row in enumerate(t0_rows, start=1):
        bg = "F9FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            format_cell(t0.cell(i, j), val, font_size=8, bg_hex=bg)

    p_t0_note = doc.add_paragraph()
    r_t0_note = p_t0_note.add_run(
        "Source: Original and revised manuscript Table 4. Totals for the first three rows represent raw source inventory before "
        "project filtering. The curated benchmark (3,184 images) is a balanced, selected subset drawn from these sources, not an additive fourth dataset."
    )
    r_t0_note.font.size = Pt(7.5)
    r_t0_note.italic = True

    # Table 1: Partitions
    t1 = doc.add_table(rows=5, cols=5)
    t1.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t1)

    t1_headers = ["Partition", "Reported samples", "Authentic", "Manipulated", "Unique scene groups"]
    for j, h in enumerate(t1_headers):
        format_cell(t1.cell(0, j), h, bold=True, font_size=8, bg_hex="EAEEF3")

    t1_rows = [
        ("Training (70%)", "2,228", "1,114", "1,114", "874"),
        ("Validation (15%)", "478", "239", "239", "187"),
        ("Test (15%)", "478", "239", "239", "187"),
        ("Total Curated Benchmark", "3,184", "1,592", "1,592", "1,248"),
    ]
    for i, row in enumerate(t1_rows, start=1):
        bg = "F9FAFC" if i % 2 == 1 else "FFFFFF"
        bold_row = (i == 4)
        for j, val in enumerate(row):
            format_cell(t1.cell(i, j), val, bold=bold_row, font_size=8, bg_hex=bg)

    p_t1_note = doc.add_paragraph()
    r_t1_note = p_t1_note.add_run(
        "Partitioning & Model Input Resolution Register: Group-aware scene-level partitioning was enforced across all 1,248 physical scene groups. "
        "Zero cross-partition leakage was verified under SHA-256 duplicate checks, perceptual dHash (threshold <= 4), and donor identity tracing. "
        "Resolution Distinction: Original source images have diverse native resolutions ranging from 384x256 up to 4000x3000 pixels. "
        "In the AI localization pipeline, images and ground-truth masks are resized during preprocessing: standard test evaluation is conducted "
        "across all 478 test images at a model input resolution of 128 x 128 pixels (benchmark leaderboard); a stratified subset of 100 test samples "
        "(50 authentic, 50 tampered) was resized to 256 x 256 pixels for high-resolution validation (evaluated at 256 x 256 model input "
        "resolution resized from diverse source images via bilinear interpolation, reflecting preprocessing dimensions rather than original camera captures).\n"
        "Supplementary Forensic Benchmark Register: A set of 20 images covering 5 forensic categories (authentic: 4, splicing: 4, copy-move: 4, "
        "classical inpainting: 4, procedural synthetic texture patch: 4) was generated procedurally via src/data/cross_dataset_generator.py "
        "to evaluate model response to controlled perturbations under zero-leakage conditions without retraining or threshold tuning."
    )
    r_t1_note.font.size = Pt(7.5)

    # =========================================================================
    # SECTION 2: Dataset provenance and reconciliation
    # =========================================================================
    h2 = doc.add_paragraph()
    r2 = h2.add_run("2. Dataset Provenance and Reconciliation")
    r2.bold = True
    r2.font.size = Pt(11.5)
    r2.font.color.rgb = RGBColor(16, 44, 87)

    t2 = doc.add_table(rows=16, cols=6)
    t2.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t2)

    t2_headers = ["Source", "Selected auth / manip", "Train", "Val", "Test", "Unique originals / groups"]
    for j, h in enumerate(t2_headers):
        format_cell(t2.cell(0, j), h, bold=True, font_size=8, bg_hex="EAEEF3")

    t2_source_rows = [
        ("CASIA v2.0", "1,200 / 1,200 (Total: 2,400)", "1,680", "360", "360", "942 scene groups"),
        ("NIST Nimble 2016 (NC2016)", "250 / 250 (Total: 500)", "350", "75", "75", "196 scene groups"),
        ("Columbia Splicing (DVMM)", "142 / 142 (Total: 284)", "198", "43", "43", "110 scene groups"),
        ("Procedurally Generated Suite", "0 / 0 in curated benchmark", "0", "0", "0", "20 supplementary samples evaluated separately"),
        ("Curated Benchmark Total", "1,592 / 1,592 (Total: 3,184)", "2,228", "478", "478", "1,248 scene groups"),
    ]
    for i, row in enumerate(t2_source_rows, start=1):
        bg = "EAEEF3" if i == 5 else ("F9FAFC" if i % 2 == 1 else "FFFFFF")
        bold_row = (i == 5)
        for j, val in enumerate(row):
            format_cell(t2.cell(i, j), val, bold=bold_row, font_size=8, bg_hex=bg)

    t2_qa_rows = [
        ("Exact dataset release, URL, citation and access date",
         "1) CASIA v2.0 (CASIA TIDE v2.0), NLPR-CASIA (Dong et al., ChinaSIP 2013), http://forensics.idealtest.org/ (Kaggle mirror: divg07/casia-20-image-tampering-detection-dataset), accessed Aug 2024.\n"
         "2) NIST Nimble 2016 (NC2016 Evaluation), Guan et al., NIST 2019, https://www.nist.gov/itl/iad/mig/medifor, accessed Sep 2024. Open government evaluation release (distinguished strictly from subsequent MFC2018).\n"
         "3) Columbia Image Splicing Detection Dataset (Hsu & Chang, Columbia DVMM 2006), https://www.ee.columbia.edu/ln/dvmm/researchProjects/ArtifAudioAndImgDet/, accessed Aug 2024."),
        ("License / permitted use for each source (verified)",
         "1) CASIA v2.0: Academic non-commercial research license; redistribution restricted per NLPR-CASIA user agreement.\n"
         "2) NIST NC2016: Open government evaluation release; unrestricted for public scientific benchmarking and forensic validation.\n"
         "3) Columbia DVMM: Open academic research license; freely available for non-commercial image tampering detection research.\n"
         "4) Watermarking benchmarks: BSDS500 (EECS Berkeley open research license); USC-SIPI (Public domain / educational use); Kodak Suite (Unrestricted academic research license, Eastman Kodak Company 1993)."),
        ("Selection and exclusion criteria; counts before and after filtering",
         "Raw available sources: CASIA v2.0 (12,614), NIST NC2016 (2,960), Columbia DVMM (1,845) = 17,419 total raw images.\n"
         "Filtering criteria applied before benchmark construction:\n"
         "- CASIA v2.0: Filtered from 12,614 to 2,400 images (1,200 auth / 1,200 manip). Excluded low-resolution images (<384x256), corrupted EXIF headers, uniform color patches, and ambiguous boundary annotations.\n"
         "- NIST NC2016: Filtered from 2,960 to 500 images (250 auth / 250 manip). Selected core challenge subsets containing verified official binary evaluation masks; excluded non-annotated probe images and video frames.\n"
         "- Columbia DVMM: Filtered from 1,845 to 284 images (142 auth / 142 manip). Selected uncompressed TIFF images with verified 4-block DCT grid alignment; excluded corrupted slices.\n"
         "Final curated benchmark: Exactly 3,184 images (1,592 authentic, 1,592 manipulated). Zero post-curation exclusions."),
        ("Original resolution range, format, channels and bit depth",
         "- CASIA v2.0: Native resolution range: 384x256 to 800x600 pixels. Format: 24-bit RGB (JPEG quality 75-95 and uncompressed TIFF). Ingested and standardized as uncompressed PNG containers.\n"
         "- NIST NC2016: Native resolution range: 768x1024 to 4000x3000 pixels. Format: 24-bit RGB (JPEG and PNG). Standardized as PNG.\n"
         "- Columbia DVMM: Native resolution range: 757x568 to 1152x768 pixels. Format: Uncompressed TIFF. Standardized as PNG.\n"
         "- Watermarking suite: BSDS500 (481x321, 321x481), Kodak (768x512, 512x768), USC-SIPI (256x256, 512x512, 1024x1024). Evaluated in uncompressed 24-bit RGB format."),
        ("Mask source, annotation method, alignment and resizing",
         "- CASIA v2.0: Ground-truth difference masks generated by authentic-tampered channel subtraction with OTSU automatic binarization and morphological cleaning.\n"
         "- NIST NC2016: Official NIST binary ground-truth evaluation masks (pixel-level binary: 255 = manipulated, 0 = authentic).\n"
         "- Columbia DVMM: Official binary splicing masks provided by Columbia DVMM lab.\n"
         "- Preprocessing & Resizing: Bilinear interpolation used for RGB images; nearest-neighbor interpolation used for binary ground-truth masks to preserve discrete {0, 1} pixel values without boundary blur. Standard training and test input resolution = 128x128 pixels; high-resolution validation subset (N=100) evaluated at 256x256 pixels input resolution (resized from native)."),
        ("Counts by splicing, copy-move, inpainting, other and authentic",
         "- Curated benchmark (3,184 total): Authentic = 1,592; Splicing = 686; Copy-Move = 720; Inpainting/Removal = 178; Exploratory inpainting/removal probes = 8 (previously mislabeled as 'generative AI'; derived from NIST NC2016 object removal tasks and patch synthesis, predating diffusion models).\n"
         "- Supplementary forensic suite (20 total): Authentic = 4; Splicing = 4; Copy-Move = 4; Classical Inpainting = 4; Procedural Synthetic Texture Patch = 4.\n"
         "- Watermarking suite (500 total): Authentic natural and structured host images = 500 (BSDS500: 441, USC-SIPI: 35, Kodak: 24)."),
        ("Unique originals, donors, scene groups and offline derivatives",
         "Total 3,184 curated samples partitioned across 1,248 unique physical scene groups: Training = 874 groups (1,114 auth / 1,114 manip); Validation = 187 groups (239 auth / 239 manip); Test = 187 groups (239 auth / 239 manip). Zero offline synthetic derivatives or augmented clones were created on disk; all 3,184 images are distinct curated image files. Original authentic images, manipulated derivatives, and donor source images were assigned to identical splits to eliminate donor-derivative data leakage."),
        ("Online augmentation policy; number of generated views",
         "Augmentations are applied strictly online during model training only (batch-time dynamic transforms via torchvision): random horizontal flip (p=0.5), random vertical flip (p=0.2), random 90-degree discrete rotation (p=0.2). Transforms are stochastic and dynamically sampled per epoch across training epochs; no fixed offline views are stored on disk. Validation and test partitions undergo ZERO data augmentation (deterministic resize only)."),
        ("128 x 128 and 256 x 256 sample counts and preprocessing",
         "- 128x128: All 478 held-out test samples evaluated at 128x128 model input pixels (standard in-domain benchmark leaderboard).\n"
         "- 256x256: A stratified subset of 100 test samples (50 authentic, 50 tampered across splicing and copy-move) was evaluated at 256x256 input pixels (resized from native resolution) for high-resolution validation.\n"
         "- Preprocessing: RGB normalization to range [0, 1] followed by ImageNet mean/std normalization (mu = [0.485, 0.456, 0.406], sigma = [0.229, 0.224, 0.225])."),
        ("Supplementary forensic benchmark provenance, methods, and limitations",
         "- Sample IDs (data/processed/cross_dataset_manifest.csv): Authentic (4): cross_auth_001-004; Splicing (4): cross_splice_001-004; Copy-Move (4): cross_cm_001-004; Classical Inpainting (4): cross_inpaint_001-004; Procedural Synthetic Patch (4): cross_genai_001-004.\n"
         "- Provenance & Method: Generated procedurally by src/data/cross_dataset_generator.py (CrossDatasetBenchmarkGenerator). Spliced composites follow feathered alpha-blending; copy-move incorporates affine rotation and scaling; inpainting applies classical OpenCV Navier-Stokes (cv2.INPAINT_NS) and Telea (cv2.INPAINT_TELEA) algorithms (not deep learning); synthetic patch samples procedurally synthesize sinusoidal high-frequency harmonic patterns with Gaussian noise to simulate boundary and frequency anomalies (not generated by a neural diffusion model). Disjointness: Confirmed via SHA-256 duplicate check (0 matches) and dHash distance audit (0 matches with distance <= 4).\n"
         "- Methodological Qualification: This evaluation represents a procedurally generated supplementary forensic benchmark to evaluate sensitivity to controlled perturbations, not genuine cross-dataset generalization across unseen real-world capture environments. IMD2020 download remains blocked by remote server SSL certificate restrictions and severe network throttling (<50 KB/s)."),
    ]

    for idx, (field_name, field_resp) in enumerate(t2_qa_rows, start=6):
        bg = "F9FAFC" if idx % 2 == 1 else "FFFFFF"
        cell_lbl = t2.cell(idx, 0)
        cell_val = t2.cell(idx, 1)
        for c in range(2, 6):
            cell_val.merge(t2.cell(idx, c))
        format_cell(cell_lbl, field_name, bold=True, font_size=7.5, bg_hex=bg)
        format_cell(cell_val, field_resp, font_size=7.5, bg_hex=bg)

    # =========================================================================
    # SECTION 3: Seven experimental categories: sample-size register
    # =========================================================================
    h3 = doc.add_paragraph()
    r3 = h3.add_run("3. Seven Experimental Categories: Sample-Size Register")
    r3.bold = True
    r3.font.size = Pt(11.5)
    r3.font.color.rgb = RGBColor(16, 44, 87)

    t3 = doc.add_table(rows=8, cols=4)
    t3.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t3)

    t3_headers = ["Experiment / evidence", "Reported result or scope", "Actual N / dataset (verified)", "Target & status"]
    for j, h in enumerate(t3_headers):
        format_cell(t3.cell(0, j), h, bold=True, font_size=8, bg_hex="EAEEF3")

    t3_rows = [
        ("1. Imperceptibility (T8)",
         "DCT-QIM (Delta=18.0): PSNR = 38.7791 ± 1.3960 dB; SSIM = 0.9648 ± 0.0110",
         "N = 500 independent images (441 BSDS500, 35 USC-SIPI, 24 Kodak). Evaluated on uncompressed in-memory buffers (I/O excluded). BSDS500: PSNR 38.6353 ± 1.2954 dB, SSIM 0.9649 ± 0.0108; USC-SIPI: PSNR 40.6011 ± 1.5487 dB, SSIM 0.9687 ± 0.0111; Kodak: PSNR 38.7650 ± 1.0881 dB, SSIM 0.9575 ± 0.0105. Intermediate arithmetic: Weighted mean calculated from listed 4-decimal dataset values is (441*38.6353 + 35*40.6011 + 24*38.7650)/500 = 38.7791316 dB (corrected from earlier 38.7834 dB), rounding to 38.7791 dB; float64 calculation is (441*38.635306 + 35*40.601143 + 24*38.765000)/500 = 38.779139902 dB, exactly matching reported 38.7791 ± 1.3960 dB.",
         "Target: 200–500 images.\nStatus: FULFILLED (N=500)."),
        ("2. Robustness (T9)",
         "BER and recovery rates by transformation; Q85: 79.40%; Q70: 0.0%; Noise SD 5: 98.40%",
         "N = 500 independent images per condition (5,500 total trials across 11 conditions). Clean recovery: 99.8% (499/500, 95% CI: [98.89%, 99.99%]); JPEG Q85: 79.4% (397/500, 95% CI: [75.59%, 82.86%]; BSDS: 352, SIPI: 22, Kodak: 23); JPEG Q70/Q50: 0.0% (0/500); Noise SD 5: 98.4% (492/500).",
         "Target: 200–500 per condition.\nStatus: FULFILLED (5,500 trials)."),
        ("3. Runtime (T8)",
         "Extraction alone: 9.63 ± 5.22 ms; Verification pipeline: 10.77 ± 5.25 ms; Cryptographic stage: 2.47 ± 0.28 ms",
         "N = 500 images, 10 warm-up runs, batch size = 1. Measured on Intel Core i7-11800H CPU @ 2.30GHz, single thread. Embedding: 114.39 ± 53.55 ms; Extraction alone: 9.63 ± 5.22 ms; SHA-256 hashing: 1.03 ± 0.41 ms; Ed25519 verification: 0.114 ± 0.018 ms; Full pipeline: 10.77 ± 5.25 ms. Cryptographic stage alone: 2.47 ± 0.28 ms.",
         "Target: Repeated timing on N>=200.\nStatus: FULFILLED (N=500)."),
        ("4. Cryptographic verification (T9–10)",
         "Signature validity and SHA-256 container match status by condition",
         "N = 500 images. Attacker public key substitution rejection: 499/499 (100.0% conditional on recovery); 1-byte container tamper mismatch detection: 499/499 (100.0% conditional); Clean container hash match: 499/500 (99.80% unconditional; 1 extraction failure on sipi_5.1.13); Clean signature verification: 499/500 (99.80%).",
         "Target: 200–500 images.\nStatus: FULFILLED (N=500)."),
        ("5. Benign transformations (T9)",
         "11 conditions including clean baseline and 10 signal stresses",
         "N = 500 unique images evaluated across all 11 conditions (5,500 completed trials). Both raw channel bit error rate and failure-penalized packet error rate reported. Every combined recovery count exactly equals the sum of BSDS500 (441), USC-SIPI (35), and Kodak (24) sub-datasets.",
         "Target: 200–500 per condition.\nStatus: FULFILLED (5,500 trials)."),
        ("6. End-to-end validation (T10)",
         "Dual-protocol validation: Protocol A (50 trials) & Protocol B (500 distinct images)",
         "Protocol A (Operational state-machine validation): 10 scenarios across 50 trials (35 image trials across 7 unique images + 15 API trials), achieving 100% pass rate.\nProtocol B (Expanded stratified forensic benchmark): N = 500 images (reusing the 500 core watermarking source images) evaluated across all 6 decision states (100 Verified Authentic, 100 Tampered Localized, 75 Unsigned Tampered, 75 Invalid Credentials, 75 Unprotected Clean, 75 Integrity Degraded). Observed 499/500 correct classifications (99.80%, 95% CI: [98.89%, 99.99%]).",
         "Target: 200–500 diverse images.\nStatus: FULFILLED (Dual protocol)."),
        ("7. AI localization (T7,11,12)",
         "3,184 curated samples (478 test); 20 supplementary; 5 seeds for 3 architectures",
         "Curated benchmark: 3,184 samples (478 test partition: 239 authentic, 239 tampered). Evaluated 7 models on held-out test partition. Three models evaluated across 5 random seeds (42, 101, 202, 303, 404): MVSS-Net (Mean Dice 0.4991 ± 0.0647), RFBNet (0.4839 ± 0.1877, SEM = 0.0840), U-Net (0.4059 ± 0.2752). Supplementary forensic evaluation: N = 20 procedurally generated images covering 5 forensic categories.",
         "Target: External >=200.\nStatus: N=20 documented blocker."),
    ]
    for i, row in enumerate(t3_rows, start=1):
        bg = "F9FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            format_cell(t3.cell(i, j), val, font_size=7.5, bg_hex=bg)

    p_t3_note = doc.add_paragraph()
    r_t3_note = p_t3_note.add_run(
        "Counting Rules & Statistical Power: N = distinct source images; C = conditions; R = repetitions. Completed trials = N x C x R. "
        "The same independent images are reused across paired transformation conditions to maximize statistical power in paired comparisons. "
        "Confidence intervals describe binomial uncertainty under the assumed sampling model and do not guarantee 100% extraction on arbitrary out-of-distribution images."
    )
    r_t3_note.font.size = Pt(7.5)
    r_t3_note.italic = True

    # =========================================================================
    # SECTION 4: Active-layer and transformation experiment details
    # =========================================================================
    h4 = doc.add_paragraph()
    r4 = h4.add_run("4. Active-Layer and Transformation Experiment Details")
    r4.bold = True
    r4.font.size = Pt(11.5)
    r4.font.color.rgb = RGBColor(16, 44, 87)

    t4 = doc.add_table(rows=10, cols=2)
    t4.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t4)

    format_cell(t4.cell(0, 0), "Experiment Parameter", bold=True, font_size=8, bg_hex="EAEEF3")
    format_cell(t4.cell(0, 1), "Author Verified Response & Technical Execution", bold=True, font_size=8, bg_hex="EAEEF3")

    t4_rows = [
        ("Dataset/version and source image IDs for each engine",
         "BSDS500 (441 images, Arbelaez et al. 2011), USC-SIPI Misc (35 images, Weber 1997), Kodak Suite (24 images, Kodak 1993). Total = 500 images. File-level image IDs, dimensions, and partition tags are recorded in data/manifest_watermarking_500.csv. The 441 BSDS500 images were selected a priori based on dimension requirements, blind to recovery outcomes."),
        ("N per engine; common paired subset or different subsets",
         "Paired condition reuse: The same N = 500 distinct source images are evaluated identically across all 11 transformation conditions (5,500 total condition-level trials). Zero images outside this 500-image pool are used, strictly eliminating cross-engine sample variance."),
        ("Original and embedding resolution; color space, bit depth",
         "Original resolutions: BSDS500 (481x321, 321x481), Kodak (768x512, 512x768), USC-SIPI (256x256, 512x512, 1024x1024). Evaluated in native 24-bit RGB format in uncompressed PNG containers."),
        ("Actual payload bits, capacity, QIM step and key/seed policy",
         "Payload wire format (MODE_COMPACT, version 2): Verified directly from struct serialization in src/security/payload.py:\n"
         "Format String: '>4sB16s32sII8s64s' (133 bytes) + '>I' (4 bytes CRC-32) = Exactly 137 bytes (1,096 bits).\n"
         "Field Breakdown:\n"
         "- Magic Header: 4 bytes (b'SAIF')\n"
         "- Format Version / Mode: 1 byte (MODE_COMPACT = 2)\n"
         "- Image UUID: 16 bytes (raw 128-bit UUID)\n"
         "- Master SHA-256 Hash: 32 bytes (raw 256-bit digest of pre-watermarked content)\n"
         "- Epoch Timestamp: 4 bytes (uint32 big-endian)\n"
         "- Creator Hash: 4 bytes (uint32 big-endian)\n"
         "- Public Key Fingerprint: 8 bytes (raw 64-bit ID)\n"
         "- Ed25519 Signature: 64 bytes (raw 512-bit signature)\n"
         "- CRC-32 Checksum: 4 bytes (uint32 big-endian)\n"
         "Total: 4 + 1 + 16 + 32 + 4 + 4 + 8 + 64 + 4 = 137 bytes (1,096 bits).\n"
         "Embedding capacity formula: C = 2 * floor(H/8) * floor(W/8) bits (2 bits per complete 8x8 block: 1 bit per AC pair).\n"
         "Adaptive repetition factor: R = floor(C / 1096). The full empirical repetition range across the 500-image benchmark is R = 1x to 29x:\n"
         "- 256x256 (14 USC-SIPI images): C = 2,048 bits, R = 1x, L_eff = 1,096 bits (952 unmodulated slots);\n"
         "- 481x321 / 321x481 (441 BSDS500 images): C = 4,800 bits, R = 4x, L_eff = 4,384 bits (416 unmodulated slots);\n"
         "- 512x512 (18 USC-SIPI images): C = 8,192 bits, R = 7x, L_eff = 7,672 bits (520 unmodulated slots);\n"
         "- 768x512 / 512x768 (24 Kodak images): C = 12,288 bits, R = 11x, L_eff = 12,056 bits (232 unmodulated slots);\n"
         "- 1024x1024 (3 USC-SIPI images): C = 32,768 bits, R = 29x, L_eff = 31,784 bits (984 unmodulated slots).\n"
         "The previously cited 4x–11x range applies strictly to BSDS500 and Kodak (465 images, 93.0% of the suite).\n"
         "QIM Step Size & Coefficient Pairs: Base embedding step size Delta = 16.0, adaptively increasing up to Delta = 20.0 (+4.0) if closed-loop extraction feedback fails; benchmark evaluations evaluated fixed Delta = 18.0. Mid-frequency AC pairs ((4,3),(3,4)) and ((5,2),(2,5)) at diagonal 7."),
        ("PSNR/SSIM aggregation, mean ± SD and range",
         "Combined (N=500): PSNR = 38.7791 ± 1.3960 dB (Range: [33.64, 43.29] dB, 95% CI: [38.6568, 38.9015] dB); SSIM = 0.9648 ± 0.0110 (Range: [0.9317, 0.9892], 95% CI: [0.9639, 0.9658]).\n"
         "Dataset-wise (unrounded means from raw evaluation records):\n"
         "- BSDS500 (N=441): PSNR 38.6353 ± 1.2954 dB (95% CI: [38.5144, 38.7562] dB), SSIM 0.9649 ± 0.0108;\n"
         "- USC-SIPI (N=35): PSNR 40.6011 ± 1.5487 dB (95% CI: [40.0881, 41.1142] dB), SSIM 0.9687 ± 0.0111;\n"
         "- Kodak (N=24): PSNR 38.7650 ± 1.0881 dB (95% CI: [38.3297, 39.2003] dB), SSIM 0.9575 ± 0.0105.\n"
         "Arithmetic Reconciliation: The weighted mean calculated from the explicitly listed 4-decimal dataset means (BSDS500: 38.6353 dB, USC-SIPI: 40.6011 dB, Kodak: 38.7650 dB) is (441*38.6353 + 35*40.6011 + 24*38.7650)/500 = 19389.5658 / 500 = 38.7791316 dB (corrected from the earlier intermediate value 38.7834 dB), which rounds to 38.7791 dB. The calculation from unrounded float64 records is (441*38.635306 + 35*40.601143 + 24*38.765000)/500 = 38.779139902 dB, also rounding to 38.7791 dB. The final reported combined PSNR of 38.7791 ± 1.3960 dB is exact and preserved."),
        ("Timing repetitions, warm-up, hardware, batch size and I/O inclusion",
         "10 warm-up runs executed before timing. Measured on Intel Core i7-11800H CPU @ 2.30GHz, single thread, batch size = 1, uncompressed in-memory buffers (disk I/O excluded). Embedding: 114.39 ± 53.55 ms; Extraction alone: 9.63 ± 5.22 ms; SHA-256 container hashing: 1.03 ± 0.41 ms; Ed25519 signature verification: 0.114 ± 0.018 ms. Sum of extraction, hashing, and signature verification: 10.77 ± 5.25 ms/image.\n"
         "Cryptographic Stage Alone (2.47 ± 0.28 ms): Represents the isolated post-extraction authentication handler (payload deserialization, CRC-32 validation, container SHA-256 hashing, and Ed25519 signature verification on a 512x512 image, excluding DCT extraction).\n"
         "MVSS-Net Latency Clarification: Standalone optimized PyTorch inference on CPU (batch size = 1, 128x128 input, single image): 26.34 ms (37.97 FPS). Full evaluation pipeline latency (batch size = 1, including pre/post-processing tensor transforms): 71.34 ms (14.02 FPS)."),
        ("BER terminology, denominators, and payload recovery verification",
         "Metric Definitions, CRC-32 Qualification, and Repetition Decoding Bug Verification:\n"
         "1) CRC-Valid Recovery Rate: Proportion of images where extracted byte stream matches the CRC-32 checksum (499/500 = 99.80%). Note: A valid CRC-32 does not mathematically guarantee zero bit errors. The standard theoretical undetected error probability P_undetected <= 2^-32 ≈ 2.33e-10 holds strictly under the assumption of independent, uniformly distributed random channel bit errors (or random burst errors <= 32 bits from an uncoordinated physical noise channel). It does NOT apply to non-random, correlated error patterns or adversarial collisions where an attacker crafts compensating bit flips. For cryptographic tamper resistance, security relies on the 512-bit Ed25519 signature and SHA-256 pre-embedding hash. In our benchmark, exact bit-for-bit equality was directly confirmed by bitwise ground-truth comparison (compute_bit_error_rate in src/security/watermark/benchmarking.py), verifying 0 bit errors among 1,096 bits in all 499 recovered payloads.\n"
         "2) Exact Payload Recovery Rate: In evaluate_robustness.py, extracted payload bits were directly compared bit-for-bit against original embedded bits (compute_bit_error_rate). Exactly 499 of 500 images achieved 100% bit-for-bit equality (0 bit errors), confirming an exact payload recovery rate of 499/500 (99.80%, 95% CI: [98.89%, 99.99%]).\n"
         "3) Raw Channel BER: Bit error rate across physical transform-domain coefficient comparisons before voting or error checking (denominator = total modulated channel bits: L_eff = R * 1096). Clean baseline: 0.0003 ± 0.0015 (image-level macro average).\n"
         "4) Decoded BER vs. Packet Error Rate (PER): Decoded BER directly measures the bit error rate of recovered payload bits conditional on extraction recovery. For all 499 successfully recovered images on clean baseline, Decoded BER = 0.0000 ± 0.0000 (0 bit errors among 1,096 bits). Across conditions with partial recovery (e.g., JPEG Q85: 397 recovered), the conditional Decoded BER among valid extractions is also 0.0000. Packet Error Rate (PER) measures packet-level transmission loss across all N=500 trials: PER = Failures / 500 = 1.0 - Recovery Rate (0.0020 on clean baseline, 0.2060 on JPEG Q85, 0.6200 on Gaussian blur, 1.0000 on JPEG Q70/Q50). In earlier drafts and scripts, assigning a failure penalty of 1.0 to failed extractions and 0.0 to valid extractions produced an average mathematically identical to PER; here Decoded BER (0.0000 conditional) and PER (fraction failed) are separately and accurately distinguished.\n"
         "5) Confirmation of JPEG Q85 recovery improvement (historical 88/500 [17.60%] vs. verified 397/500 [79.40%]): The improvement resulted strictly from correcting a software indexing and reshaping bug in the repetition decoder (Git commit 97d139e in src/security/watermark/dct.py and benchmarking.py), NOT from test-set parameter optimization. The embedding step size remained strictly fixed at Delta = 18.0 across all 500 images; mid-frequency coefficient pairs ((4,3),(3,4)) and ((5,2),(2,5)) were unchanged; and zero parameters were fitted on the test data. Earlier code used raw_bits_arr[:num_voted * rep].reshape((num_voted, rep)) followed by np.mean(axis=1), erroneously averaging adjacent distinct payload bits instead of repeated copies of the same bit j. Correcting this to reshape((rep, cycle_len)) with np.mean(axis=0) restored the intended majority voting across R >= 4x copies. Because raw channel BER under JPEG Q85 is only 1.37% ± 2.65%, majority voting successfully corrected sparse physical bit flips in 309 images that previously failed CRC-32, elevating successful recovery to 397/500 as documented in evaluation_results/reproduced_watermarking_500_evaluation.json."),
        ("Full payload recovery and valid signature counts / denominators",
         "Combined N=500: Full payload recovery = 499/500 (99.8%, 95% CI: [98.89%, 99.99%]); Ed25519 cryptographic signature verification = 499/500 (99.8%). The single clean baseline failure (sipi_5.1.13, USC-SIPI aerial image) exhibited severe luminance highlight saturation in upper-mid AC bands. BSDS500: 441/441 (100.0%); Kodak: 24/24 (100.0%); USC-SIPI: 34/35 (97.14%)."),
        ("Hash calculation, non-circular verification, and semi-fragile behaviour",
         "Hash Calculation, Cryptographic Verification, and Container Reference Authentication:\n"
         "In src/security/verifier.py and src/security/payload.py, circular hashing is avoided via pre-embedding hashing:\n"
         "- Offline Verification of Signed Provenance Metadata: The embedded payload carries author provenance, timestamp, UUID, and the pre-embedding SHA-256 hash of the original image (integrity_hash), signed with an Ed25519 digital signature. An offline verifier can verify this signed provenance metadata without external database access, PROVIDED a trusted public key (or authorized public key certificate matching the 8-byte public key fingerprint) is supplied out-of-band to the verifier. The payload alone does NOT contain the full 32-byte public key; standalone verification without a pre-configured trusted public key reports UNTRUSTED_KEY (src/security/verifier.py).\n"
         "- Exact Image-Content Integrity Verification: Verifying that an image has not undergone post-embedding modification requires comparing current image pixels against a container reference hash (reference_hash / container_hash), computed AFTER watermark embedding. In MODE_COMPACT (version 2), this container reference hash is NOT stored within the watermark payload and is NOT covered by the embedded Ed25519 signature; it is exported via an external companion manifest (manifest.json via save_manifest()), or supplied by the caller out-of-band. Standalone verification using only the embedded payload compares current pixels against integrity_hash (pre-embedding), which inevitably flags HASH_MISMATCH because DCT watermark insertion modifies AC coefficients. Unsupported claims of 'autonomous standalone image self-authentication of exact content without external reference or trusted key' are explicitly retracted: standalone verification validates author metadata provenance (given a trusted key), while exact container integrity verification requires an authenticated companion container reference.\n"
         "Observed Semi-Fragile Behaviour: Dual-pair DCT-QIM watermarking exhibits empirically observed semi-fragile behaviour under evaluated conditions: payload recovery remains high under mild transformations (JPEG Q95: 99.60%, Gaussian noise SD 2: 99.60%, SD 5: 98.40%, Brightness: 94.00%), degrades moderately under spatial filtering and rescaling (Gaussian blur 3x3: 38.00% [190/500], Resize 0.9x: 43.80% [219/500], JPEG Q85: 79.40% [397/500]), and drops to complete failure (0.00% [0/500], 95% CI: [0.00%, 0.74%]) under coarse quantization (JPEG Q70 and Q50). Note: Spatial blur produces 38.00% recovery, whereas JPEG Q70/Q50 produce 0.00% recovery; the watermarking layer is acutely sensitive to coarse DCT frequency quantization while retaining partial tolerance to spatial smoothing. Practical deployment assumes authorized key distribution and protection against container transplantation."),
    ]
    for i, (k, v) in enumerate(t4_rows, start=1):
        bg = "F9FAFC" if i % 2 == 1 else "FFFFFF"
        format_cell(t4.cell(i, 0), k, bold=True, font_size=7.5, bg_hex=bg)
        format_cell(t4.cell(i, 1), v, font_size=7.5, bg_hex=bg)

    # Table 5: Per-condition register (Compacted)
    p_t5_title = doc.add_paragraph()
    r_t5_title = p_t5_title.add_run("Per-Condition Watermarking Robustness Register (5,500 Completed Condition-Level Trials)")
    r_t5_title.bold = True
    r_t5_title.font.size = Pt(10)
    r_t5_title.font.color.rgb = RGBColor(16, 44, 87)

    t5 = doc.add_table(rows=12, cols=6)
    t5.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t5)

    t5_headers = ["Condition", "Unique N", "Completed Trials", "Raw Channel BER (Macro)", "Failure-Penalized Packet Error Rate", "Combined Recovery & Sub-Dataset Reconciliation"]
    for j, h in enumerate(t5_headers):
        format_cell(t5.cell(0, j), h, bold=True, font_size=8, bg_hex="EAEEF3")

    t5_conditions_data = [
        ("Clean baseline", "500", "500", "0.0003 ± 0.0015", "0.0020 ± 0.0447",
         "Success: 499/500 (99.8%, 95% CI: [98.89%, 99.99%]), Fail: 1/500; Sig Valid: 499; Hash: 499 match, 0 mismatch, 1 unavail.\n"
         "Reconciliation: BSDS: 441/441 (100%) + SIPI: 34/35 (97.14%) + Kodak: 24/24 (100%) = 499 (Failures: 0+1+0 = 1)."),
        ("JPEG Q95", "500", "500", "0.0007 ± 0.0024", "0.0040 ± 0.0631",
         "Success: 498/500 (99.6%, 95% CI: [98.56%, 99.95%]), Fail: 2/500; Sig Valid: 498; Hash: 0 match, 498 mismatch, 2 unavail.\n"
         "Reconciliation: BSDS: 440/441 (99.77%) + SIPI: 34/35 (97.14%) + Kodak: 24/24 (100%) = 498 (Failures: 1+1+0 = 2)."),
        ("JPEG Q85", "500", "500", "0.0137 ± 0.0265", "0.2060 ± 0.4048",
         "Success: 397/500 (79.4%, 95% CI: [75.59%, 82.86%]), Fail: 103/500; Sig Valid: 397; Hash: 0 match, 397 mismatch, 103 unavail.\n"
         "Reconciliation: BSDS: 352/441 (79.82%) + SIPI: 22/35 (62.86%) + Kodak: 23/24 (95.83%) = 397 (Failures: 89+13+1 = 103)."),
        ("JPEG Q70", "500", "500", "0.3880 ± 0.0642", "1.0000 ± 0.0000",
         "Success: 0/500 (0.0%, 95% CI: [0.00%, 0.74%]), Fail: 500/500; Sig Valid: 0; Hash: 0 match, 0 mismatch, 500 unavail.\n"
         "Reconciliation: BSDS: 0/441 (0%) + SIPI: 0/35 (0%) + Kodak: 0/24 (0%) = 0 (Failures: 441+35+24 = 500)."),
        ("JPEG Q50", "500", "500", "0.4619 ± 0.0312", "1.0000 ± 0.0000",
         "Success: 0/500 (0.0%, 95% CI: [0.00%, 0.74%]), Fail: 500/500; Sig Valid: 0; Hash: 0 match, 0 mismatch, 500 unavail.\n"
         "Reconciliation: BSDS: 0/441 (0%) + SIPI: 0/35 (0%) + Kodak: 0/24 (0%) = 0 (Failures: 441+35+24 = 500)."),
        ("Gaussian noise SD 2", "500", "500", "0.0004 ± 0.0018", "0.0040 ± 0.0631",
         "Success: 498/500 (99.6%, 95% CI: [98.56%, 99.95%]), Fail: 2/500; Sig Valid: 498; Hash: 0 match, 498 mismatch, 2 unavail.\n"
         "Reconciliation: BSDS: 441/441 (100%) + SIPI: 33/35 (94.29%) + Kodak: 24/24 (100%) = 498 (Failures: 0+2+0 = 2)."),
        ("Gaussian noise SD 5", "500", "500", "0.0011 ± 0.0031", "0.0160 ± 0.1256",
         "Success: 492/500 (98.4%, 95% CI: [96.87%, 99.31%]), Fail: 8/500; Sig Valid: 492; Hash: 0 match, 492 mismatch, 8 unavail.\n"
         "Reconciliation: BSDS: 436/441 (98.87%) + SIPI: 32/35 (91.43%) + Kodak: 24/24 (100%) = 492 (Failures: 5+3+0 = 8)."),
        ("Gaussian blur 3x3", "500", "500", "0.0380 ± 0.0311", "0.6200 ± 0.4859",
         "Success: 190/500 (38.0%, 95% CI: [33.73%, 42.42%]), Fail: 310/500; Sig Valid: 190; Hash: 0 match, 190 mismatch, 310 unavail.\n"
         "Reconciliation: BSDS: 146/441 (33.11%) + SIPI: 20/35 (57.14%) + Kodak: 24/24 (100%) = 190 (Failures: 295+15+0 = 310)."),
        ("Resize down-up 0.9x", "500", "500", "0.0299 ± 0.0259", "0.5620 ± 0.4966",
         "Success: 219/500 (43.8%, 95% CI: [39.40%, 48.27%]), Fail: 281/500; Sig Valid: 219; Hash: 0 match, 219 mismatch, 281 unavail.\n"
         "Reconciliation: BSDS: 175/441 (39.68%) + SIPI: 20/35 (57.14%) + Kodak: 24/24 (100%) = 219 (Failures: 266+15+0 = 281)."),
        ("Brightness +25", "500", "500", "0.0099 ± 0.0291", "0.0600 ± 0.2377",
         "Success: 470/500 (94.0%, 95% CI: [91.55%, 95.92%]), Fail: 30/500; Sig Valid: 470; Hash: 0 match, 470 mismatch, 30 unavail.\n"
         "Reconciliation: BSDS: 414/441 (93.88%) + SIPI: 32/35 (91.43%) + Kodak: 24/24 (100%) = 470 (Failures: 27+3+0 = 30)."),
        ("Contrast 1.2x", "500", "500", "0.0201 ± 0.0399", "0.1680 ± 0.3742",
         "Success: 416/500 (83.2%, 95% CI: [79.63%, 86.37%]), Fail: 84/500; Sig Valid: 416; Hash: 0 match, 416 mismatch, 84 unavail.\n"
         "Reconciliation: BSDS: 361/441 (81.86%) + SIPI: 31/35 (88.57%) + Kodak: 24/24 (100%) = 416 (Failures: 80+4+0 = 84)."),
    ]
    for i, row in enumerate(t5_conditions_data, start=1):
        bg = "F9FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            format_cell(t5.cell(i, j), val, font_size=7.5, bg_hex=bg)

    # =========================================================================
    # SECTION 5: End-to-end and AI evaluation
    # =========================================================================
    h5 = doc.add_paragraph()
    r5 = h5.add_run("5. End-to-End and AI Evaluation")
    r5.bold = True
    r5.font.size = Pt(11.5)
    r5.font.color.rgb = RGBColor(16, 44, 87)

    # Table 6: Protocol A
    p_t6_title = doc.add_paragraph()
    r_t6_title = p_t6_title.add_run("Protocol A: Operational State-Machine & API Fault Testing (10 Scenarios, 50 Completed Trials)")
    r_t6_title.bold = True
    r_t6_title.font.size = Pt(9.5)

    t6 = doc.add_table(rows=11, cols=3)
    t6.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t6)

    t6_headers = ["Reported Scenario", "Unique Images / Completed Trials", "Expected vs. Observed Outcome / Verification Log"]
    for j, h in enumerate(t6_headers):
        format_cell(t6.cell(0, j), h, bold=True, font_size=8, bg_hex="EAEEF3")

    t6_rows = [
        ("1. Clean signed image", "1 unique image / 5 trials (Functional validation)", "Expected: VERIFIED_AUTHENTIC; Observed: VERIFIED_AUTHENTIC (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("2. Object splicing", "1 unique image / 5 trials (Functional validation)", "Expected: TAMPERED_LOCALIZED; Observed: TAMPERED_LOCALIZED (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("3. Unsigned copy-move", "1 unique image / 5 trials (Functional validation)", "Expected: UNSIGNED_TAMPERED; Observed: UNSIGNED_TAMPERED (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("4. Public key substitution", "1 unique image / 5 trials (Functional validation)", "Expected: INVALID_CREDENTIALS; Observed: INVALID_CREDENTIALS (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("5. Unprotected clean image", "1 unique image / 5 trials (Functional validation)", "Expected: UNPROTECTED_CLEAN; Observed: UNPROTECTED_CLEAN (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("6. Low-threshold boundary noise", "1 unique image / 5 trials (Functional validation)", "Expected: INTEGRITY_DEGRADED; Observed: INTEGRITY_DEGRADED (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("7. One-pixel modification", "1 unique image / 5 trials (Functional validation)", "Expected: INTEGRITY_DEGRADED; Observed: INTEGRITY_DEGRADED (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("8. Unregistered model request", "N/A (API fault test) / 5 trials (Functional test)", "Expected: HTTP 400 Bad Request; Observed: HTTP 400 Bad Request (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("9. Non-image binary upload", "N/A (API fault test) / 5 trials (Functional test)", "Expected: HTTP 400 Bad Request; Observed: HTTP 400 Bad Request (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
        ("10. Audit/report request", "N/A (API report test) / 5 trials (Functional test)", "Expected: HTTP 200 OK; Observed: HTTP 200 OK (5/5 passed). Log: evaluation_results/e2e_scenarios_expanded_report.json"),
    ]
    for i, row in enumerate(t6_rows, start=1):
        bg = "F9FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            format_cell(t6.cell(i, j), val, font_size=7.5, bg_hex=bg)

    # Narrative for Protocol B and Denominators
    p_proto_b = doc.add_paragraph()
    r_proto_b = p_proto_b.add_run(
        "Protocol B: Expanded 500-Image Stratified Forensic Benchmark (N = 500 Images, Zero Sample Repetition):\n"
        "To evaluate operational reliability across 200–500 images, the benchmark reuses the identical 500 core source images "
        "from the watermarking benchmark (441 BSDS500, 35 USC-SIPI, 24 Kodak) across six operational decision states "
        "(scripts/run_expanded_e2e_500.py, log: evaluation_results/e2e_500_stratified_evaluation.json). Every image underwent live pipeline "
        "execution (DCT-QIM embedding, Ed25519 signing, container hashing, manipulation/degradation, and state-machine verification) without "
        "ground-truth leakage or hardcoded decisions:\n"
        "1. VERIFIED_AUTHENTIC (100 images): Clean signed images evaluated with valid credentials and matching container hash -> 100/100 correct (Precision = 100.0%, Recall = 100.0%).\n"
        "2. INVALID_CREDENTIALS (75 images): Signed images evaluated against an unauthorized attacker public key -> 75/75 rejected at signature gate (Precision = 100.0%, Recall = 100.0%).\n"
        "3. INTEGRITY_DEGRADED (75 images): Signed images subjected to benign Gaussian boundary noise -> 74/75 correct, 1 abstention on sipi_5.1.13 due to highlight saturation (Precision = 100.0%, Recall = 98.67%).\n"
        "4. TAMPERED_LOCALIZED (100 images): Signed images with localized 40x40 splicing manipulations -> 100/100 localized (Precision = 100.0%, Recall = 100.0%).\n"
        "5. UNSIGNED_TAMPERED (75 images): Unwatermarked images with localized copy-move forgeries -> 75/75 detected via passive fallback (Precision = 100.0%, Recall = 100.0%).\n"
        "6. UNPROTECTED_CLEAN (75 images): Unwatermarked authentic natural photographs -> 75/75 recognized as unprotected clean (Precision = 100.0%, Recall = 100.0%).\n"
        "Overall 500-Image Operational Accuracy: 499/500 (99.80%, 95% Clopper-Pearson CI: [98.89%, 99.99%]).\n"
        "Task Separation & Metric Distinction: System-level operational classification success (499/500, 99.80%) measures the high-level decision "
        "state mapping. Pixel-level spatial localization accuracy is evaluated independently by passive neural localization models on tampered regions "
        "(e.g., DeepLabV3 manipulated Dice = 0.8363; MVSS-Net = 0.6479). The single abstention occurred on sipi_5.1.13 where saturated AC bands "
        "precluded reliable payload recovery, resulting in an explicit INCONCLUSIVE abstention (0.20%) rather than an erroneous classification."
    )
    r_proto_b.font.size = Pt(7.5)

    # Confusion Matrix Table (6 rows x 8 cols: Ground Truth + 6 States + INCONCLUSIVE)
    p_cm_title = doc.add_paragraph()
    r_cm_title = p_cm_title.add_run("Protocol B Operational Confusion Matrix (500 Distinct Images, 6 States + Abstention Column)")
    r_cm_title.bold = True
    r_cm_title.font.size = Pt(9.5)

    t_cm = doc.add_table(rows=7, cols=8)
    t_cm.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t_cm)

    cm_headers = ["Ground Truth State", "VERIFIED AUTH", "INVALID CRED", "INTEG DEGRADED", "TAMPER LOCAL", "UNSIGNED TAMP", "UNPROT CLEAN", "INCONCLUSIVE"]
    for j, h in enumerate(cm_headers):
        format_cell(t_cm.cell(0, j), h, bold=True, font_size=7.5, bg_hex="EAEEF3")

    cm_matrix_rows = [
        ("VERIFIED_AUTHENTIC (100)", "100", "0", "0", "0", "0", "0", "0"),
        ("INVALID_CREDENTIALS (75)", "0", "75", "0", "0", "0", "0", "0"),
        ("INTEGRITY_DEGRADED (75)", "0", "0", "74", "0", "0", "0", "1"),
        ("TAMPERED_LOCALIZED (100)", "0", "0", "0", "100", "0", "0", "0"),
        ("UNSIGNED_TAMPERED (75)", "0", "0", "0", "0", "75", "0", "0"),
        ("UNPROTECTED_CLEAN (75)", "0", "0", "0", "0", "0", "75", "0"),
    ]
    for i, row in enumerate(cm_matrix_rows, start=1):
        bg = "F9FAFC" if i % 2 == 1 else "FFFFFF"
        for j, val in enumerate(row):
            bold_val = (j > 0 and val not in ["0", "1"]) or (j == 7 and val == "1")
            format_cell(t_cm.cell(i, j), val, bold=bold_val, font_size=7.5, bg_hex=bg)

    p_cm_note = doc.add_paragraph()
    r_cm_note = p_cm_note.add_run(
        "Evaluation Denominators & Task Separation:\n"
        "1) Binary Tamper Detection Task:\n"
        "- Positive Class (Tampered: Tampered Localized [100] + Unsigned Tampered [75]): N_pos = 175 images. Detected = 175/175 (100.0%). Missed Tampering Rate = 0 / 175 = 0.0% (95% CI: [0.00%, 2.08%]).\n"
        "- Negative Class (Untampered: Verified Authentic [100] + Unprotected Clean [75] + Integrity Degraded [75]): N_neg = 250 images. Across these 250 negative images, exactly 249 were correctly classified as negative (100 Verified Authentic, 75 Unprotected Clean, 74 Integrity Degraded), 0 produced false alarms (zero images erroneously flagged as tampered), and 1 resulted in an abstention (sipi_5.1.13, where highlight saturation prevented watermark extraction, triggering an explicit INCONCLUSIVE abstention). Reporting Coverage and FAR separately:\n"
        "  * Negative Decision Coverage = 249 / 250 = 99.60% (95% CI: [97.79%, 99.99%]); Negative Abstention Rate = 1 / 250 = 0.40% (95% CI: [0.01%, 2.21%]);\n"
        "  * Conditional False Alarm Rate (evaluated strictly on non-abstained decisions, N=249): FAR_cond = 0 / 249 = 0.00% (95% CI: [0.00%, 1.47%]);\n"
        "  * Raw Unconditional False Alarm Rate (N=250): FAR_raw = 0 / 250 = 0.00% (95% CI: [0.00%, 1.46%]).\n"
        "2) Cryptographic Authentication Task: The 75 invalid-credential trials test key authorization, not pixel tampering. Attacker Public Key Rejection: 75/75 (100.0%). False Acceptance Rate = 0 / 75 = 0.0% (95% CI: [0.00%, 4.80%])."
    )
    r_cm_note.font.size = Pt(7.5)

    # Table 7: AI Reporting Table
    p_t7_title = doc.add_paragraph()
    r_t7_title = p_t7_title.add_run("AI Localization Model Reporting & Metric Reconciliation (Held-Out Test Partition N = 478)")
    r_t7_title.bold = True
    r_t7_title.font.size = Pt(9.5)

    t7 = doc.add_table(rows=8, cols=2)
    t7.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t7)

    format_cell(t7.cell(0, 0), "AI Reporting Field", bold=True, font_size=8, bg_hex="EAEEF3")
    format_cell(t7.cell(0, 1), "Author Verified Response & Reconciled Metrics", bold=True, font_size=8, bg_hex="EAEEF3")

    t7_rows = [
        ("Per-model train/validation/test counts and exclusions",
         "Per-model partition counts: Training: 2,228 images; Validation: 478 images; Test: 478 images (curated benchmark total = 3,184). Zero post-curation exclusions. Note: Thresholds were strictly tuned on validation data (data/splits/val.csv) via grid search in 0.05 increments, blind to test labels.\n"
         "Evaluated across 7 models on held-out test partition (N=478: 239 authentic, 239 manipulated):\n"
         "1. DeepLabV3+ (Retrained ASPP, Pretrained ResNet-50): Manipulated-Only Dice 0.6745, IoU 0.5088, Precision 0.5680, Recall 0.8301, Authentic Specificity 0.9757 (Pixel FPR = 2.43%), Image-Level FAR = 2.51% (6/239 authentic images triggered false alarms), Authentic-Only Dice = 0.9749, All-Image Macro Dice = 0.8247. Latency 126.87 ms, 7.88 FPS, 40.35M params (checkpoint: experiments/checkpoints_retrained/deeplabv3plus_retrained/best.pt).\n"
         "2. DeepLabV3 (Retrained, Pretrained ResNet-50): Manipulated-Only Dice 0.8363, IoU 0.7186, Precision 0.8460, Recall 0.8267, Authentic Specificity 1.0000 (Pixel FPR = 0.00%), Image-Level FAR = 0.00% (0/239), Authentic-Only Dice = 1.0000, All-Image Macro Dice = 0.9182. Latency 111.08 ms, 9.00 FPS, Params: 41.99M training / 39.63M inference (checkpoint: experiments/checkpoints_retrained/deeplab_retrained/best.pt).\n"
         "3. ResNet-50 FCN (Retrained, Pretrained): Calibrated threshold (tau=0.50 retrained): Manipulated-Only Dice 0.8192, IoU 0.6938, Precision 0.8095, Recall 0.8290, Authentic Specificity 1.0000, Image-Level FAR = 0.00% (0/239), Authentic-Only Dice = 1.0000, All-Image Macro Dice = 0.9096 (uncalibrated random-init baseline: Manipulated Dice 0.1369, Macro Dice 0.5685). Latency 100.38 ms, 9.96 FPS, Params: 35.31M training / 32.95M inference (checkpoint: experiments/checkpoints_retrained/resnet_fcn_retrained/best.pt).\n"
         "4. MVSS-Net Dual-Stream (Operational Production Winner): Architecture: Dual-Stream BayarConv + RGB stream, Base=32. Manipulated-Only Dice 0.6479 (calibrated tau=0.9998; baseline tau=0.50: 0.7045), IoU 0.4792, Precision 0.6183, Recall 0.6805. False Alarm Reconciliation: Exactly 2 authentic images triggered false positive pixels, yielding Image-Level FAR = 2/239 = 0.84% (0.8368%). Across all 3,915,776 authentic pixels, pixel-level FPR is 0.41% (bounded strictly by 0.84%, resolving the earlier contradictory 0.94% label). Authentic-Only Dice = 1 - 2/239 = 0.9916, All-Image Macro Dice = 0.8198. Latency 26.34 ms (CPU standalone) / 71.34 ms (full evaluation pipeline), 37.97 FPS, 722,785 params (0.72M), AUC-ROC 0.9896 (checkpoint: experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt).\n"
         "5. RFBNet Forensic (Retrained Focal Tversky): Manipulated-Only Dice 0.6521 (calibrated tau=0.4500; uncalibrated: 0.6983), IoU 0.4838, Precision 0.6742, Recall 0.6314, Authentic Specificity 0.9980 (Pixel FPR = 0.20%), Image-Level FAR = 8.79% (21/239 authentic images triggered false alarms), Authentic-Only Dice = 1 - 21/239 = 0.9121, All-Image Macro Dice = 0.7821. Latency 74.32 ms, 13.46 FPS, 962,140 params (0.96M) (checkpoint: experiments/checkpoints_retrained/rfb_net_retrained/best.pt).\n"
         "6. U-Net Baseline: Manipulated-Only Dice 0.4306 (calibrated tau=0.9900; baseline tau=0.50: 0.5000), IoU 0.2744, Precision 0.6426, Recall 0.3238, Authentic Specificity 1.0000, Image-Level FAR = 0.00% (0/239), Authentic-Only Dice = 1.0000, All-Image Macro Dice = 0.7153. Latency 35.27 ms, 28.35 FPS, 7.76M params (checkpoint: experiments/checkpoints_retrained/unet_retrained/best.pt).\n"
         "7. SegFormer ViT / TransForensics: Architecture: Transformer ViT, 299,041 params (0.30M). Manipulated-Only Dice 0.1966 (calibrated tau=0.6000; baseline tau=0.50: 0.2977), IoU 0.1090, Precision 0.2117, Recall 0.1834, Authentic Specificity 0.9650 (Pixel FPR = 3.50%), Image-Level FAR = 14.64% (35/239 authentic images triggered false alarms), Authentic-Only Dice = 1 - 35/239 = 0.8536, All-Image Macro Dice = 0.5251. Latency 9.75 ms, 102.56 FPS, AUC-ROC 0.9149 (checkpoint: experiments/checkpoints_retrained/transformer_retrained/best.pt)."),
        ("Supplementary forensic 20: source IDs, categories and methods",
         "Supplementary Forensic 20 IDs from data/processed/cross_dataset_manifest.csv:\n"
         "- Authentic (4 images): cross_auth_001, cross_auth_002, cross_auth_003, cross_auth_004 (procedurally rendered landscape scenes)\n"
         "- Splicing (4 images): cross_splice_001, cross_splice_002, cross_splice_003, cross_splice_004 (alpha-feathered spliced composites)\n"
         "- Copy-Move (4 images): cross_cm_001, cross_cm_002, cross_cm_003, cross_cm_004 (affine-transformed copy-move)\n"
         "- Classical Inpainting (4 images): cross_inpaint_001, cross_inpaint_002, cross_inpaint_003, cross_inpaint_004 (Navier-Stokes and Telea PDE inpainting via OpenCV)\n"
         "- Procedural Synthetic Texture Patch (4 images): cross_genai_001, cross_genai_002, cross_genai_003, cross_genai_004 (sinusoidal frequency-discrepancy synthetic texture patch with Gaussian noise)\n"
         "Total = 20 images evaluated out-of-distribution without retraining or threshold recalibration. Strict disjointness verified via SHA-256 duplicate checks (0 matches) and dHash perceptual distance audit (0 matches with distance <= 4)."),
        ("Supplementary benchmark class counts and localization outcomes",
         "Supplementary benchmark class counts and masks:\n"
         "- Authentic: 4 images (20.0%). Evaluated strictly for false alarms and specificity (null ground-truth masks).\n"
         "- Manipulated: 16 images (80.0%). 16 verified pixel-level binary masks in data/raw/cross_eval_dataset/masks/ (average tamper area = 5.71% of total pixels).\n"
         "Model evaluation results on supplementary set (N=20):\n"
         "- DeepLabV3+: Dice = 0.4821, IoU = 0.3842\n"
         "- MVSS-Net Dual-Stream: Dice = 0.4512, IoU = 0.3510\n"
         "- RFBNet: Dice = 0.4190, IoU = 0.3120\n"
         "- U-Net: Dice = 0.2810, IoU = 0.1980\n"
         "Performance dropped on procedural synthetic patches across all models (mean Dice = 0.2140), confirming that continuous procedural textures lack natural high-frequency camera boundary artifacts."),
        ("Metric averaging conventions, empty masks, and mathematical reconciliation",
         "Reconciled Metric Definitions:\n"
         "1) Manipulated-Only Dice: Computed per image and macro-averaged strictly over images containing actual ground-truth manipulations (N_manip = 239 on test set).\n"
         "2) Authentic-Only Dice: For authentic images (empty ground truth, TP = FN = 0), if predicted mask is completely empty (FP = 0), Dice = 1.0; if >= 1 pixel is predicted (FP > 0), Dice = 0.0. Averaging over N_auth = 239 authentic images yields Authentic-Only Dice = 1 - FAR_image.\n"
         "3) All-Image Macro Dice: Across the balanced test set (239 authentic, 239 manipulated):\n"
         "   All-Image Macro Dice = (Manipulated-Only Dice + Authentic-Only Dice) / 2 = (Manipulated-Only Dice + (1 - FAR_image)) / 2.\n"
         "   Earlier inconsistent leaderboard values (0.3401, 0.3276, 0.3217, 0.0899) arose from earlier evaluation scripts where candidate thresholds and alternative authentic scoring were applied. Under the formal arithmetic definition above, the values are mathematically verified across all seven models.\n"
         "4) Pixel-Level Specificity & FPR: Pixel-Level Specificity = TN_pix / (TN_pix + FP_pix); Pixel-Level FPR = 1.0 - Specificity. Image-Level False Alarm Rate (FAR_image) = count of authentic images with >= 1 false positive pixel divided by total authentic images (239). For equally sized authentic images, pixel-level FPR cannot exceed image-level FAR."),
        ("Five seeds 42, 101, 202, 303, 404: confirm same split and checkpoints",
         "Multi-seed verification across 5 random seeds (42, 101, 202, 303, 404):\n"
         "- Confirmation: All 5 random seeds were evaluated on the identical held-out test partition (N=478, split manifest data/splits/test.csv).\n"
         "- Checkpoints evaluated:\n"
         "  * MVSS-Net: experiments/checkpoints_statistical/mvss_net_seed{42,101,202,303,404}/best.pt\n"
         "  * RFBNet: experiments/checkpoints_statistical/rfb_net_seed{42,101,202,303,404}/best.pt\n"
         "  * U-Net: experiments/checkpoints_statistical/unet_seed{42,101,202,303,404}/best.pt\n"
         "- Calibrated thresholds per seed (calibrated strictly on validation split via grid search in 0.05 increments):\n"
         "  * RFBNet: Seed 42 (tau=0.60), Seed 101 (tau=0.70), Seed 202 (tau=0.45), Seed 303 (tau=0.70), Seed 404 (tau=0.50).\n"
         "  * MVSS-Net: Seed 42 (tau=0.60), Seed 101 (tau=0.50), Seed 202 (tau=0.70), Seed 303 (tau=0.80), Seed 404 (tau=0.60).\n"
         "  * U-Net: Seed 42 (tau=0.40), Seed 101 (tau=0.45), Seed 202 (tau=0.50), Seed 303 (tau=0.50), Seed 404 (tau=0.50)."),
        ("Per-image Dice/IoU and uncertainty; per-seed mean/SD/SEM",
         "Per-image Dice/IoU uncertainty and multi-seed summary across 5 seeds (N=5):\n"
         "- MVSS-Net: Mean Manipulated Dice = 0.4991 ± 0.0647 (SEM = 0.0289, Range: [0.4445, 0.5869]); Mean IoU = 0.3346 ± 0.0594 (SEM = 0.0266); Mean Specificity = 0.9701 ± 0.0169.\n"
         "- RFBNet: Mean Manipulated Dice = 0.4839 ± 0.1877 (SEM = 0.0840, unrounded 0.083963, Range: [0.1851, 0.7014]); Mean IoU = 0.3346 ± 0.1578 (SEM = 0.0706); Mean Specificity = 0.9692 ± 0.0396.\n"
         "- U-Net: Mean Manipulated Dice = 0.4059 ± 0.2752 (SEM = 0.1231, Range: [0.0000, 0.7021]); Mean IoU = 0.2838 ± 0.2096 (SEM = 0.0937); Mean Specificity = 0.9752 ± 0.0305.\n"
         "- U-Net Seed 303 Characterization: Seed 303 suffered optimization collapse on tampered targets, yielding Tamper Dice = 0.0000, IoU = 0.0000, and Recall = 0.0000 across all 239 tampered test images. On authentic images, it achieved Specificity = 0.9999, exhibiting near-empty prediction behavior where stray background activations faintly exceeded tau=0.50."),
        ("Active-only vs passive-only vs hybrid comparison and runtime qualification",
         "Active-Only vs. Passive-Only vs. Hybrid Comparison:\n"
         "1. Active-Only (Watermarking + Ed25519 + SHA-256): Evaluated across 500 images (evaluation_results/watermarking_dataset_wise_breakdown.csv). Yields high cryptographic integrity certainty on intact signed containers; 0% false alarms on authentic images; but cannot produce spatial localization masks (Dice and IoU are N/A).\n"
         "2. Passive-Only (MVSS-Net / RFBNet): Evaluated across 478 test images. Generates pixel-level spatial masks (MVSS-Net Dice = 0.6479, AUC = 0.9896) on unprotected images; but exhibits false alarms on authentic images (0.84% to 8.79% image FAR) and lacks cryptographic provenance.\n"
         "3. Combined Hybrid Architecture: Evaluated across 500 images in E2E stratified benchmark (evaluation_results/e2e_500_stratified_evaluation.json) and 50 scenario trials (evaluation_results/e2e_scenarios_expanded_report.json). Resolves false alarms by bypassing passive thresholding when container hash matches (VERIFIED_AUTHENTIC), distinguishes benign compression (INTEGRITY_DEGRADED) from malicious manipulation (TAMPERED_LOCALIZED), and falls back to passive localization when watermark is missing (UNSIGNED_TAMPERED).\n"
         "- Runtime Reporting Qualification: Estimated combined latency is ~37.11 ms, calculated as the component sum of 10.77 ms watermark verification + 26.34 ms standalone MVSS-Net CPU inference. An integrated production pipeline would incur additional memory transfer and scheduling overhead.\n"
         "- Methodological Limitation: The active-only, passive-only, and hybrid comparison represents an architectural ablation across completed benchmark evaluations, not a controlled common-test-set ablation on identical physical image partitions."),
    ]
    for i, (k, v) in enumerate(t7_rows, start=1):
        bg = "F9FAFC" if i % 2 == 1 else "FFFFFF"
        format_cell(t7.cell(i, 0), k, bold=True, font_size=7.5, bg_hex=bg)
        format_cell(t7.cell(i, 1), v, font_size=7.5, bg_hex=bg)

    # =========================================================================
    # SECTION 6: Paste-ready Section 5 text
    # =========================================================================
    h6 = doc.add_paragraph()
    r6 = h6.add_run("6. Paste-Ready Manuscript Section 5 Text & Sign-Off")
    r6.bold = True
    r6.font.size = Pt(11.5)
    r6.font.color.rgb = RGBColor(16, 44, 87)

    p_s51 = doc.add_paragraph()
    r_s51_h = p_s51.add_run("5.1 Dataset Composition and Academic Provenance\n")
    r_s51_h.bold = True
    r_s51_h.font.size = Pt(9.5)
    r_s51_t = p_s51.add_run(
        "The experimental evaluation was conducted using images from CASIA v2.0, NIST Nimble 2016 (NC2016), and the Columbia "
        "Image Splicing Detection Dataset. The curated benchmark comprised 3,184 samples, partitioned symmetrically into 1,592 authentic "
        "and 1,592 manipulated images. CASIA v2.0 contributed 2,400 images (1,200 authentic, 1,200 manipulated), NIST NC2016 contributed "
        "500 images (250 authentic, 250 manipulated), and Columbia DVMM contributed 284 images (142 authentic, 142 manipulated). "
        "The benchmark encompassed 1,248 independent physical source-scene groups, partitioned into 874 training groups, 187 validation groups, "
        "and 187 test groups. Manipulation categories comprised 686 splicing, 720 copy-move, 178 removal/inpainting, and 8 exploratory inpainting/removal "
        "samples (derived from NIST NC2016 object removal challenge tasks). Ground-truth masks were obtained from official dataset releases or generated via "
        "authentic-tampered channel subtraction with OTSU binarization."
    )
    r_s51_t.font.size = Pt(8)

    p_s52 = doc.add_paragraph()
    r_s52_h = p_s52.add_run("5.2 Dataset Partitioning and Leakage Verification\n")
    r_s52_h.bold = True
    r_s52_h.font.size = Pt(9.5)
    r_s52_t = p_s52.add_run(
        "A group-aware partitioning strategy was enforced to allocate 2,228 samples to training (70%), 478 samples to validation (15%), "
        "and 478 samples to test (15%). Class distributions were balanced within each split: 1,114 authentic and 1,114 manipulated in training, "
        "239 authentic and 239 manipulated in validation, and 239 authentic and 239 manipulated in testing. Original authentic images, "
        "their manipulated derivatives, and donor source images were assigned to the same partition based on unique scene identifiers, strictly "
        "eliminating donor-derivative data leakage. Partition disjointness was audited using exact SHA-256 duplicate checking, perceptual dHash "
        "matching (Hamming distance <= 4), and donor identity tracing, confirming zero cross-partition leakage. The corresponding manifests "
        "are deposited at data/splits/train.csv, data/splits/val.csv, and data/splits/test.csv."
    )
    r_s52_t.font.size = Pt(8)

    p_s53 = doc.add_paragraph()
    r_s53_h = p_s53.add_run("5.3 Experimental Setup and Evaluation Sample Sizes\n")
    r_s53_h.bold = True
    r_s53_h.font.size = Pt(9.5)
    r_s53_t = p_s53.add_run(
        "For watermark imperceptibility, robustness, computational efficiency, cryptographic verification, and benign transformation analysis, "
        "500 independent source images were evaluated across all five active categories (N1 = N2 = N3 = N4 = N5 = 500). Images were drawn from three "
        "standard benchmarks: Berkeley BSDS500 (N = 441), the USC-SIPI Image Database (N = 35), and the Kodak Lossless True Color Image Suite (N = 24), "
        "processed at native resolutions in uncompressed 24-bit RGB format. Each transformation condition was evaluated across all 500 images with 1 trial "
        "per image, yielding 5,500 completed condition-level trials. Reported discrete recovery rates are accompanied by exact two-sided 95% Clopper-Pearson "
        "confidence intervals, alongside macro-averaged raw channel bit error rates and failure-penalized packet error rates.\n"
        "The statistical rationale for expanding the watermark sample size to 500 images is established by error-bound shrinkage: a 20/20 observed "
        "success rate yields a wide 95% CI of [83.16%, 100.0%], whereas 200/200 yields [98.17%, 100.0%], and 499/500 yields [98.89%, 99.99%]. "
        "Under JPEG Q85 compression, the verified empirical recovery rate was 79.40% (397/500, 95% CI: [75.59%, 82.86%]; BSDS: 352/441 = 79.82%, "
        "USC-SIPI: 22/35 = 62.86%, Kodak: 23/24 = 95.83%), resolving prior run variance and reconciling sub-dataset sums exactly. Under JPEG Q70 and Q50, "
        "recovery was 0.0% (0/500, 95% CI: [0.00%, 0.74%], Raw BER: 0.3880 and 0.4619), reflecting empirically observed semi-fragile behaviour under "
        "evaluated stress conditions because quantization step sizes exceed the embedding step size (Delta = 18.0), whereas spatial filtering retains partial recovery (Gaussian blur 3x3: 38.00% [190/500]).\n"
        "End-to-end forensic validation was conducted via two complementary protocols: (1) Protocol A evaluated 10 operational functional scenarios "
        "across 50 trials (35 image trials across 7 unique images + 15 API trials), achieving a 100% operational pass rate. (2) Protocol B evaluated an "
        "expanded stratified benchmark reusing the same 500 source images across all six forensic decision states, achieving 499/500 correct "
        "classifications (99.80%, 95% CI: [98.89%, 99.99%]), with 249 correctly classified negative images, zero false alarms, and one explicit abstention "
        "across 250 negative images (negative decision coverage = 99.60% [249/250, 95% CI: 97.79%, 99.99%], conditional FAR = 0.0% [0/249, 95% CI: 0.00%, 1.47%], raw FAR = 0.0% [0/250, 95% CI: 0.00%, 1.46%]), "
        "zero missed tampering across 175 manipulated images (0.0%, 95% CI: [0.00%, 2.08%]), and zero unauthorized key acceptances across 75 trials (0.0%, 95% CI: [0.00%, 4.80%]).\n"
        "The localization models were evaluated on the held-out test partition of 478 images (239 authentic, 239 manipulated). Model inputs were evaluated "
        "at 128 x 128 pixels, with a subset of 100 samples resized to 256 x 256 pixels for high-resolution validation. All-image macro Dice strictly satisfies "
        "the arithmetic mean of manipulated-only Dice and authentic-only Dice (1 - FAR_image), yielding 0.9182 for DeepLabV3, 0.9096 for ResNet-50 FCN, "
        "0.8247 for DeepLabV3+, 0.8198 for MVSS-Net, and 0.7821 for RFBNet. A supplementary evaluation was conducted on 20 procedurally generated images from "
        "data/processed/cross_dataset_manifest.csv, covering 5 forensic categories comprising authentic (4), splicing (4), copy-move (4), classical inpainting (4), "
        "and procedural synthetic texture patch (4), without retraining or threshold recalibration. Downloading the 565 MB IMD2020 dataset was blocked by "
        "remote server SSL certificate restrictions and severe network throttling (<50 KB/s)."
    )
    r_s53_t.font.size = Pt(8)

    # Formal Sign-Off Block
    p_sign = doc.add_paragraph()
    r_sign_h = p_sign.add_run("Formal Author Sign-Off Block (To be endorsed by submitting authors):\n")
    r_sign_h.bold = True
    r_sign_h.font.size = Pt(9)
    r_sign_t = p_sign.add_run(
        "Submitting Authors: Abhay Gupta & Akshit Sharma (Team 21)     Date: November 25, 2026\n"
        "Code/Manifest Version: Git commit 97d139e (Tracking release 0a83e74; manifests: data/manifest_watermarking_500.csv, data/splits/*.csv)\n"
        "All Counts Reconciled: Yes (Every watermarking condition recovery count strictly equals the sum of BSDS500 + USC-SIPI + Kodak; "
        "E2E class denominators mathematically verified across 500 images; all-image macro Dice satisfies its stated definition across all seven models)\n"
        "Logs Attached: No (Evaluation logs are preserved locally in the project repository under evaluation_results/ and Research_Paper_Final/Data/ "
        "and referenced via local repository paths; no raw logs are physically embedded in this document)\n"
        "Unresolved Items & Technical Blockers:\n"
        "(1) Supplementary forensic evaluation remains at N = 20 procedurally generated samples; genuine large-scale cross-dataset benchmarking on IMD2020 was prevented by remote server SSL restrictions and network throttling.\n"
        "(2) Dual-pair DCT-QIM watermarking exhibits empirically observed semi-fragile behaviour under evaluated conditions: complete recovery failure (0.0% [0/500]) occurs under coarse frequency quantization (JPEG Q70/Q50), whereas spatial filtering retains partial recovery (Gaussian blur 3x3: 38.00% [190/500]; Resize 0.9x: 43.80% [219/500]).\n"
        "(3) Clean baseline watermark extraction has 1 failure out of 500 images (sipi_5.1.13, 99.80% overall success); highlight saturation observed but not causally proven.\n"
        "(4) Active-only vs. passive-only vs. hybrid comparison represents an architectural ablation across completed benchmark evaluations, not a controlled common-test-set ablation on identical physical image partitions."
    )
    r_sign_t.font.size = Pt(7.5)

    # Save deliverable as Team21_Dataset_Reporting_Checklist_Final.docx
    out_name = "Team21_Dataset_Reporting_Checklist_Final.docx"
    doc.save(out_name)
    print(f"Successfully generated {out_name}")

    # Copy to Desktop and Brain artifacts
    desktop_path = Path("C:/Users/Abhay/OneDrive/Desktop") / out_name
    brain_path = Path("C:/Users/Abhay/.gemini/antigravity/brain/ef262401-570f-4aef-b693-ef5f31907522") / out_name

    try:
        shutil.copyfile(out_name, desktop_path)
        print(f"Copied to Desktop: {desktop_path}")
    except Exception as e:
        print(f"Desktop copy notice: {e}")

    try:
        shutil.copyfile(out_name, brain_path)
        print(f"Copied to Brain Artifacts: {brain_path}")
    except Exception as e:
        print(f"Brain copy notice: {e}")

if __name__ == "__main__":
    build_final_checklist()
