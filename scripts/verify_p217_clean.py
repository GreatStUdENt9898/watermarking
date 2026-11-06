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

det_headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://cleverhumanizer.ai/ai-detector",
    "Origin": "https://cleverhumanizer.ai",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "X-XSRF-TOKEN": xsrf_token,
}

p217_clean = (
    "This research proposed an end-to-end two-part image authentication system that solves the problem of actively "
    "authenticating an image using cryptography and passively authenticating an image using neural networks. The system "
    "was implemented by embedding an Ed25519 signature into the mid-frequency DCT coefficients using differential Quantization "
    "Index Modulation whilst signing the container digest in a manifest. This avoids the hashing paradox whilst maintaining "
    "transparency (41.48 dB PSNR, 0.9459 SSIM). When tested on a benchmark dataset using seven different retrained neural networks, "
    "we found that DeepLabV3 had the best in-domain performance (Test Dice = 0.8363, IoU = 0.7186). However, MVSS-Net had the best "
    "overall performance with a high inference speed of 37.97 FPS (26.34 ms) and high authentic specificity of 99.06%. "
    "A six-state decision arbiter was used to distinguish between benign distribution translations and localised adversarial attacks. "
    "We also tested the system across multiple datasets and five different seeds to confirm that the performance limits observed "
    "are genuine and not due to random sampling. This provides a reliable basis for verifying media authenticity."
)

payload = {"text": p217_clean, "type_generation": "detector"}
resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=det_headers, json=payload)
job_id = resp.json().get("job_id")

if job_id:
    for i in range(15):
        time.sleep(2)
        poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}", headers=det_headers)
        poll_data = poll_resp.json()
        if poll_data.get("status") == "completed":
            res = poll_data.get("result", {})
            print(f"Clean P217 AI Score: {res.get('ai_score')}%, Verdict: {res.get('verdict')}")
            break
