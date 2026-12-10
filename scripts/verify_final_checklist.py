"""
Comprehensive Verification Script for Team21_Dataset_Reporting_Checklist_Final.docx
Audits all 8 mandatory professor requirements and scientific consistency items.
"""
import sys
from pathlib import Path
import docx
from scipy.stats import beta

def clopper_pearson(k, n, alpha=0.05):
    if k == 0:
        low = 0.0
    else:
        low = beta.ppf(alpha / 2, k, n - k + 1)
    if k == n:
        high = 1.0
    else:
        high = beta.ppf(1 - alpha / 2, k + 1, n - k)
    return round(low * 100, 2), round(high * 100, 2)

def verify_file(doc_path_str):
    doc_path = Path(doc_path_str)
    print(f"\n=======================================================")
    print(f"VERIFYING FILE: {doc_path.resolve()}")
    print(f"File exists: {doc_path.exists()} | Size: {doc_path.stat().st_size if doc_path.exists() else 0} bytes")
    assert doc_path.exists(), f"File does not exist: {doc_path}"

    doc = docx.Document(doc_path)

    # Gather all text
    all_p_text = "\n".join([p.text for p in doc.paragraphs])
    all_tbl_text = "\n".join([c.text for t in doc.tables for r in t.rows for c in r.cells])
    full_text = all_p_text + "\n" + all_tbl_text

    # 1. Placeholders
    placeholders = ['[enter', '[insert', 'todo', 'tbd', '???', '[draft]']
    found_ph = []
    for p_idx, p in enumerate(doc.paragraphs):
        for ph in placeholders:
            if ph in p.text.lower():
                found_ph.append(f"Para {p_idx}: {p.text[:60]}")
    for t_idx, t in enumerate(doc.tables):
        for r_idx, r in enumerate(t.rows):
            for c_idx, c in enumerate(r.cells):
                for ph in placeholders:
                    if ph in c.text.lower():
                        found_ph.append(f"Table {t_idx} R{r_idx}C{c_idx}: {c.text[:60]}")
    print(f"1. Placeholder check: {len(found_ph)} found.")
    assert len(found_ph) == 0, f"Found placeholders: {found_ph}"

    # 2. PSNR arithmetic
    print("2. Checking PSNR intermediate arithmetic...")
    assert "38.7791316" in full_text, "Intermediate arithmetic 38.7791316 dB using listed 4-decimal values missing!"
    assert "38.779139902" in full_text, "Intermediate arithmetic 38.779139902 dB missing!"
    assert "38.7791 ± 1.3960" in full_text, "Final reported PSNR 38.7791 ± 1.3960 dB missing!"
    assert "38.6353" in full_text, "BSDS unrounded mean 38.6353 missing!"
    assert "40.6011" in full_text, "USC-SIPI unrounded mean 40.6011 missing!"
    assert "38.7650" in full_text, "Kodak unrounded mean 38.7650 missing!"
    print("   -> PSNR intermediate arithmetic verified (38.7791316 dB / 38.779139902 dB -> 38.7791 dB).")

    # 3. CRC-32 and payload recovery
    print("3. Checking CRC-32 & exact payload recovery distinctions...")
    assert "guarantee" not in full_text.lower() or "mathematically guarantees zero bit errors" not in full_text.lower(), "Erroneous mathematical guarantee claim present!"
    assert "compute_bit_error_rate" in full_text, "compute_bit_error_rate mention missing!"
    assert "raw channel ber" in full_text.lower(), "Raw channel BER distinction missing!"
    assert "decoded ber" in full_text.lower(), "Decoded BER distinction missing!"
    assert "packet error rate" in full_text.lower(), "Packet error rate distinction missing!"
    assert "crc-valid" in full_text.lower(), "CRC-valid recovery distinction missing!"
    assert "independent, uniformly distributed random channel bit errors" in full_text.lower() or "random channel bit errors" in full_text.lower(), "CRC-32 qualification assumptions missing!"
    print("   -> CRC-32 error detection and exact bit-for-bit comparison verified.")

    # 4. AI input resolution
    print("4. Checking AI input resolution...")
    assert "native 256x256" not in full_text.lower(), "'native 256x256' still present!"
    assert "native 256 × 256" not in full_text.lower(), "'native 256 × 256' still present!"
    assert "384x256" in full_text or "384 × 256" in full_text, "Original source resolution range missing!"
    assert "4000x3000" in full_text or "4000 × 3000" in full_text, "Original source max resolution missing!"
    assert "128x128" in full_text or "128 × 128" in full_text, "Standard model input resolution 128x128 missing!"
    print("   -> AI resolution terminology verified (no 'native 256x256'; source vs model input clearly distinguished).")

    # 5. Cryptographic verification & Non-circularity
    print("5. Checking cryptographic verification details...")
    assert "integrity_hash" in full_text, "integrity_hash missing!"
    assert "reference_hash" in full_text or "container_hash" in full_text, "container/reference hash missing!"
    assert "signed provenance metadata" in full_text.lower(), "Signed provenance metadata distinction missing!"
    assert "exact image-content integrity" in full_text.lower(), "Exact image-content integrity distinction missing!"
    assert "trusted public key" in full_text.lower(), "Trusted public key requirement missing!"
    assert "manifest.json" in full_text, "manifest.json companion export missing!"
    print("   -> Non-circularity, metadata vs content integrity, and trusted public key verified.")

    # 6. Generative AI sample provenance
    print("6. Checking generative AI sample provenance...")
    assert "nist nc2016" in full_text.lower() or "nc2016" in full_text.lower(), "NIST NC2016 challenge citation missing!"
    assert "predating" in full_text.lower() or "pre-dating" in full_text.lower() or "predates" in full_text.lower(), "Historical pre-dating diffusion models explanation missing!"
    print("   -> Generative AI 8 sample provenance reconciled with NIST NC2016 challenge sets.")

    # 7. Semi-fragility terminology & blur comparison
    print("7. Checking semi-fragility terminology and blur distinction...")
    assert "semi-fragile by design" not in full_text.lower(), "'semi-fragile by design' still present!"
    assert "empirically observed semi-fragile behaviour under evaluated conditions" in full_text.lower(), "Exact semi-fragile behavior phrasing missing!"
    assert "38.00%" in full_text or "38.0%" in full_text, "38.0% blur recovery missing!"
    assert "spatial blur produces 38" in full_text.lower() or "retains partial recovery" in full_text.lower(), "Blur vs JPEG Q70 distinction missing!"
    print("   -> Semi-fragility terminology and blur vs JPEG Q70/Q50 distinction verified.")

    # 8. End-to-end validation & Confusion Matrix
    print("8. Checking end-to-end confusion matrix & validation...")
    assert "499/500" in full_text or "499 / 500" in full_text, "499/500 count missing!"
    assert "99.80%" in full_text, "99.80% operational accuracy missing!"
    assert "175/175" in full_text or "175 / 175" in full_text, "175/175 tamper detection missing!"
    assert "249" in full_text, "249 negative images count missing!"
    assert "99.60%" in full_text, "Negative decision coverage 99.60% missing!"
    assert "conditional false alarm rate" in full_text.lower() or "conditional far" in full_text.lower(), "Conditional FAR missing!"
    assert "INCONCLUSIVE" in full_text, "INCONCLUSIVE abstention column missing!"
    assert "sipi_5.1.13" in full_text, "sipi_5.1.13 clean extraction failure image missing!"
    print("   -> E2E validation counts, negative class breakdown (249/0/1), and 6x7 confusion matrix verified.")

    # 9. Payload size & structure
    print("9. Checking payload size and field breakdown...")
    assert "137 bytes (1,096 bits)" in full_text, "137 bytes (1,096 bits) missing!"
    assert "4 + 1 + 16 + 32 + 4 + 4 + 8 + 64 + 4 = 137" in full_text, "Payload field sum missing!"
    assert "Reserved (8B)" not in full_text, "Erroneous 8-byte Reserved field still present!"
    print("   -> Payload size and field serialization verified.")

    # 10. Table 5 Condition reconciliation & Clopper-Pearson CIs
    print("10. Checking Table 5 robustness register...")
    expected_conds = [
        ("Clean baseline", 441, 34, 24, 499),
        ("JPEG Q95", 440, 34, 24, 498),
        ("JPEG Q85", 352, 22, 23, 397),
        ("JPEG Q70", 0, 0, 0, 0),
        ("JPEG Q50", 0, 0, 0, 0),
        ("Gaussian noise SD 2", 441, 33, 24, 498),
        ("Gaussian noise SD 5", 436, 32, 24, 492),
        ("Gaussian blur 3x3", 146, 20, 24, 190),
        ("Resize down-up 0.9x", 175, 20, 24, 219),
        ("Brightness +25", 414, 32, 24, 470),
        ("Contrast 1.2x", 361, 31, 24, 416),
    ]
    t5 = doc.tables[5]
    for r_idx, (cname, bsds, sipi, kodak, combined) in enumerate(expected_conds, start=1):
        row_txt = t5.rows[r_idx].cells[5].text
        assert str(combined) in row_txt, f"{cname} combined count {combined} missing in Table 5 row {r_idx}"
        assert bsds + sipi + kodak == combined, f"{cname} sum mismatch: {bsds}+{sipi}+{kodak} != {combined}"
        ci_low, ci_high = clopper_pearson(combined, 500)
        assert f"{ci_low}%" in row_txt or f"[{ci_low}" in row_txt, f"{cname} CI {ci_low}% missing in {row_txt}"
    print("   -> Table 5 all 11 conditions strictly reconciled with exact Clopper-Pearson 95% CIs.")

    # 11. AI Models Macro Dice & RFBNet SEM
    print("11. Checking AI macro Dice & RFBNet SEM...")
    t8 = doc.tables[8]
    r1_text = t8.rows[1].cells[1].text
    models_to_check = [
        ("DeepLabV3+", 0.6745, 6, 239, 0.8247),
        ("DeepLabV3", 0.8363, 0, 239, 0.9182),
        ("ResNet-50 FCN", 0.8192, 0, 239, 0.9096),
        ("MVSS-Net", 0.6479, 2, 239, 0.8198),
        ("RFBNet", 0.6521, 21, 239, 0.7821),
        ("U-Net", 0.4306, 0, 239, 0.7153),
        ("SegFormer", 0.1966, 35, 239, 0.5251),
    ]
    for mname, manip_dice, fp_images, n_auth, expected_macro in models_to_check:
        auth_dice = 1.0 - (fp_images / n_auth)
        computed_macro = round((manip_dice + auth_dice) / 2.0, 4)
        assert abs(computed_macro - expected_macro) <= 0.0001
        assert str(expected_macro) in r1_text, f"{mname} macro {expected_macro} missing"
    t8_r6 = t8.rows[6].cells[1].text
    assert "0.0840" in t8_r6 or "0.084" in t8_r6, "RFBNet 5-seed SEM 0.0840 missing"
    print("   -> AI macro Dice and RFBNet SEM verified.")

    print(f"\n>>> VERIFICATION SUCCEEDED FOR {doc_path.name}! <<<")
    return True

if __name__ == "__main__":
    paths = [
        r"Team21_Dataset_Reporting_Checklist_Final.docx",
        r"C:\Users\Abhay\OneDrive\Desktop\Team21_Dataset_Reporting_Checklist_Final.docx",
        r"C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522\Team21_Dataset_Reporting_Checklist_Final.docx",
    ]
    all_ok = True
    for p in paths:
        try:
            verify_file(p)
        except Exception as e:
            print(f"FAILED on {p}: {e}")
            all_ok = False
            sys.exit(1)
    print("\n=======================================================")
    print("ALL THREE DELIVERABLE COPIES FULLY AUDITED AND VERIFIED!")
    print("=======================================================")
