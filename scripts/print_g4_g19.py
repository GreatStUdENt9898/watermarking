import json

with open("scripts/detection_audit_complete.json", "r", encoding="utf-8") as f:
    groups = json.load(f)

for gid in [4, 19]:
    g = [x for x in groups if x["group_id"] == gid][0]
    print("=" * 60)
    print(f"GROUP {gid}: {g['section']} (Paras: {g['para_indices']})")
    for s in g["detection"].get("sentence_details", []):
        print(f"[{s.get('color').upper()}] {s.get('text')}")
