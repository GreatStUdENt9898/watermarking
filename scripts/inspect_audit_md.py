with open('docs/DATASET_AND_EVALUATION_AUDIT.md', encoding='utf-8') as f:
    text = f.read()

idx = text.find('0.8363')
if idx != -1:
    print(text[idx-300:idx+800])
