import base64
import json
import os
from pathlib import Path
import time
import urllib.parse
import urllib.request
import urllib.error

cookies_file = Path("secrets/clever_cookies.txt")
cookie_str = cookies_file.read_text(encoding="utf-8").strip()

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
    csrf_token = json.loads(resp.read().decode("utf-8")).get("token")

guest_token = base64.b64encode(os.urandom(32)).decode("ascii").replace("+", "-").replace("/", "_").rstrip("=")
boundary = "----WebKitFormBoundary" + base64.b64encode(os.urandom(16)).decode("ascii")

with open("scripts/ver4_all_paras.json", "r", encoding="utf-8") as f:
    all_paras = json.load(f)

text = all_paras[26]["text"]
print(f"Submitting P[26] ({len(text.split())} words)...")

fields = {
    "_token": csrf_token,
    "text": text,
    "html": f"<p>{text}</p>",
    "style": "academic",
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

print("Submit response:", res_data)
job_id = res_data.get("job_id")
print("Job ID:", job_id)

if job_id:
    poll_url = f"https://cleverhumanizer.ai/humanize-jobs/{job_id}"
    poll_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://cleverhumanizer.ai/",
        "Accept": "application/json",
        "Cookie": cookie_str,
    }
    for i in range(15):
        time.sleep(2)
        poll_req = urllib.request.Request(poll_url, headers=poll_headers)
        with urllib.request.urlopen(poll_req, timeout=15) as poll_resp:
            p_data = json.loads(poll_resp.read().decode("utf-8"))
            print(f"Poll {i+1} status: {p_data.get('status')}")
            if p_data.get("status") == "completed":
                print("Completed keys:", list(p_data.keys()))
                if "result" in p_data:
                    print("Result keys:", list(p_data["result"].keys()))
                    print("Result text:", p_data["result"].get("text", "")[:300])
                else:
                    print("Data text:", p_data.get("text", "")[:300])
                break
            elif p_data.get("status") in ["failed", "error"]:
                print("Failed:", p_data)
                break
