import docx

doc = docx.Document("Team21_Dataset_Reporting_Checklist.docx")
t = doc.tables[2]
for r_idx, row in enumerate(t.rows):
    row_str = [f"C{c_idx}: '{c.text.strip()}'" for c_idx, c in enumerate(row.cells)]
    print(f"R{r_idx} (cells={len(row.cells)}): {' | '.join(row_str)}")
