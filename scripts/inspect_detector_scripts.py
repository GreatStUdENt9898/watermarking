import urllib.request
import re
from pathlib import Path

COOKIE_FILE = Path("secrets/clever_cookies.txt")
cookie_str = COOKIE_FILE.read_text(encoding="utf-8").strip() if COOKIE_FILE.exists() else ""

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Cookie": cookie_str
}

req = urllib.request.Request("https://cleverhumanizer.ai/ai-detector", headers=headers)
with urllib.request.urlopen(req, timeout=15) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

# Find scripts specifically loaded on the ai-detector page
scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html)
for s in scripts:
    if "detector" in s or "ai" in s:
        print("Detector script:", s)

# Print inline script 23
scripts_content = re.findall(r'<script[^>]*>([\s\S]*?)</script>', html)
for i, sc in enumerate(scripts_content):
    if "ai-detection" in sc or "detect" in sc:
        print(f"\n--- Script {i} content snippet ---")
        print(sc[:1000])
