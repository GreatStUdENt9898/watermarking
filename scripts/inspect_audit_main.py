with open('scripts/train_and_audit_all_models.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('def main():')
if idx != -1:
    print(text[idx:idx+3500])
