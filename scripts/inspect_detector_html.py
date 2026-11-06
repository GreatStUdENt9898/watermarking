import requests
from bs4 import BeautifulSoup

cookies_file = "secrets/clever_cookies.txt"
with open(cookies_file, "r", encoding="utf-8") as f:
    cookie_str = f.read().strip()

cookies = {}
for part in cookie_str.split(";"):
    if "=" in part:
        k, v = part.strip().split("=", 1)
        cookies[k] = v

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
}

resp = requests.get("https://cleverhumanizer.ai/ai-detector", headers=headers, cookies=cookies)
soup = BeautifulSoup(resp.text, "html.parser")

# Find elements with data-submit-url or similar
elements = soup.find_all(lambda tag: any(attr.startswith("data-") for attr in tag.attrs))
for el in elements:
    data_attrs = {k: v for k, v in el.attrs.items() if k.startswith("data-")}
    if "data-submit-url" in data_attrs or "data-status-url-template" in data_attrs:
        print(f"Tag: <{el.name}>, attrs:")
        for k, v in data_attrs.items():
            print(f"  {k} = {v}")
