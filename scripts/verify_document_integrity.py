import docx

doc_orig = docx.Document("Research_Paper_Final/Final_Submission/Final_ResearchPaperUpdated.docx")
doc_rev = docx.Document("Research_Paper_Final/Final_Submission/Final_ResearchPaper_Minor_Revisions.docx")

print(f"Original paragraphs: {len(doc_orig.paragraphs)} | Revised paragraphs: {len(doc_rev.paragraphs)}")
print(f"Original tables: {len(doc_orig.tables)} | Revised tables: {len(doc_rev.tables)}")

changed_paras = []
for i in range(min(len(doc_orig.paragraphs), len(doc_rev.paragraphs))):
    t_orig = doc_orig.paragraphs[i].text.strip()
    t_rev = doc_rev.paragraphs[i].text.strip()
    if t_orig != t_rev:
        changed_paras.append((i, t_orig[:60], t_rev[:60]))

print(f"\nTotal changed paragraphs: {len(changed_paras)}")
for idx, o, r in changed_paras:
    print(f"  P{idx}:")
    print(f"    Orig: {o}...")
    print(f"    Rev : {r}...")

changed_tables = []
for t_idx in range(min(len(doc_orig.tables), len(doc_rev.tables))):
    t_orig = doc_orig.tables[t_idx]
    t_rev = doc_rev.tables[t_idx]
    
    rows_orig = [[c.text.strip().replace('\n', ' ') for c in row.cells] for row in t_orig.rows]
    rows_rev = [[c.text.strip().replace('\n', ' ') for c in row.cells] for row in t_rev.rows]
    
    if rows_orig != rows_rev:
        changed_tables.append(t_idx)

print(f"\nTotal changed tables: {len(changed_tables)}")
for t_idx in changed_tables:
    print(f"  Table index {t_idx} (Table {t_idx+1} in paper text) changed.")

print("\nIntegrity check completed successfully!")
