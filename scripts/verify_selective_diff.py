import docx

doc_orig = docx.Document("Final_Research_Paper_ver4.docx")
doc_new = docx.Document("Final_ResearchPaper_Selectively_Reviewed.docx")

print(f"Original doc paragraphs: {len(doc_orig.paragraphs)}")
print(f"New doc paragraphs: {len(doc_new.paragraphs)}")
assert len(doc_orig.paragraphs) == len(doc_new.paragraphs), "Paragraph count mismatch!"

print(f"Original doc tables: {len(doc_orig.tables)}")
print(f"New doc tables: {len(doc_new.tables)}")
assert len(doc_orig.tables) == len(doc_new.tables), "Table count mismatch!"

diff_paras = []
for i in range(len(doc_orig.paragraphs)):
    t_orig = doc_orig.paragraphs[i].text
    t_new = doc_new.paragraphs[i].text
    if t_orig != t_new:
        diff_paras.append(i)

print(f"Total differing paragraphs: {len(diff_paras)}")
print(f"Indices of differing paragraphs: {diff_paras}")
assert diff_paras == [4, 26, 128, 217], f"Unexpected differing paragraphs: {diff_paras}"
print("VERIFICATION PASSED: ONLY PARAGRAPHS 4, 26, 128, 217 DIFFER!")

# Verify all 13 tables are 100% identical
table_diffs = 0
for t_i in range(len(doc_orig.tables)):
    t_orig = doc_orig.tables[t_i]
    t_new = doc_new.tables[t_i]
    assert len(t_orig.rows) == len(t_new.rows), f"Table {t_i} rows mismatch!"
    for r_i in range(len(t_orig.rows)):
        r_orig = [c.text for c in t_orig.rows[r_i].cells]
        r_new = [c.text for c in t_new.rows[r_i].cells]
        if r_orig != r_new:
            table_diffs += 1
            print(f"Table {t_i} Row {r_i} diff!")

assert table_diffs == 0, f"Table diffs found: {table_diffs}"
print("VERIFICATION PASSED: ALL 13 TABLES ARE 100% IDENTICAL!")
