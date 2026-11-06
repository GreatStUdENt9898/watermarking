import json

with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    paras = json.load(f)

prose_paras = [p for p in paras if p["type"] == "prose"]

by_section = {}
for p in prose_paras:
    sec = p["section"]
    if sec not in by_section:
        by_section[sec] = []
    by_section[sec].append(p)

print(f"Total sections with prose: {len(by_section)}")
for sec, p_list in by_section.items():
    total_words = sum(p["word_count"] for p in p_list)
    print(f"\nSection: {sec} ({len(p_list)} paras, {total_words} words)")
    for p in p_list:
        print(f"  P[{p['index']}] ({p['word_count']}w): {p['text'][:70]}...")
