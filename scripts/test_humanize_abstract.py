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
                res_text = data_field.get("text") or data_field.get("text2")
                if res_text:
                    return res_text
            elif p_data.get("status") in ["failed", "error"]:
                print(f"  Job failed: {p_data}")
                return text

    print("  Polling timed out.")
    return text

with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    all_paras = json.load(f)

abstract_text = all_paras[4]["text"]
print(f"Original Abstract ({len(abstract_text.split())} words):")
print(abstract_text)

# Tokenize protective elements
tokens = []
def protect(m):
    idx = len(tokens)
    tokens.append(m.group(0))
    return f"[[TOKEN_{idx}]]"

# Patterns to protect: numbers in parentheses, equations, Greek letters
protected_text = abstract_text
protected_text = re.sub(r'\(Test Dice = 0\.8363, IoU = 0\.7186\)', protect, protected_text)
protected_text = re.sub(r'\(Dice = 0\.6745\)', protect, protected_text)
protected_text = re.sub(r'\(Dice = 0\.6521\)', protect, protected_text)
protected_text = re.sub(r'0\.6479 Test Dice', protect, protected_text)
protected_text = re.sub(r'0\.9906', protect, protected_text)
protected_text = re.sub(r'26\.34 ms \(37\.97 FPS\)', protect, protected_text)
protected_text = re.sub(r'\(where it achieves 0\.7045 Dice\)', protect, protected_text)
protected_text = re.sub(r'\(τ = 0\.9998\)', protect, protected_text)
protected_text = re.sub(r'0\.94%', protect, protected_text)
protected_text = re.sub(r'41\.48 dB PSNR', protect, protected_text)
protected_text = re.sub(r'0\.9459 SSIM', protect, protected_text)
protected_text = re.sub(r'\(Q ≥ 85\)', protect, protected_text)
protected_text = re.sub(r'\(σ ≤ 5\)', protect, protected_text)
protected_text = re.sub(r'32\.2% and 50\.1%', protect, protected_text)
protected_text = re.sub(r'\(p ≥ 0\.05\)', protect, protected_text)

print("\nSubmitting protected abstract to Clever Humanizer...")
humanized_abstract = humanize_passage(protected_text, csrf_token, cookie_str)

# Restore tokens
restored_abstract = humanized_abstract
for idx, val in enumerate(tokens):
    restored_abstract = restored_abstract.replace(f"[[TOKEN_{idx}]]", val)
    restored_abstract = restored_abstract.replace(f"[[token_{idx}]]", val)
    restored_abstract = restored_abstract.replace(f"[TOKEN_{idx}]", val)

print("\nHumanized & Restored Abstract:")
print(restored_abstract)

# Now test restored abstract in detector!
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
det_payload = {"text": restored_abstract, "type_generation": "detector"}
det_resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=det_headers, json=det_payload)
det_job_id = det_resp.json().get("job_id")
print("Detector job ID:", det_job_id)

if det_job_id:
    for i in range(15):
        time.sleep(2)
        poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{det_job_id}", headers=det_headers)
        poll_data = poll_resp.json()
        if poll_data.get("status") == "completed":
            res = poll_data.get("result", {})
            print(f"\nFinal AI Score on Restored Abstract: {res.get('ai_score')}%")
            print(f"Final Verdict: {res.get('verdict')}")
            break
