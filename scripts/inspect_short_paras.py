import docx

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

print(f"Total paragraphs in ver4: {len(doc.paragraphs)}")

# Let's inspect paragraphs with less than 20 words that are not headings
short_paras = []
for i, p in enumerate(doc.paragraphs):
    txt = p.text.strip()
    if not txt: continue
    words = txt.split()
    if len(words) < 15 and not txt.startswith(('1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.', '10.', '11.', '12.', '13.', '14.', '15.', '16.', '17.', '18.', '19.', '20.', 'Appendix', 'Abstract', 'Keywords', 'Table', 'Figure')):
        print(f"P{i} ({len(words)} words): {txt}")
