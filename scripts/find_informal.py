import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

informal_terms = [
    'this report', 'in this report', 'our project', 'my project', 'student',
    'prompt', 'we can see', 'as we know', 'it is clear that', 'as mentioned',
    'mentioned above', 'basically', 'obviously', 'of course', 'feel free'
]

found = []
for i, p in enumerate(doc.paragraphs):
    for term in informal_terms:
        if term in p.text.lower():
            found.append((i, term, p.text))
            break

print(f"Total informal occurrences: {len(found)}")
for idx, term, text in found:
    print(f"\n[P{idx}] matches '{term}':\n  {text[:160]}...")
