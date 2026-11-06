import requests
import re

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

resp2 = requests.get("https://journalsuggester.springer.com/", headers=headers, timeout=10)
print("Springer HTML length:", len(resp2.text))
forms = re.findall(r'<form[^>]*>', resp2.text, re.IGNORECASE)
print("Springer forms:", forms)

inputs = re.findall(r'<input[^>]*>', resp2.text, re.IGNORECASE)
print("Springer inputs:", inputs[:10])

textareas = re.findall(r'<textarea[^>]*>', resp2.text, re.IGNORECASE)
print("Springer textareas:", textareas)

scripts = re.findall(r'<script[^>]*src="([^"]+)"', resp2.text, re.IGNORECASE)
print("Springer script srcs:", scripts)
