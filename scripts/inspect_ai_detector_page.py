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
try:
    with urllib.request.urlopen(req, timeout=15) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
        print("AI Detector page loaded.")
        titles = re.findall(r"<title>(.*?)</title>", html, re.I)
        print("Title:", titles)
        
        # Look for forms, inputs, endpoints
        forms = re.findall(r'<form[^>]*action=["\']([^"\']+)["\']', html)
        print("Forms actions:", forms)
        
        # Look for fetch or ajax calls in script tags
        scripts_content = re.findall(r'<script[^>]*>([\s\S]*?)</script>', html)
        print(f"Inline scripts found: {len(scripts_content)}")
        for i, sc in enumerate(scripts_content):
            calls = re.findall(r'(/[^"\'\s)]+)', sc)
            interesting = [c for c in calls if any(k in c for k in ["detect", "check", "scan", "api", "ai"])]
            if interesting:
                print(f"Script {i} routes:", interesting[:5])
except Exception as e:
    print("Error:", e)
