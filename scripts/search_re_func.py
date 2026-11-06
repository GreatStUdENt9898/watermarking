with open("scripts/ai_detector.min.js", "r", encoding="utf-8") as f:
    js = f.read()

pos = js.find("function re(")
if pos != -1:
    print(js[pos:pos+500])
else:
    print("function re( not found")
