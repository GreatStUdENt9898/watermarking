with open("src/web/static/index.html", "r", encoding="utf-8") as f:
    text = f.read()

import re
print("Length:", len(text))
for m in re.finditer(r'id="([^"]+)"', text):
    val = m.group(1)
    if any(k in val.lower() for k in ["tab", "section", "leaderboard", "analyze", "upload", "model", "test"]):
        print("  ID:", val)
