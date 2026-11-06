with open('scripts/train_and_audit_all_models.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('evaluate_on_untouched_test_set(')
if idx != -1:
    print(text[idx-1000:idx+200])
