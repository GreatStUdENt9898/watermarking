import requests
import re

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
resp = requests.get('https://journalfinder.elsevier.com/', headers=headers)
html = resp.text

# Find script files
scripts = re.findall(r'src="(/_next/static/chunks/[^"]+)"', html)
print("Chunks:", len(scripts))

for s in scripts:
    s_url = "https://journalfinder.elsevier.com" + s
    s_resp = requests.get(s_url, headers=headers)
    if "recommend" in s_resp.text.lower() or "match" in s_resp.text.lower():
        # find urls in chunk
        urls = re.findall(r'["\'](https?://[^"\']+|/[^"\']+)["\']', s_resp.text)
        endpoints = [u for u in urls if any(k in u for k in ["journal", "search", "match", "api", "v1", "recommend"])]
        if endpoints:
            print(f"Chunk {s} endpoints:", set(endpoints[:10]))
