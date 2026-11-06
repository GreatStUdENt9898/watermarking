import base64
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request
import requests

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

cookies_file = Path("secrets/clever_cookies.txt")
cookie_str = cookies_file.read_text(encoding="utf-8").strip()

cookies = {}
for part in cookie_str.split(";"):
    if "=" in part:
        k, v = part.strip().split("=", 1)
        cookies[k] = v

xsrf_token = urllib.parse.unquote(cookies.get("XSRF-TOKEN", ""))

def get_csrf_token(cookie_str: str) -> str:
    token_url = "https://cleverhumanizer.ai/csrf-token"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://cleverhumanizer.ai/",
        "Accept": "application/json",
        "X-Requested-With": "XMLHttpRequest",
        "Cookie": cookie_str,
    }
    req = urllib.request.Request(token_url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        return data.get("token")

csrf_token = get_csrf_token(cookie_str)

def humanize_passage(text: str, csrf_token: str, cookie_str: str, style: str = "academic") -> str:
    guest_token = base64.b64encode(os.urandom(32)).decode("ascii").replace("+", "-").replace("/", "_").rstrip("=")
    boundary = "----WebKitFormBoundary" + base64.b64encode(os.urandom(16)).decode("ascii")

    fields = {
        "_token": csrf_token,
        "text": text,
        "html": f"<p>{text}</p>",
        "style": style,
        "type_generation": "humanize",
    }

    body = bytearray()
    for k, v in fields.items():
        body.extend(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode("utf-8"))
    body.extend(f"--{boundary}--\r\n".encode("utf-8"))

    rewrite_url = "https://cleverhumanizer.ai/rewrite"
    post_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Origin": "https://cleverhumanizer.ai",
        "Referer": "https://cleverhumanizer.ai/",
        "X-CSRF-TOKEN": csrf_token,
        "X-Guest-Access-Token": guest_token,
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": f"multipart/form-data; boundary={boundary}",
        "Accept": "application/json",
        "Cookie": cookie_str,
    }

    req = urllib.request.Request(rewrite_url, data=bytes(body), headers=post_headers, method="POST")
    with urllib.request.urlopen(req, timeout=25) as resp:
        res_data = json.loads(resp.read().decode("utf-8"))

    job_id = res_data.get("job_id")
    if not job_id:
        print("  No job_id returned:", res_data)
        return text

    poll_url = f"https://cleverhumanizer.ai/humanize-jobs/{job_id}"
    poll_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://cleverhumanizer.ai/",
        "Accept": "application/json",
        "Cookie": cookie_str,
    }

    for attempt in range(25):
        time.sleep(2)
        poll_req = urllib.request.Request(poll_url, headers=poll_headers)
        with urllib.request.urlopen(poll_req, timeout=15) as poll_resp:
            p_data = json.loads(poll_resp.read().decode("utf-8"))
            if p_data.get("status") == "completed":
                data_field = p_data.get("data", {})
                res_text = data_field.get("text2") or data_field.get("text")
                if res_text:
                    return res_text
            elif p_data.get("status") in ["failed", "error"]:
                print(f"  Job failed: {p_data}")
                return text

    print("  Polling timed out.")
    return text

with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    all_paras = json.load(f)

# Process P[128]
p128_text = all_paras[128]["text"]
print("Submitting P[128]...")
humanized_p128 = humanize_passage(p128_text, csrf_token, cookie_str)
print("Humanized P[128]:", humanized_p128)

time.sleep(2)

# Process P[217]
p217_text = all_paras[217]["text"]
print("\nSubmitting P[217]...")
humanized_p217 = humanize_passage(p217_text, csrf_token, cookie_str)
print("Humanized P[217]:", humanized_p217)

# Check both in detector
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

for name, text in [("P128", humanized_p128), ("P217", humanized_p217)]:
    payload = {"text": text, "type_generation": "detector"}
    resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=det_headers, json=payload)
    job_id = resp.json().get("job_id")
    if job_id:
        for i in range(15):
            time.sleep(2)
            poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}", headers=det_headers)
            poll_data = poll_resp.json()
            if poll_data.get("status") == "completed":
                res = poll_data.get("result", {})
                print(f"\nDetector result for {name}: AI Score: {res.get('ai_score')}%, Verdict: {res.get('verdict')}")
                break
