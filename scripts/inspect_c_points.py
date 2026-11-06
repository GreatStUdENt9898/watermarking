import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_ResearchPaperUpdated.docx')

print("Total paragraphs:", len(doc.paragraphs))
print("Total tables:", len(doc.tables))

def search_doc(terms):
    for i, p in enumerate(doc.paragraphs):
        for t in terms:
            if t.lower() in p.text.lower():
                print(f"P{i} [matches '{t}']:\n  {p.text[:200]}\n")
                break

print("=== SEARCHING C4 (JPEG Q70), C5 (Scenario 7 / 1-pixel), C6 (False Negative), C7 (fastest), C9 (post-quantum), C12 (empty parens) ===")
search_doc(["post-quantum", "False Negative Rate", "Scenario 7", "JPEG Q=70", "JPEG Q70", "fastest", "()", "thresholding ()"])

print("\n=== INSPECTING TABLE 8 (Table 9 in paper: Robustness to Benign Operations) ===")
# In docx, Table 8 is Table 9 in text
table9 = doc.tables[8]
for r in table9.rows:
    row_str = ' | '.join([c.text.strip().replace('\n', ' ') for c in r.cells])
    if '70' in row_str or 'Clean' in row_str or 'Transformation' in row_str:
        print(row_str)

print("\n=== INSPECTING TABLE 9 (Table 10 in paper: E2E Scenarios) ===")
# In docx, Table 9 is Table 10 in text
table10 = doc.tables[9]
for r in table10.rows:
    row_str = ' | '.join([c.text.strip().replace('\n', ' ') for c in r.cells])
    if 'Scenario' in row_str or '7' in row_str or 'One-pixel' in row_str or 'Pixel' in row_str:
        print(row_str)
