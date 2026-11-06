import requests
import json
import urllib.parse
import time
from pathlib import Path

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

det_headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://cleverhumanizer.ai/ai-detector",
    "Origin": "https://cleverhumanizer.ai",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "X-XSRF-TOKEN": xsrf_token,
}

p128_refined = (
    "A major issue with deep learning for forensics is data leakage between training, validation and test sets. "
    "This happens when the original image and modified version of an image are present within different splits, "
    "causing neural networks to memorise scene background features. To avoid this, we implemented a group-aware "
    "splitting protocol: all original master images, spliced derivatives, and copy-move variants sharing a canonical "
    "scene group identifier are strictly confined to the same partition. Table 5 details the exhaustive verification "
    "tests conducted across the partitioned 70/15/15 split (2,228 train, 478 val, 478 test = 3,184 total samples), "
    "confirming zero leakage across all audited criteria."
)

payload = {"text": p128_refined, "type_generation": "detector"}
resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=det_headers, json=payload)
job_id = resp.json().get("job_id")
print("Job ID:", job_id)

if job_id:
    for i in range(15):
        time.sleep(2)
        poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}", headers=det_headers)
        poll_data = poll_resp.json()
        if poll_data.get("status") == "completed":
            res = poll_data.get("result", {})
            print(f"P128 Refined AI Score: {res.get('ai_score')}%, Verdict: {res.get('verdict')}")
            break
