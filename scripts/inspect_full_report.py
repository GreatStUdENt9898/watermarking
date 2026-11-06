with open('research_deliverables/reports/FULL_RESEARCH_REPORT.md', encoding='utf-8') as f:
    text = f.read()

idx = text.find('0.8277')
if idx != -1:
    print(text[idx-400:idx+600])
