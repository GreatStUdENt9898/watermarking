import json
import hashlib
import sys
from pathlib import Path

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    all_paras = json.load(f)

with open("scripts/humanizer_cache.json", "r", encoding="utf-8") as f:
    cache = json.load(f)

targets = [4, 26, 128, 217]

for p_idx in targets:
    p = all_paras[p_idx]
    text = p["text"].strip()
    h = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    print("=" * 80)
    print(f"Target P[{p_idx}] ({p['section']}): Hash={h}")
    print("Original:", text[:100], "...")
    if h in cache:
        print("FOUND IN HUMANIZER CACHE:")
        print(cache[h][:200], "...")
    else:
        print("NOT FOUND directly by exact sha256. Searching similar keys...")
        for k, v in cache.items():
            if any(term in v for term in ["proliferation", "authentic", "Ed25519", "zero-leakage", "leakage", "forensic"]):
                # check overlap
                common = set(text.split()[:5]) & set(v.split()[:10])
                if len(common) >= 3:
                    print(f"  Close key {k}: {v[:100]}...")
