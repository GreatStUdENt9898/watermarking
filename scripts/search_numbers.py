import os, glob

search_terms = ['0.8277', '0.8192', '0.6983', '0.7188', '0.8363', '0.6745', '0.6479']

for root, dirs, files in os.walk('.'):
    # skip .git and node_modules
    if '.git' in root or '.venv' in root or '__pycache__' in root:
        continue
    for f in files:
        if f.endswith(('.csv', '.json', '.py', '.txt', '.md', '.log')):
            path = os.path.join(root, f)
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                    content = fh.read()
                    matches = [term for term in search_terms if term in content]
                    if matches:
                        print(f"{path}: matched {matches}")
            except Exception as e:
                pass
