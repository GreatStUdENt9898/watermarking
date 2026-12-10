import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_ResearchPaperUpdated.docx')

print("Total tables in Final_ResearchPaperUpdated.docx:", len(doc.tables))

for t_idx, table in enumerate(doc.tables):
    # Check if table has "DeepLab" or "MVSS" or "Dice"
    full_text = " ".join(cell.text for row in table.rows for cell in row.cells)
    if "MVSS" in full_text and "Dice" in full_text:
        print(f"\n=== Found Table at index {t_idx} ===")
        for r_idx, row in enumerate(table.rows):
            row_str = " | ".join(c.text.strip().replace('\n', ' ') for c in row.cells)
            print(f"Row {r_idx}: {row_str}")
