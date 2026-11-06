import docx
import json

doc = docx.Document("Final_Research_Paper_ver4.docx")

paras_info = []

current_section = "Header"
current_sec_num = "0"

for i, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    p_type = "empty"
    if not text:
        paras_info.append({
            "index": i,
            "section": current_section,
            "type": "empty",
            "word_count": 0,
            "text": ""
        })
        continue

    # Identify element type
    if i == 0:
        p_type = "title"
    elif i in [1, 2]:
        p_type = "metadata"
    elif text == "Abstract":
        p_type = "heading_0"
        current_section = "Abstract"
    elif text.startswith("Keywords:"):
        p_type = "keywords"
    elif any(text.startswith(f"{n}. ") for n in range(1, 22)) or text.startswith("21. Appendices"):
        p_type = "heading_1"
        current_section = text
    elif any(text.startswith(f"{n}.{m} ") for n in range(1, 22) for m in range(1, 10)) or text.startswith("Appendix "):
        p_type = "heading_2"
        current_section = text
    elif text.startswith("Table ") or text.startswith("Figure "):
        p_type = "caption"
    elif text.startswith("(") and text.endswith(")") and len(text) <= 6:
        p_type = "equation_num"
    elif text.startswith("[") and "]" in text[:5]:
        p_type = "reference"
    else:
        p_type = "prose"

    paras_info.append({
        "index": i,
        "section": current_section,
        "type": p_type,
        "word_count": len(text.split()),
        "text": text
    })

prose_list = [p for p in paras_info if p["type"] == "prose"]
print(f"Total paragraphs in doc: {len(doc.paragraphs)}")
print(f"Total prose paragraphs: {len(prose_list)}")

with open("scripts/ver4_all_paras.json", "w", encoding="utf-8") as f:
    json.dump(paras_info, f, indent=2)

print("Saved scripts/ver4_all_paras.json")
