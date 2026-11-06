import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_ResearchPaperUpdated.docx')

indices = [153, 154, 155, 156, 157, 188, 189, 190, 191, 192, 198, 199, 200, 201, 202, 203, 204, 245, 246, 247]
for idx in indices:
    if idx < len(doc.paragraphs):
        print(f"--- P{idx} ---")
        print(doc.paragraphs[idx].text)
