with open('scripts/train_and_audit_all_models.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('evaluate_checkpoint')
if idx == -1:
    idx = text.find('def evaluate')
print(f"Index: {idx}")
if idx != -1:
    print(text[idx:idx+2500])
