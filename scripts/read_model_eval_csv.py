import sys

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

with open('Research_Paper_Final/Final_Submission/Model_Evaluation.csv', 'r', encoding='utf-8') as f:
    print(f.read())
