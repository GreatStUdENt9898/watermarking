import docx

doc_v4 = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')
doc_ref = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_Refined.docx')

print(f"v4 paragraphs: {len(doc_v4.paragraphs)}, ref paragraphs: {len(doc_ref.paragraphs)}")

matches = 0
for p4 in doc_v4.paragraphs[:20]:
    t4 = p4.text.strip()
    if not t4: continue
    matched = any(t4 == pref.text.strip() for pref in doc_ref.paragraphs)
    if matched:
        matches += 1
    print(f"P: {t4[:60]}... -> In Refined: {matched}")

print(f"Matches in first non-empty: {matches}")
