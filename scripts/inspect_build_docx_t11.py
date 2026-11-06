with open('scripts/build_publication_paper_docx.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('Table 11')
while idx != -1:
    print('Found Table 11 at:', idx)
    print(text[idx:idx+500])
    print('='*50)
    idx = text.find('Table 11', idx+1)
