import requests
import json
import urllib.parse
import time

cookies_file = "secrets/clever_cookies.txt"
with open(cookies_file, "r", encoding="utf-8") as f:
    cookie_str = f.read().strip()

cookies = {}
for part in cookie_str.split(";"):
    if "=" in part:
        k, v = part.strip().split("=", 1)
        cookies[k] = v

xsrf_token = urllib.parse.unquote(cookies.get("XSRF-TOKEN", ""))

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://cleverhumanizer.ai/ai-detector",
    "Origin": "https://cleverhumanizer.ai",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "X-XSRF-TOKEN": xsrf_token,
}

test_text = "Digital watermarking embeds imperceptible signals into media to protect copyright, verify integrity, and trace provenance. Recent advancements leverage deep neural networks to improve robustness against various image degradations."

payload = {
    "text": test_text,
    "type_generation": "detector"
}

resp = requests.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=headers, cookies=cookies, json=payload)
print("Status:", resp.status_code)
print("Response headers:", resp.headers)
try:
    data = resp.json()
    print("Response JSON:", json.dumps(data, indent=2))
except Exception as e:
    print("Response text:", resp.text[:500])
