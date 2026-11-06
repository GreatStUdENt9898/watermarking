with open('docs/FINAL_VALIDATION_REPORT.md', encoding='utf-8') as f:
    text = f.read()
    idx = text.find('0.8277')
    if idx != -1:
        print(text[idx-300:idx+800])
