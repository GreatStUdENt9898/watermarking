with open('scripts/build_publication_paper_docx.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('0.8363')
if idx != -1:
    print(text[idx-400:idx+600])
