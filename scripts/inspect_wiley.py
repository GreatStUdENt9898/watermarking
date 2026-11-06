import requests
import re

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
resp = requests.get('https://journalfinder.wiley.com/', headers=headers)
html = resp.text

# Find form or api endpoints
forms = re.findall(r'<form[^>]*>', html)
print("Wiley forms:", forms)

textareas = re.findall(r'<textarea[^>]*>', html)
print("Wiley textareas:", textareas)

inputs = re.findall(r'<input[^>]*>', html)
print("Wiley inputs:", inputs)

scripts = re.findall(r'<script[^>]*src="([^"]+)"', html)
print("Wiley scripts:", scripts)

# Search for api or fetch or post
matches = re.findall(r'["\'](https?://[^"\']*(?:api|search|recommend|journal)[^"\']*)["\']', html)
print("Wiley potential endpoints:", set(matches))
