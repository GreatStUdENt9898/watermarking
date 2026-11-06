import json
import time
from pathlib import Path

cf = Path("scripts/detector_cache.json")
if cf.exists():
    for _ in range(5):
        try:
            data = json.loads(cf.read_text(encoding="utf-8"))
            print(f"Total groups in cache: {len(data)}")
            for gid in sorted(data.keys(), key=int):
                score = data[gid].get("ai_score")
                verdict = data[gid].get("verdict")
                print(f"Group {gid}: score={score}% verdict={verdict}")
            break
        except Exception as e:
            time.sleep(0.5)
