import json
import os
from pathlib import Path
import time
import urllib.parse
import requests

# Load cookies
cookies_file = Path("secrets/clever_cookies.txt")
cookie_str = cookies_file.read_text(encoding="utf-8").strip()

cookies = {}
for part in cookie_str.split(";"):
    if "=" in part:
        k, v = part.strip().split("=", 1)
        cookies[k] = v

xsrf_token = urllib.parse.unquote(cookies.get("XSRF-TOKEN", ""))

session = requests.Session()
session.cookies.update(cookies)

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://cleverhumanizer.ai/ai-detector",
    "Origin": "https://cleverhumanizer.ai",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "X-XSRF-TOKEN": xsrf_token,
}

# Load planned groups
with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    all_paras = json.load(f)

prose_paras = [p for p in all_paras if p["type"] == "prose"]

groups = []
current_group_paras = []
current_group_words = 0
current_group_section = None

for p in prose_paras:
    p_sec = p["section"]
    broad_sec = p_sec.split()[0] if p_sec else ""
    
    if current_group_paras:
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

cache_file = Path("scripts/detector_cache.json")
cache = {}
if cache_file.exists():
    try:
        cache = json.loads(cache_file.read_text(encoding="utf-8"))
    except Exception:
        cache = {}

results = []

print(f"Starting AI detection audit across {len(groups)} groups...")

for g in groups:
    gid = str(g["group_id"])
    text = g["text"]
    
    if gid in cache:
        print(f"Group {gid}: using cached result (AI Score: {cache[gid].get('ai_score')}%)")
        res = cache[gid]
    else:
        print(f"Submitting Group {gid} ({g['word_count']} words, section: {g['section'][:30]})...")
        payload = {
            "text": text,
            "type_generation": "detector"
        }
        
        # Submit job
        try:
            submit_resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=headers, json=payload, timeout=20)
            if submit_resp.status_code not in (200, 201, 202):
                print(f"  Error submitting group {gid}: status {submit_resp.status_code}, {submit_resp.text[:200]}")
                continue
            
            sub_data = submit_resp.json()
            job_id = sub_data.get("job_id") or sub_data.get("uuid") or sub_data.get("id")
            if not job_id:
                print(f"  Error: No job_id returned for group {gid}: {sub_data}")
                continue
            
            # Poll status
            completed = False
            for poll_attempt in range(20):
                time.sleep(2)
                poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}", headers=headers, timeout=20)
                if poll_resp.status_code == 200:
                    poll_data = poll_resp.json()
                    if poll_data.get("status") == "completed":
                        res = poll_data.get("result", {})
                        res["status"] = "completed"
                        cache[gid] = res
                        cache_file.write_text(json.dumps(cache, indent=2), encoding="utf-8")
                        completed = True
                        print(f"  Completed! AI Score: {res.get('ai_score')}%, Verdict: {res.get('verdict')}")
                        break
                    elif poll_data.get("status") in ("failed", "error"):
                        print(f"  Job failed: {poll_data}")
                        break
            if not completed:
                print(f"  Warning: Polling timed out for group {gid}")
                continue
        except Exception as e:
            print(f"  Exception for group {gid}: {e}")
            continue

    g_res = dict(g)
    g_res["detection"] = res
    results.append(g_res)
    time.sleep(1)

with open("scripts/detection_audit_complete.json", "w", encoding="utf-8") as f:
    json.dump(results, f, indent=2)

print(f"\nAudit complete! Saved {len(results)} evaluated groups to scripts/detection_audit_complete.json")
