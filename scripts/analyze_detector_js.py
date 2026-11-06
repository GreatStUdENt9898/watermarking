import requests
import re
import os

cookies_file = "secrets/clever_cookies.txt"
with open(cookies_file, "r", encoding="utf-8") as f:
    cookie_str = f.read().strip()

cookies = {}
for part in cookie_str.split(";"):
    if "=" in part:
        k, v = part.strip().split("=", 1)
        cookies[k] = v

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://cleverhumanizer.ai/ai-detector",
}

js_url = "https://cleverhumanizer.ai/assets/js/ai-detector.min.js?v=1793262713"
resp = requests.get(js_url, headers=headers, cookies=cookies)
print("JS status:", resp.status_code)
js_text = resp.text

with open("scripts/ai_detector.min.js", "w", encoding="utf-8") as f:
    f.write(js_text)

print("Saved JS file, length:", len(js_text))

# Search for endpoints or urls or fetch or post
urls = re.findall(r'["\'](/[^"\']+)["\']', js_text)
print("Endpoints found:", set(urls))

# Search for fetch or $.ajax or axios
matches = re.findall(r'(?:fetch|url\s*:|post|ajax)\s*\(?[^,;)]+', js_text, re.IGNORECASE)
for m in matches[:20]:
    print("Match:", m)
