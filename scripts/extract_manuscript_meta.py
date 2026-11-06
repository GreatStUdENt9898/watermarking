import docx
import json
import sys

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

doc = docx.Document("Final_ResearchPaper_Selectively_Reviewed.docx")

title = doc.paragraphs[0].text.strip()
abstract = doc.paragraphs[4].text.strip()
keywords = doc.paragraphs[5].text.strip()

print(f"Title: {title}")
print(f"\nAbstract ({len(abstract.split())} words):\n{abstract}")
print(f"\nKeywords: {keywords}")

metadata = {
    "title": title,
    "abstract": abstract,
    "keywords": keywords
}

with open("scripts/manuscript_metadata.json", "w", encoding="utf-8") as f:
    json.dump(metadata, f, indent=2, ensure_ascii=False)

print("\nSaved to scripts/manuscript_metadata.json")
