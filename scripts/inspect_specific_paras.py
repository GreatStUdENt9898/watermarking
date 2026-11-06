import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_ResearchPaperUpdated.docx')

print("--- P4 (Abstract) ---")
print(doc.paragraphs[4].text)

print("\n--- P26 ---")
print(doc.paragraphs[26].text)

print("\n--- P57 ---")
print(doc.paragraphs[57].text)

print("\n--- P155 ---")
print(doc.paragraphs[155].text)

print("\n--- P156 ---")
print(doc.paragraphs[156].text)

print("\n--- P213 ---")
print(doc.paragraphs[213].text)

print("\n--- P217 ---")
print(doc.paragraphs[217].text)
