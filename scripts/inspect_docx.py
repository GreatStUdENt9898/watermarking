import docx
import re
import os

doc_path = "research_deliverables/reports/FULL_RESEARCH_REPORT.docx"
doc = docx.Document(doc_path)

print(f"Total paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")

for i, p in enumerate(doc.paragraphs):
    embeds = re.findall(r'r:embed="([^"]+)"', p._p.xml)
    if embeds:
        # find target
        targets = [doc.part.rels[e].target_ref for e in embeds if e in doc.part.rels]
        print(f"Para {i:3d}: Embeds={embeds} Targets={targets} Text='{p.text[:60]}'")

print("\n--- Tables ---")
for t_idx, tbl in enumerate(doc.tables):
    rows = len(tbl.rows)
    cols = len(tbl.columns)
    header = [c.text.strip().replace('\n', ' ') for c in tbl.rows[0].cells]
    print(f"Table {t_idx}: {rows}x{cols} Header: {header[:4]}")
