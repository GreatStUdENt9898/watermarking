import urllib.request
import re
from pathlib import Path

COOKIE_FILE = Path("secrets/clever_cookies.txt")
cookie_str = COOKIE_FILE.read_text(encoding="utf-8").strip() if COOKIE_FILE.exists() else ""

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Cookie": cookie_str
}

req = urllib.request.Request("https://cleverhumanizer.ai/", headers=headers)
with urllib.request.urlopen(req, timeout=15) as resp:
    html = resp.read().decode("utf-8", errors="ignore")

# Find javascript files
scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', html)
print("Scripts:")
for s in scripts:
    print(" -", s)

# Find any API URLs mentioned in the HTML
apis = re.findall(r'https?://[^\s"\'<>]+', html)
print("\nExternal URLs:")
for a in set(apis):
    if "clever" in a:
        print(" -", a)
