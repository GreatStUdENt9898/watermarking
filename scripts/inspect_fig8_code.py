with open('Research_Paper_Final/Scripts/generate_figures.py', encoding='utf-8') as f:
    text = f.read()

idx = text.find('def generate_fig8')
if idx != -1:
    print(text[idx:idx+3000])
