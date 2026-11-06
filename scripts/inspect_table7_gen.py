with open('Research_Paper_Final/Scripts/generate_tables.py') as f:
    text = f.read()

idx = text.find('Table 7')
if idx == -1:
    idx = text.find('table_7')
if idx == -1:
    idx = text.find('Table_07')
print(f"Index: {idx}")
if idx != -1:
    print(text[idx-100:idx+2500])
