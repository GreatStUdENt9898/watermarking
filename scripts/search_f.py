with open("scripts/ai_detector.min.js", "r", encoding="utf-8") as f:
    js = f.read()

# Let's check how f is defined in that scope
pos = js.find('function re()')
print(js[pos-300:pos])
