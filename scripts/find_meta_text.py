import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

meta_terms = ['professor', 'feedback', 'committee', 'early draft', 'I said', 'review recommendation']

found_meta = []
for i, p in enumerate(doc.paragraphs):
    for term in meta_terms:
        if term.lower() in p.text.lower():
            found_meta.append((i, term, p.text))
            break

print(f"Total meta-phrases found: {len(found_meta)}")
for idx, term, text in found_meta:
    print(f"\n[P{idx}] matches '{term}':\n  {text}")
