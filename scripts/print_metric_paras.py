import json

with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    paras = json.load(f)

for idx in [138, 139, 141, 143, 145]:
    p = paras[idx]
    print(f"P[{idx}]: {p['text']}")
