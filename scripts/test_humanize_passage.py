import base64
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

cookies_file = Path("secrets/clever_cookies.txt")
cookie_str = cookies_file.read_text(encoding="utf-8").strip()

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
print("Fetched CSRF token:", csrf_token[:20], "...")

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
    headers = {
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

    req = urllib.request.Request(rewrite_url, data=bytes(body), headers=headers, method="POST")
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
            poll_data = json.loads(poll_resp.read().decode("utf-8"))
            if poll_data.get("status") == "completed":
                # Result is in result or output or text
                res = poll_data.get("result", {})
                res_text = res.get("text") or res.get("output") or poll_data.get("text") or poll_data.get("output")
                if res_text:
                    return res_text
            elif poll_data.get("status") in ["failed", "error"]:
                print(f"  Job failed: {poll_data}")
                return text

    print("  Polling timed out.")
    return text

# Test with P[26]
with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    all_paras = json.load(f)

test_p26 = all_paras[26]["text"]
print("\nOriginal P[26]:")
print(test_p26)

print("\nSubmitting to Clever Humanizer...")
humanized_p26 = humanize_passage(test_p26, csrf_token, cookie_str)
print("\nHumanized P[26]:")
print(humanized_p26)
