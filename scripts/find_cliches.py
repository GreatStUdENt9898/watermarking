with open('ver4_all_paragraphs.txt', encoding='utf-8') as f:
    text = f.read()

paras = text.split('=== P')

cliches = [
    'testament', 'tapestry', 'beacon', 'pivotal', 'delve', 'delves', 'delving',
    'plethora', 'myriad', 'paramount', 'furthermore', 'moreover', 'in conclusion',
    'it is worth noting', 'it is important to note', 'crucial role', 'crucially',
    'not only', 'sheds light', 'serves as', 'game-changer', 'revolutionize',
    'fosters', 'fostering', 'holistic', 'seamless', 'seamlessly'
]

hits = []
for i in range(1, len(paras)):
    lines = paras[i].strip().split('\n')
    p_num = lines[0].split()[0]
    p_content = '\n'.join(lines[1:]).strip()
    
    found = [w for w in cliches if f" {w} " in f" {p_content.lower()} "]
    if found:
        hits.append((p_num, found, p_content))

print(f"Total paragraphs with AI cliches: {len(hits)}")
for p_num, found, p_content in hits:
    print(f"[P{p_num}] Clichés: {found}")
    print(f"  Snippet: {p_content[:140]}...")
