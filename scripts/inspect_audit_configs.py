with open('scripts/train_and_audit_all_models.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('models_configs = [')
if idx == -1:
    idx = text.find('models_configs')
if idx != -1:
    print(text[idx:idx+2500])
