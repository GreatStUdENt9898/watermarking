import json

with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    paras = json.load(f)

prose_paras = [p for p in paras if p["type"] == "prose"]

# Let's inspect sections and how we can group them cleanly by section/subsection
# If a single paragraph is >= 80 words, can it be its own group? Yes!
# If a paragraph is < 80 words, combine with adjacent paragraphs in the same section.
# If an entire section has < 80 words (e.g. Section 1.2 has 21 words, or Section 8.1 has 52 words),
# combine with the immediately adjacent subsection or section context to make >= 80 words!

groups = []
current_group_paras = []
current_group_words = 0
current_group_section = None

for p in prose_paras:
    # If adding p keeps it in the same broader section and we need words
    p_sec = p["section"]
    broad_sec = p_sec.split()[0] if p_sec else "" # e.g. "1.1", "1.3", "2.1"
    
    if current_group_paras:
        # Check if we should finish current group
        if current_group_words >= 80 and broad_sec != current_group_section:
            groups.append({
                "group_id": len(groups) + 1,
                "section": current_group_paras[0]["section"],
                "para_indices": [x["index"] for x in current_group_paras],
                "word_count": current_group_words,
                "text": "\n\n".join(x["text"] for x in current_group_paras)
            })
            current_group_paras = []
            current_group_words = 0
    
    current_group_paras.append(p)
    current_group_words += p["word_count"]
    current_group_section = broad_sec

if current_group_paras:
    # If the last group has < 80 words, merge with previous group
    if current_group_words < 80 and groups:
        groups[-1]["para_indices"].extend([x["index"] for x in current_group_paras])
        groups[-1]["word_count"] += current_group_words
        groups[-1]["text"] += "\n\n" + "\n\n".join(x["text"] for x in current_group_paras)
    else:
        groups.append({
            "group_id": len(groups) + 1,
            "section": current_group_paras[0]["section"],
            "para_indices": [x["index"] for x in current_group_paras],
            "word_count": current_group_words,
            "text": "\n\n".join(x["text"] for x in current_group_paras)
        })

print(f"Total detection groups formed: {len(groups)}")
for g in groups:
    print(f"Group {g['group_id']}: Section='{g['section']}' Paras={g['para_indices']} Words={g['word_count']}")
    assert g["word_count"] >= 80, f"Group {g['group_id']} has {g['word_count']} words, less than 80!"

print("All groups satisfy >= 80 words requirement!")
