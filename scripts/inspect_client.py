with open('scripts/refine_entire_paper.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('class CleverHumanizerClient')
if idx != -1:
    print(text[idx:idx+2500])
