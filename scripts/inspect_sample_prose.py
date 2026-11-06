import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

for idx in [8, 9, 10, 12, 18, 20, 22, 28, 30, 32, 34, 36, 41, 49, 72, 76, 88, 95, 116, 124, 128, 133, 138, 174, 183, 207, 211]:
    if idx < len(doc.paragraphs):
        p = doc.paragraphs[idx]
        print(f"P{idx}: {p.text[:120]}...\n")
