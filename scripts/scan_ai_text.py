import docx
import re
from collections import Counter

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

ai_markers = [
    r'\bcrucially\b', r'\bmoreover\b', r'\bfurthermore\b', r'\badditionally\b',
    r'\bit is important to note\b', r'\bit is worth noting\b', r'\btestament\b',
    r'\btapestry\b', r'\bpivotal\b', r'\bunderscores\b', r'\bdelve\b', r'\bdelves\b',
    r'\bin summary\b', r'\bcomprehensive\b', r'\bholistic\b', r'\brobust\b',
    r'\bseamlessly\b', r'\bgroundbreaking\b', r'\bgame-changing\b', r'\bparadigm\b'
]

marker_counts = Counter()
flagged_paras = []

for i, p in enumerate(doc.paragraphs):
    text = p.text.strip()
    if not text:
        continue
    # skip headers and short lines
    if len(text.split()) < 10:
        continue
    
    matches = []
    for m in ai_markers:
        found = re.findall(m, text, re.IGNORECASE)
        if found:
            marker_counts[m] += len(found)
            matches.extend(found)
    
    if len(matches) >= 2:
        flagged_paras.append((i, len(matches), matches, text[:100]))

print(f"Total non-empty long paragraphs: {len([p for p in doc.paragraphs if len(p.text.split()) >= 10])}")
print("\nTop AI Markers detected:")
for m, c in marker_counts.most_common(15):
    print(f"  {m}: {c}")

print(f"\nParagraphs with >=2 AI markers: {len(flagged_paras)}")
for idx, count, m_list, snippet in flagged_paras[:10]:
    print(f"  P{idx} ({count} markers: {m_list}): {snippet}...")
