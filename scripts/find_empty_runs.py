import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

for i, p in enumerate(doc.paragraphs):
    txt = p.text
    if '  ' in txt or 'if  and' in txt or 'identify  with' in txt or 'can estimate ,' in txt or '()' in txt:
        print(f"P{i}: {txt[:140]}...")
