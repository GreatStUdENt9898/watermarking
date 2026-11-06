import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

terms = ['peer review', 'compliance', 'review audit', 'requested by']

found = []
for i, p in enumerate(doc.paragraphs):
    for term in terms:
        if term in p.text.lower():
            found.append((i, term, p.text))
            break

print(f"Total occurrences: {len(found)}")
for idx, term, text in found:
    print(f"\n[P{idx}] matches '{term}':\n  {text[:160]}...")
