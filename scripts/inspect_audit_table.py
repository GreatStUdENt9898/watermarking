with open('docs/DATASET_AND_EVALUATION_AUDIT.md', encoding='utf-8') as f:
    text = f.read()

idx = text.find('DeepLabV3')
if idx != -1:
    print(text[idx-1000:idx+1500])
