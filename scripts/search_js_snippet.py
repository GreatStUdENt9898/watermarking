with open("scripts/ai_detector.min.js", "r", encoding="utf-8") as f:
    js = f.read()

idx = 0
while True:
    pos = js.find("window.location.pathname", idx)
    if pos == -1:
        break
    print(f"--- Context around {pos} ---")
    start = max(0, pos - 200)
    end = min(len(js), pos + 400)
    print(js[start:end])
    idx = pos + 1
