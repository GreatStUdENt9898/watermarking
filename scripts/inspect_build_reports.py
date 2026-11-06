with open('scripts/build_updated_research_reports.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('0.8277')
if idx != -1:
    print(text[idx-400:idx+600])
