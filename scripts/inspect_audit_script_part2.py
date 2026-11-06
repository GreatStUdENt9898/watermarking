with open('scripts/train_and_audit_all_models.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('all_masks_flat.extend')
if idx != -1:
    print(text[idx:idx+2000])
