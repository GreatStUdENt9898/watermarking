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

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://cleverhumanizer.ai/ai-detector",
    "Origin": "https://cleverhumanizer.ai",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "X-XSRF-TOKEN": xsrf_token,
}

humanized_text = "Image authentication was originally performed using public key cryptography systems where the pixel data of the image was hashed using a standard hashing algorithm (MD5 / SHA-1) and then signed using RSA. Modern methods now use the Edwards-Curve Digital Signature Algorithm (Ed25519 / EdDSA) defined in RFC 8032 [21] due to its high performance, small 64 byte signature size and strong 128-bit security [1]. In addition, industry-wide solutions such as the Coalition for Content Provenance and Authenticity (C2PA) have been developed to provide standards for metadata-based image authentication. This involves signing edits, camera and author information using cryptographic signatures and placing this information within the header of the asset [8]. The issue with this method is that the information can be removed by content delivery networks, social media and messaging applications as they often remove EXIF and C2PA information during the transcoding process."

payload = {
    "text": humanized_text,
    "type_generation": "detector"
}

resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=headers, json=payload)
data = resp.json()
job_id = data.get("job_id")
print("Submitted to detector, job_id:", job_id)

if job_id:
    for i in range(15):
        time.sleep(2)
        poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}", headers=headers)
        poll_data = poll_resp.json()
        if poll_data.get("status") == "completed":
            res = poll_data.get("result", {})
            print("AI Score on Humanized Text:", res.get("ai_score"), "%")
            print("Verdict:", res.get("verdict"))
            break
