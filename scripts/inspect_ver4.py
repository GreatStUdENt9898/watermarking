import docx

doc = docx.Document("Final_Research_Paper_ver4.docx")
print("Total paragraphs:", len(doc.paragraphs))
print("Total tables:", len(doc.tables))

for i, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if text:
        # Check style or prefix
        style = p.style.name if p.style else ""
        if len(text) < 100 or p.style.name.startswith("Heading"):
            print(f"[{i}] ({style}) {text[:80]}")
