with open('ver4_all_paragraphs.txt', encoding='utf-8') as f:
    text = f.read()

paras = text.split('=== P')

for i in range(1, len(paras)):
    lines = paras[i].strip().split('\n')
    p_num = lines[0].split()[0]
    p_content = '\n'.join(lines[1:]).strip()
    if not p_content:
        continue
    # print headers and long text snippets
    if p_content.startswith(('1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.', '10.', '11.', '12.', '13.', '14.', '15.', '16.', '17.', '18.', '19.', '20.', 'Appendix', 'Abstract', 'Keywords', 'Table', 'Figure')):
        print(f"[P{p_num}] {p_content[:70]}")
    elif len(p_content.split()) > 20:
        # Check first 50 chars
        # print first few paragraphs of each section
        pass
