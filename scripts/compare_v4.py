import docx

doc_v4 = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')
doc_upd = docx.Document('Research_Paper_Final/Final_Submission/Final_ResearchPaperUpdated.docx')
doc_min = docx.Document('Research_Paper_Final/Final_Submission/Final_ResearchPaper_Minor_Revisions.docx')

print(f"v4 paragraphs: {len(doc_v4.paragraphs)}, tables: {len(doc_v4.tables)}")
print(f"upd paragraphs: {len(doc_upd.paragraphs)}, tables: {len(doc_upd.tables)}")
print(f"min paragraphs: {len(doc_min.paragraphs)}, tables: {len(doc_min.tables)}")

diffs_v4_upd = 0
diffs_v4_min = 0

for i in range(len(doc_v4.paragraphs)):
    t_v4 = doc_v4.paragraphs[i].text.strip()
    t_upd = doc_upd.paragraphs[i].text.strip()
    t_min = doc_min.paragraphs[i].text.strip()
    if t_v4 != t_upd:
        diffs_v4_upd += 1
    if t_v4 != t_min:
        diffs_v4_min += 1
        if diffs_v4_min <= 10:
            print(f"P{i} differs between v4 and min:")
            print(f"  v4 : {t_v4[:80]}...")
            print(f"  min: {t_min[:80]}...")

print(f"\nTotal differences v4 vs upd: {diffs_v4_upd}")
print(f"Total differences v4 vs min: {diffs_v4_min}")
