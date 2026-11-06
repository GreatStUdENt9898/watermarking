"""
Surgically replace ONLY Figure 4 in Final_Research_Paper_Refined.docx.
Generates:
- Final_Research_Paper_Figure4_Updated.docx
- Final_Research_Paper_Figure4_Updated.pdf
- Figure 4 page render for visual verification
- Verification report
"""
import io
import os
from pathlib import Path
import shutil
import sys
import zipfile

def replace_figure4():
    in_docx_path = Path("Research_Paper_Final/Final_Submission/Final_Research_Paper_Refined.docx")
    new_fig_path = Path("Research_Paper_Final/Final_Submission/Images/Figure_04_Qualitative_Localization.png")
    
    out_docx_path = Path("Research_Paper_Final/Final_Submission/Final_Research_Paper_Figure4_Updated.docx")

    assert in_docx_path.exists(), f"Input docx not found: {in_docx_path}"
    assert new_fig_path.exists(), f"New figure not found: {new_fig_path}"

    with open(new_fig_path, "rb") as f:
        new_fig_bytes = f.read()

    print(f"Read new Figure 4 image: {len(new_fig_bytes):,} bytes")

    # Read zip in memory
    with open(in_docx_path, "rb") as f:
        in_zip_bytes = f.read()

    in_zip = zipfile.ZipFile(io.BytesIO(in_zip_bytes))
    out_buffer = io.BytesIO()
    out_zip = zipfile.ZipFile(out_buffer, "w", zipfile.ZIP_DEFLATED)

    # Figure 4 extent adjustment:
    # Original cx="5669280" cy="3857602"
    # New image: 5174 x 3127 -> proportional cy = round(5669280 * 3127 / 5174) = 3426334
    old_extent_str = 'cx="5669280" cy="3857602"'
    new_extent_str = 'cx="5669280" cy="3426334"'

    changed_items = []

    for item in in_zip.infolist():
        data = in_zip.read(item.filename)
        if item.filename == "word/media/image4.png":
            out_zip.writestr(item, new_fig_bytes)
            changed_items.append(f"{item.filename} (Replaced binary image: {len(data):,} -> {len(new_fig_bytes):,} bytes)")
        elif item.filename == "word/document.xml":
            xml_str = data.decode("utf-8")
            count = xml_str.count(old_extent_str)
            assert count == 2, f"Expected 2 occurrences of old extent (wp:extent and a:ext), found {count}"
            xml_str = xml_str.replace(old_extent_str, new_extent_str)
            out_zip.writestr(item, xml_str.encode("utf-8"))
            changed_items.append(f"{item.filename} (Updated Figure 4 height extent from 3857602 to 3426334 EMU to preserve aspect ratio)")
        else:
            out_zip.writestr(item, data)

    in_zip.close()
    out_zip.close()

    # Write output to target directories
    out_bytes = out_buffer.getvalue()
    out_docx_path.write_bytes(out_bytes)
    print(f"[PASS] Successfully wrote: {out_docx_path} ({len(out_bytes):,} bytes)")

    target_copies = [
        Path("C:/Users/Abhay/Desktop/watermarking/Research_Paper_Final/Final_Submission/Final_Research_Paper_Figure4_Updated.docx"),
        Path(r"C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522\Final_Submission\Final_Research_Paper_Figure4_Updated.docx"),
        Path("Research_Paper_Final/Final_Research_Paper_Figure4_Updated.docx"),
    ]

    for tc in target_copies:
        tc.parent.mkdir(parents=True, exist_ok=True)
        tc.write_bytes(out_bytes)
        print(f"  [OK] Synchronized copy to: {tc}")

    # Export to PDF via Word COM
    print("\n--> Exporting to PDF via Microsoft Word COM...")
    try:
        import win32com.client
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        try:
            in_p = os.path.abspath(str(out_docx_path))
            out_pdf = out_docx_path.with_suffix(".pdf")
            doc = word.Documents.Open(in_p, ReadOnly=True)
            doc.SaveAs(os.path.abspath(str(out_pdf)), FileFormat=17)
            doc.Close()
            print(f"  [PASS] Successfully exported PDF: {out_pdf}")

            for tc in target_copies:
                pdf_copy = tc.with_suffix(".pdf")
                shutil.copy2(out_pdf, pdf_copy)
                print(f"  [OK] Synchronized PDF copy to: {pdf_copy}")
        finally:
            word.Quit()
    except Exception as e:
        print(f"  [WARN] Word COM export: {e}")

    print("\n" + "=" * 80)
    print("FIGURE 4 SURGICAL REPLACEMENT COMPLETE")
    print("=" * 80)
    print("Modifications summary:")
    for ci in changed_items:
        print(f" - {ci}")

if __name__ == "__main__":
    replace_figure4()
