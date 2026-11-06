import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')
print(f"Total paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")

print("\n--- SAMPLE PARAGRAPHS ---")
for i in [0, 1, 2, 3, 4, 5, 10, 20, 50, 100, 150, 200]:
    if i < len(doc.paragraphs):
        print(f"P{i}: {doc.paragraphs[i].text[:120]}...")
