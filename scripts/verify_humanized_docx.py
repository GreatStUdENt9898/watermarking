import docx
import os

docx_path = 'Final_ResearchPaper_Humanized.docx'
pdf_path = 'Final_ResearchPaper_Humanized.pdf'

print('File verification:')
print('DOCX size:', os.path.getsize(docx_path), 'bytes')
print('PDF size:', os.path.getsize(pdf_path), 'bytes')

doc = docx.Document(docx_path)
print('Total paragraphs:', len(doc.paragraphs))
print('Total tables:', len(doc.tables))

full_text = '\n'.join([p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells])

anchors = [
    '0.8363', '0.7186', '0.6745', '0.6521', '0.6479', '0.7045', '0.9161', '26.34', '37.97',
    '41.48', '0.9459', '0.94%', '0.00%', '2.43%', '0.20%', '0.4839', '0.4059', '0.4991',
    '0.029', '0.123', '0.084', '0.68028', '0.42005', '0.88562',
    'UNVERIFIED_TRANSFORM', 'INTEGRITY_MISMATCH_UNLOCALIZED', 'Real False Positive'
]

print('\nAnchor verification:')
all_pass = True
for a in anchors:
    present = a in full_text
    status = 'PASS' if present else 'FAIL'
    if not present:
        all_pass = False
    print(f'  {a}: {status}')

meta_words = ['professor', 'review committee', 'early project drafts']
print('\nMeta-review clean check:')
for m in meta_words:
    count = full_text.lower().count(m)
    print(f'  "{m}": {count} occurrences (Expected: 0)')

print('\nOVERALL VERIFICATION:', '100% PASS' if all_pass else 'FAILURES DETECTED')
