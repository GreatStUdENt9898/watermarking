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

# Let's test checking the Abstract (paragraph 4) of Final_Research_Paper_ver4.docx
import docx
doc = docx.Document("Final_Research_Paper_ver4.docx")
abstract_text = doc.paragraphs[4].text.strip()
print("Abstract word count:", len(abstract_text.split()))

payload = {
    "text": abstract_text,
    "type_generation": "detector"
}

resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=headers, json=payload)
data = resp.json()
print("Submit Status:", resp.status_code)
job_id = data.get("job_id")
print("Job ID:", job_id)

if job_id:
    for i in range(15):
        time.sleep(2)
        poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}", headers=headers)
        poll_data = poll_resp.json()
        if poll_data.get("status") == "completed":
            res = poll_data["result"]
            print("AI Score:", res.get("ai_score"))
            print("Verdict:", res.get("verdict"))
            print("Sentences count:", len(res.get("sentence_details", [])))
            for s in res.get("sentence_details", []):
                print(f"  Sentence [{s.get('index')}] Color: {s.get('color')} Text: {s.get('text')[:60]}...")
            break
