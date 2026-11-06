with open('docs/DATASET_AND_EVALUATION_AUDIT.md', encoding='utf-8') as f:
    text = f.read()

idx = text.find('### Critical Cross-Dataset Findings')
if idx != -1:
    print(text[idx:idx+2000])
