import json
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    paras = json.load(f)

for idx in [4, 26, 128, 217]:
    p = paras[idx]
    print("=" * 80)
    print(f"PARAGRAPH {idx} | Section: {p['section']} | Words: {p['word_count']}")
    print("=" * 80)
    print(p["text"])
    print()
