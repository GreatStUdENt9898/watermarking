import sys

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

with open('Research_Paper_Final/Final_Submission/Experimental_Figures/generate_figures.py', 'r', encoding='utf-8') as f:
    text = f.read()

print("Length of generate_figures.py:", len(text))

# Find Figure 3 and Figure 5 in generate_figures.py
for fig_num in [3, 5]:
    pos = text.find(f"Figure {fig_num}")
    if pos == -1:
        pos = text.find(f"figure_{fig_num}")
    if pos == -1:
        pos = text.find(f"fig{fig_num}")
    print(f"\n=== Context for Figure {fig_num} (around {pos}) ===")
    if pos != -1:
        print(text[max(0, pos-100):min(len(text), pos+1500)])
