import os, glob

for p in glob.glob('scripts/*.py'):
    with open(p, encoding='utf-8') as f:
        text = f.read()
        if '0.8277' in text:
            print(f"Found 0.8277 in {p}")
        if '0.8192' in text:
            print(f"Found 0.8192 in {p}")
