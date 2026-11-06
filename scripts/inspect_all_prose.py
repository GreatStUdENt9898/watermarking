import docx

doc = docx.Document("Final_Research_Paper_ver4.docx")

paragraphs_data = []
current_section = "Title & Metadata"

for i, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if not text:
        continue
    
    # Section headings
    if text == "Abstract":
        current_section = "Abstract"
        continue
    elif any(text.startswith(f"{n}. ") for n in range(1, 22)) or any(text.startswith(f"{n}.{m}") for n in range(1, 22) for m in range(1, 10)) or text.startswith("Appendix"):
        current_section = text
        continue
    elif text.startswith("Table ") or text.startswith("Figure "):
        # Table or figure caption
        continue
    elif text.startswith("(") and text.endswith(")") and len(text) <= 6:
        # Equation number
        continue
    elif text.startswith("[") and "]" in text[:5]:
        # Reference item
        continue
    elif i in [0, 1, 2]: # Title, authors, affiliation
        continue
        
    words = text.split()
    paragraphs_data.append({
        "p_index": i,
        "section": current_section,
        "word_count": len(words),
        "text": text
    })

print(f"Total prose paragraphs: {len(paragraphs_data)}")
for p in paragraphs_data[:15]:
    print(f"[{p['p_index']}] ({p['section']}) ({p['word_count']} words): {p['text'][:90]}...")
