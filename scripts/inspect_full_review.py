import docx

doc = docx.Document('Research_Paper_Final/Final Review for Formatting and Alignment.docx')

print("=== PARAGRAPHS ===")
for i, p in enumerate(doc.paragraphs):
    if p.text.strip():
        print(f"[{i}] {p.text}\n")

print("=== TABLES ===")
for t_idx, table in enumerate(doc.tables):
    print(f"\n--- TABLE {t_idx} ---")
    for r in table.rows:
        row_str = ' | '.join([c.text.strip().replace('\n', ' ') for c in r.cells])
        print(row_str)
