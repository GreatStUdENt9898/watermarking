with open('ver4_all_paragraphs.txt', encoding='utf-8') as f:
    text = f.read()

paras = text.split('=== P')
print(f"Total sections parsed: {len(paras)-1}")

# Check P4 (Abstract)
print("--- Abstract (P4) ---")
print(paras[5][:500])

# Check P18, P19, P20 (Contributions)
print("--- Contributions ---")
for idx in [19, 20, 21, 22]:
    if idx < len(paras):
        print(paras[idx][:200])

# Check P26 (Related work)
print("--- Related work P26 ---")
print(paras[27][:300])

# Check Conclusion P217
print("--- Conclusion P217 ---")
print(paras[218][:500])
