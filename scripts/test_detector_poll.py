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

test_text = (
    "Digital watermarking embeds imperceptible signals into media to protect copyright, verify integrity, "
    "and trace provenance across complex digital distribution pipelines. Recent advancements leverage deep "
    "neural networks to improve robustness against various image degradations such as JPEG compression, blurring, "
    "cropping, and noise addition. However, balancing perceptual quality, robust recovery under severe channel distortion, "
    "and computational complexity remains a critical challenge. In this paper, we propose a dual-branch end-to-end "
    "framework that integrates discrete cosine transform quantization index modulation with deep feature extraction. "
    "Extensive experimental validations demonstrate competitive localization and extraction accuracy compared to state-of-the-art methods."
)

payload = {
    "text": test_text,
    "type_generation": "detector"
}

resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=headers, json=payload)
data = resp.json()
print("Submit Status:", resp.status_code)
print("Submit Data:", json.dumps(data, indent=2))

job_id = data.get("job_id") or data.get("uuid") or data.get("id")
if job_id:
    status_url = f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}"
    print(f"Polling {status_url}...")
    for i in range(20):
        time.sleep(2)
        poll_resp = session.get(status_url, headers=headers)
        poll_data = poll_resp.json()
        print(f"Poll {i+1} status: {poll_resp.status_code}, state: {poll_data.get('status')}")
        if poll_data.get("status") == "completed" or "result" in poll_data or "detection" in poll_data or "report" in poll_data:
            print("Completed Result Keys:", list(poll_data.keys()))
            if "result" in poll_data:
                print("Result summary:", json.dumps(poll_data["result"], indent=2)[:1000])
            else:
                print("Poll data full:", json.dumps(poll_data, indent=2)[:1500])
            break
