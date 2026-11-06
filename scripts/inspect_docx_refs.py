import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_ResearchPaperUpdated.docx')

print("Paragraphs referencing Table 7, 11, 12, 13, or Figure 8:")
for i, p in enumerate(doc.paragraphs):
    txt = p.text
    if any(k in txt for k in ['Table 7', 'Table 11', 'Table 12', 'Table 13', 'Figure 8', 'Figure 7', '0.8363', '0.6745', '0.6479', '0.7045']):
        print(f"P{i}: {txt[:160]}...")
