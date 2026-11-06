import docx

doc = docx.Document("Final_Research_Paper_ver4.docx")

current_section = "Header / Title"
paragraphs_data = []

for i, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if not text:
        continue
    # Detect headings
    if text.startswith("Abstract") or (len(text) < 50 and any(text.startswith(f"{n}.") for n in range(1, 22))):
        current_section = text
        continue
    elif any(text.startswith(f"{n}.{m}") for n in range(1, 22) for m in range(1, 10)):
        current_section = text
        continue
    elif text.startswith("Table ") or text.startswith("Figure "):
        # Caption
        continue
    elif text.startswith("(") and text.endswith(")") and len(text) < 6:
        # Equation number
        continue
    elif text.startswith("[") and "]" in text[:5] and "http" in text or "doi" in text or "20" in text:
        # Reference
        continue
    
    words = text.split()
    word_count = len(words)
    paragraphs_data.append({
        "p_index": i,
        "section": current_section,
        "word_count": word_count,
        "text": text
    })

print(f"Total prose paragraphs identified: {len(paragraphs_data)}")
short_paras = [p for p in paragraphs_data if p["word_count"] < 80]
long_paras = [p for p in paragraphs_data if p["word_count"] >= 80]
print(f"Paras >= 80 words: {len(long_paras)}")
print(f"Paras < 80 words: {len(short_paras)}")

for p in paragraphs_data[:10]:
    print(f"[{p['p_index']}] ({p['section']}) ({p['word_count']}w): {p['text'][:80]}...")
