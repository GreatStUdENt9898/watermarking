import docx
import statistics
import re

doc = docx.Document('Research_Paper_Final/Final_Submission/Final_Research_Paper_ver4.docx')

print("=== DETAILED PARAGRAPH-BY-PARAGRAPH ANALYSIS OF VER4 ===")

sample_indices = [4, 8, 9, 10, 18, 19, 26, 42, 57, 154, 155, 156, 188, 189, 199, 213, 217]

for idx in sample_indices:
    if idx < len(doc.paragraphs):
        p = doc.paragraphs[idx]
        text = p.text.strip()
        sentences = re.split(r'(?<=[.!?]) +', text)
        word_counts = [len(s.split()) for s in sentences if s]
        mean_words = statistics.mean(word_counts) if word_counts else 0
        stdev_words = statistics.stdev(word_counts) if len(word_counts) > 1 else 0
        
        print(f"\n[P{idx}] ({len(sentences)} sentences, avg {mean_words:.1f} w/s, stdev {stdev_words:.1f})")
        print(f"Text: {text[:220]}...")
