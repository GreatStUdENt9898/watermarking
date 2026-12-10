import docx

doc = docx.Document("Team21_Dataset_Reporting_Checklist_Completed.docx")

unresolved = []

# Check paragraphs
for p_idx, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if "[enter]" in text or "[yes/no]" in text or "[counts]" in text or "[citations]" in text:
        unresolved.append((f"P{p_idx}", text))

# Check tables
for t_idx, table in enumerate(doc.tables):
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            text = cell.text.strip()
            if "[enter]" in text or "[yes/no]" in text or "[counts]" in text:
                unresolved.append((f"T{t_idx} R{r_idx} C{c_idx}", text))

if unresolved:
    print(f"FAILED: Found {len(unresolved)} unresolved placeholders:")
    for loc, txt in unresolved:
        print(f"  {loc}: {txt[:80]}")
else:
    print("SUCCESS: Zero unresolved placeholders found in Team21_Dataset_Reporting_Checklist_Completed.docx!")
    print(f"Total paragraphs: {len(doc.paragraphs)}, Total tables: {len(doc.tables)}")
