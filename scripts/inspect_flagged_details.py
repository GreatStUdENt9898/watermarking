import json
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

with open("scripts/detection_audit_complete.json", "r", encoding="utf-8") as f:
    groups = json.load(f)

flagged_gids = [1, 4, 19, 21, 27]

for g in groups:
    gid = g["group_id"]
    if gid in flagged_gids:
        print("=" * 80)
        print(f"GROUP {gid}: {g['section']} (Paras: {g['para_indices']}, AI Score: {g['detection'].get('ai_score')}%, Verdict: {g['detection'].get('verdict')})")
        print("=" * 80)
        s_details = g["detection"].get("sentence_details", [])
        for s in s_details:
            color = s.get("color")
            text = s.get("text")
            reasons = s.get("reasons", [])
            print(f"[{color.upper()}] {text}")
            if reasons:
                print(f"   Reasons: {', '.join(reasons)}")
        print()
