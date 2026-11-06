import docx
from docx.shared import Pt

doc = docx.Document("Final_Research_Paper_ver4.docx")

for idx in [4, 26, 128, 217]:
    p = doc.paragraphs[idx]
    print(f"\nP[{idx}] Style: {p.style.name}")
    print(f"Alignment: {p.alignment}")
    print(f"Number of runs: {len(p.runs)}")
    for r_i, r in enumerate(p.runs[:5]):
        print(f"  Run {r_i}: font={r.font.name}, size={r.font.size}, bold={r.bold}, italic={r.italic}, text={repr(r.text[:30])}")
