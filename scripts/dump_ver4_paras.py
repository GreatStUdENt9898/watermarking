import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

with open('ver4_all_paragraphs.txt', 'w', encoding='utf-8') as f:
    for i, p in enumerate(doc.paragraphs):
        f.write(f"=== P{i} ===\n{p.text}\n\n")

print(f"Dumped all {len(doc.paragraphs)} paragraphs to ver4_all_paragraphs.txt")
