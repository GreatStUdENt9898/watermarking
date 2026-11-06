import requests
import re
import json

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

try:
    resp = requests.get("https://journalfinder.elsevier.com/", headers=headers, timeout=10)
    print("Elsevier status:", resp.status_code)
    # search for api endpoints in html / js
    apis = re.findall(r'["\'](/api/[^"\']+)["\']', resp.text)
    print("Elsevier APIs found:", set(apis))
    # look for scripts
    scripts = re.findall(r'src="([^"]+)"', resp.text)
    print("Elsevier scripts:", [s for s in scripts if "chunk" in s or "main" in s or "app" in s][:5])
except Exception as e:
    print("Elsevier error:", e)

try:
    resp2 = requests.get("https://journalsuggester.springer.com/", headers=headers, timeout=10)
    print("\nSpringer status:", resp2.status_code)
    apis2 = re.findall(r'["\'](/api/[^"\']+)["\']', resp2.text)
    print("Springer APIs found:", set(apis2))
    scripts2 = re.findall(r'src="([^"]+)"', resp2.text)
    print("Springer scripts:", [s for s in scripts2 if "chunk" in s or "main" in s or "app" in s or "js" in s][:5])
except Exception as e:
    print("Springer error:", e)

try:
    resp3 = requests.get("https://journalfinder.wiley.com/", headers=headers, timeout=10)
    print("\nWiley status:", resp3.status_code)
    apis3 = re.findall(r'["\'](/api/[^"\']+)["\']', resp3.text)
    print("Wiley APIs found:", set(apis3))
except Exception as e:
    print("Wiley error:", e)
