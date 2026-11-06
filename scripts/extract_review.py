import docx

doc = docx.Document('Research_Paper_Final/Final Review for Formatting and Alignment.docx')
print(f"Total paragraphs: {len(doc.paragraphs)}")
print(f"Total tables: {len(doc.tables)}")

text_full = []
for p in doc.paragraphs:
    if p.text.strip():
        text_full.append(p.text)

print(f"Total non-empty paragraphs: {len(text_full)}")
print("--- PREVIEW (FIRST 2000 CHARS) ---")
print('\n'.join(text_full)[:2000])

with open('review_text_extracted.txt', 'w', encoding='utf-8') as f:
    f.write('\n\n'.join(text_full))

print("\nSaved full review text to review_text_extracted.txt")
