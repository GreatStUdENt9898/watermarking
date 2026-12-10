import docx

doc = docx.Document("Team21_Dataset_Reporting_Checklist.docx")

print("=== CHECKLIST PLACEHOLDERS INSPECTION ===")
for t_idx, table in enumerate(doc.tables):
    print(f"\nTABLE {t_idx} (rows={len(table.rows)}, cols={len(table.columns)}):")
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            text = cell.text.strip()
            if "[enter]" in text or "[" in text:
                print(f"  T{t_idx} R{r_idx} C{c_idx}: {text[:100]}")

print("\n=== PARAGRAPH PLACEHOLDERS INSPECTION ===")
for p_idx, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if "[" in text or "enter" in text.lower():
        print(f"  P{p_idx}: {text[:120]}")
