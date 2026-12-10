import docx
import glob

docx_files = glob.glob("**/*.docx", recursive=True)

for df in docx_files:
    if "~$" in df:
        continue
    try:
        doc = docx.Document(df)
        full_text = " ".join(p.text for p in doc.paragraphs)
        tables_text = " ".join(cell.text for t in doc.tables for row in t.rows for cell in row.cells)
        if "71.34" in full_text or "71.34" in tables_text:
            print(f"FOUND 71.34 in {df}")
            for t_idx, t in enumerate(doc.tables):
                t_str = " ".join(c.text for r in t.rows for c in r.cells)
                if "71.34" in t_str:
                    print(f"  In Table {t_idx} of {df}")
                    for r_idx, r in enumerate(t.rows):
                        r_str = " | ".join(c.text.strip().replace('\n', ' ') for c in r.cells)
                        if "71.34" in r_str or "MVSS" in r_str:
                            print(f"    Row {r_idx}: {r_str}")
        if "14.02" in full_text or "14.02" in tables_text:
            print(f"FOUND 14.02 in {df}")
    except Exception as e:
        pass
