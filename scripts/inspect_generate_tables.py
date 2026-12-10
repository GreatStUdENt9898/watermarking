import sys

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

with open('Research_Paper_Final/Final_Submission/Experimental_Figures/generate_tables.py', 'r', encoding='utf-8') as f:
    text = f.read()

pos = text.find("Table 7")
if pos != -1:
    print(text[pos:pos+2500])
else:
    print("Table 7 not found in generate_tables.py")
