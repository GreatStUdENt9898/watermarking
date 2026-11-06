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
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
        print("Homepage loaded successfully.")
        titles = re.findall(r"<title>(.*?)</title>", html, re.I)
        print("Title:", titles)
        
        # Look for buttons, forms, endpoints, API routes
        routes = re.findall(r'["\'](/[^"\'\s>]+)["\']', html)
        interesting = [r for r in set(routes) if any(k in r.lower() for k in ["detect", "check", "scan", "score", "ai", "humanize", "rewrite"])]
        print("Interesting routes found:")
        for r in interesting:
            print(" -", r)
except Exception as e:
    print("Error:", e)
