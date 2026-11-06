import requests
import re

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
}

resp = requests.get("https://cleverhumanizer.ai/ai-detector", headers=headers, cookies=cookies)
html = resp.text

# Find data-submit-url
matches = re.findall(r'data-submit-url="([^"]+)"', html)
print("data-submit-url:", matches)

matches_all = re.findall(r'data-([a-z\-]+)="([^"]+)"', html)
for k, v in matches_all:
    if "url" in k or "detector" in k or "status" in k or "submit" in k or "cancel" in k:
        print(f"data-{k}: {v}")

csrf = re.findall(r'name="csrf-token" content="([^"]+)"', html)
print("csrf-token:", csrf)
