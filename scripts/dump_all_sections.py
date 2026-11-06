import re
from pathlib import Path

with open("scripts/build_publication_paper_docx.py", "r", encoding="utf-8") as f:
    text = f.read()

# Split by add_h1
sections = re.split(r'add_h1\("([^"]+)"\)', text)

parsed_sections = []
for i in range(1, len(sections), 2):
    sec_title = sections[i]
    sec_body = sections[i+1]
    
    # Extract add_p calls
    # Match add_p(r"..." or add_p("""...""" or add_p("...")
    # Using regex to find add_p contents
    p_matches = re.findall(r'add_p\(\s*(r?"""[\s\S]*?"""|r?"[\s\S]*?")\s*\)', sec_body)
    cleaned_paras = []
    for pm in p_matches:
        # evaluate string literal safely
        try:
            val = eval(pm).strip()
            if len(val.split()) >= 15: # prose
                cleaned_paras.append(val)
        except Exception:
            pass
    parsed_sections.append((sec_title, cleaned_paras))

print(f"Parsed {len(parsed_sections)} sections.")
total_p = sum(len(p) for s, p in parsed_sections)
print(f"Total prose paragraphs: {total_p}")

with open("scripts/all_sections_prose.json", "w", encoding="utf-8") as f:
    import json
    json.dump([{"section": s, "paragraphs": p} for s, p in parsed_sections], f, indent=2, ensure_ascii=False)

print("Saved scripts/all_sections_prose.json")
