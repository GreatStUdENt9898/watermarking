with open("scripts/ai_detector.min.js", "r", encoding="utf-8") as f:
    js = f.read()

# Let's search for "POST" occurrences
idx = 0
while True:
    pos = js.find('POST', idx)
    if pos == -1:
        break
    print(f"\n--- POST around {pos} ---")
    start = max(0, pos - 250)
    end = min(len(js), pos + 350)
    print(js[start:end])
    idx = pos + 1
