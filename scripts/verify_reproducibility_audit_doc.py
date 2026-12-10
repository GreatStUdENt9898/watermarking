"""
Verification script for Team21_Reproducibility_Audit_Report.docx
Audits placeholders, table structures, and evidence completeness across all 3 copies.
"""
from pathlib import Path
import docx

def verify_doc(doc_path_str):
    p = Path(doc_path_str)
    print(f"\n=======================================================")
    print(f"VERIFYING AUDIT DOC: {p.resolve()}")
    assert p.exists(), f"File does not exist: {p}"
    print(f"File Size: {p.stat().st_size} bytes")

    doc = docx.Document(p)
    all_p = "\n".join([para.text for para in doc.paragraphs])
    all_t = "\n".join([cell.text for t in doc.tables for r in t.rows for cell in r.cells])
    full_text = all_p + "\n" + all_t

    # 1. Placeholders
    placeholders = ['[enter', '[insert', 'todo', 'tbd', '???', '[draft]']
    found_ph = [ph for ph in placeholders if ph in full_text.lower()]
    assert len(found_ph) == 0, f"Found placeholders: {found_ph}"
    print("1. Zero placeholders detected: OK")

    # 2. Hardware specs check
    assert "RTX" in full_text, "GPU specification missing!"
    assert "i7-11800H" in full_text, "i7-11800H CPU missing!"
    assert "i5-12450H" in full_text, "i5-12450H CPU missing!"
    assert "Ryzen 7" in full_text, "Ryzen 7 CPU missing!"
    print("2. Hardware specifications across all 3 environments: OK")

    # 3. Software versions check
    assert "PyTorch" in full_text, "PyTorch missing!"
    assert "2.1.2" in full_text, "PyTorch 2.1.2 missing!"
    assert "OpenCV" in full_text, "OpenCV missing!"
    assert "4.10.0" in full_text, "OpenCV 4.10.0 missing!"
    assert "Ed25519" in full_text, "Ed25519 missing!"
    assert "SHA-256" in full_text, "SHA-256 missing!"
    print("3. Software and cryptographic library versions: OK")

    # 4. Early stopping & Loss check
    assert "val_dice" in full_text, "val_dice missing!"
    assert "Focal Tversky" in full_text, "Focal Tversky missing!"
    assert "alpha = 0.3" in full_text or "alpha=0.3" in full_text, "alpha=0.3 missing!"
    assert "beta = 0.7" in full_text or "beta=0.7" in full_text, "beta=0.7 missing!"
    assert "gamma = 0.75" in full_text or "gamma=0.75" in full_text, "gamma=0.75 missing!"
    print("4. Early stopping and loss formulations: OK")

    # 5. Threshold calibration check (all 7 models)
    models = ["DeepLabV3+", "DeepLabV3", "ResNet-50 FCN", "MVSS-Net", "RFBNet", "U-Net", "SegFormer"]
    for m in models:
        assert m in full_text, f"Model {m} missing from calibration table!"
    assert "0.9998" in full_text, "tau=0.9998 missing!"
    assert "val.csv" in full_text, "val.csv partition missing!"
    print("5. Model-specific threshold calibration on val.csv across all 7 models: OK")

    # 6. Container hash security check
    assert "integrity_hash" in full_text, "integrity_hash missing!"
    assert "manifest.json" in full_text, "manifest.json missing!"
    assert "NOT signed as a complete document" in full_text, "Manifest signing gap disclosure missing!"
    print("6. Cryptographic trust model and security limitation disclosures: OK")

    # 7. AI Latency reconciliation check
    assert "26.34 ms" in full_text or "26.34" in full_text, "26.34 ms missing!"
    assert "71.34 ms" in full_text or "71.34" in full_text, "71.34 ms missing!"
    assert "37.11 ms" in full_text or "37.11" in full_text, "37.11 ms missing!"
    print("7. Latency reconciliation (26.34 ms vs. 71.34 ms vs. 37.11 ms): OK")

    # 8. Raw logs register check
    assert "evaluation_results" in full_text, "evaluation_results path missing!"
    assert "benchmark_results" in full_text, "benchmark_results path missing!"
    assert "data/manifest_watermarking_500.csv" in full_text, "manifest_watermarking_500 path missing!"
    assert "97d139e" in full_text, "Commit 97d139e missing!"
    print("8. Raw logs register and commit traceability: OK")

    print(f">>> ALL AUDIT CHECKS PASSED FOR {p.name}! <<<\n")
    return True

if __name__ == "__main__":
    targets = [
        r"Team21_Reproducibility_Audit_Report.docx",
        r"C:\Users\Abhay\OneDrive\Desktop\Team21_Reproducibility_Audit_Report.docx",
        r"C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522\Team21_Reproducibility_Audit_Report.docx",
    ]
    for t in targets:
        verify_doc(t)
    print("=======================================================")
    print("ALL THREE DELIVERABLE COPIES FULLY AUDITED & VERIFIED!")
    print("=======================================================")
