import docx
import sys

sys.stdout.reconfigure(encoding='utf-8')

doc = docx.Document("Team21_Dataset_Reporting_Checklist.docx")
with open("scripts/checklist_dump.txt", "w", encoding="utf-8") as f:
    f.write("=== PARAGRAPHS ===\n")
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip():
            f.write(f"P{i}: {p.text}\n")

    f.write("\n=== TABLES ===\n")
    for t_idx, table in enumerate(doc.tables):
        f.write(f"\n--- Table {t_idx} (rows={len(table.rows)}, cols={len(table.columns)}) ---\n")
        for r_idx, row in enumerate(table.rows):
            cells_text = [c.text.strip().replace("\n", " ") for c in row.cells]
            unique_cells = []
            for c in cells_text:
                if not unique_cells or c != unique_cells[-1]:
                    unique_cells.append(c)
            f.write(f"  R{r_idx}: {' | '.join(unique_cells)}\n")

print("Dump complete.")

