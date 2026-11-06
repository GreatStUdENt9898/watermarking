import docx
import os
import sys

docx_path = 'Final_ResearchPaper_Final_Revision.docx'
pdf_path = 'Final_ResearchPaper_Final_Revision.pdf'

print('================================================================================')
print('VERIFYING ADVANCED ACADEMIC REVISION MANUSCRIPT')
print('Document:', docx_path)
print('================================================================================')

if not os.path.exists(docx_path):
    print('[FAIL] DOCX file missing!')
    sys.exit(1)
if not os.path.exists(pdf_path):
    print('[FAIL] PDF file missing!')
    sys.exit(1)

print(f'DOCX size: {os.path.getsize(docx_path):,} bytes')
print(f'PDF size:  {os.path.getsize(pdf_path):,} bytes')

doc = docx.Document(docx_path)
print(f'Total paragraphs: {len(doc.paragraphs)}')
print(f'Total tables: {len(doc.tables)}')

# Extract text
para_texts = [p.text for p in doc.paragraphs]
cell_texts = [c.text for t in doc.tables for r in t.rows for c in r.cells]
full_text = '\n'.join(para_texts + cell_texts)

# 1. Anchors
anchors = [
    '0.8363', '0.7186', '0.6745', '0.5088', '0.6521', '0.4838', '0.6479', '0.4792',
    '0.7045', '0.6405', '0.9161', '26.34', '37.97', '41.48', '0.9459', '0.94%',
    '0.00%', '2.43%', '0.20%', '0.4839', '0.4059', '0.4991', '0.029', '0.123',
    '0.084', '0.68028', '0.42005', '0.88562', 'UNVERIFIED_TRANSFORM',
    'INTEGRITY_MISMATCH_UNLOCALIZED', 'Real False Positive'
]

print('\n1. Numerical Anchors & Diagnostic States:')
all_anchors_pass = True
for a in anchors:
    present = a in full_text
    status = 'PASS' if present else 'FAIL'
    if not present:
        all_anchors_pass = False
    print(f'  {a:32s}: {status}')

# 2. Meta-review words check
meta_words = ['professor', 'review committee', 'early project drafts', 'mandate']
print('\n2. Meta-Review Purge Verification (Expected 0):')
meta_pass = True
for m in meta_words:
    cnt = full_text.lower().count(m)
    status = 'PASS' if cnt == 0 else f'FAIL ({cnt} occurrences)'
    if cnt > 0:
        meta_pass = False
    print(f'  "{m}": {status}')

# 3. Tables Check
print('\n3. Table Integrity Check:')
eq_tables = []
data_tables = []
for t in doc.tables:
    if len(t.rows) == 1 and len(t.columns) == 2 and t.rows[0].cells[1].text.strip().startswith('('):
        eq_tables.append(t)
    else:
        data_tables.append(t)

print(f'  Equation Tables: {len(eq_tables)} (Expected: 14)')
print(f'  Data Tables:     {len(data_tables)} (Expected: 13)')
assert len(eq_tables) == 14
assert len(data_tables) == 13

# Check Table 7
t7 = data_tables[6]
print('  Table 7 (Leaderboard) rows:', len(t7.rows))
print('    Row 1:', [c.text.strip().replace('\n', ' ') for c in t7.rows[1].cells[:4]])
assert 'DeepLabV3 (Retrained)' in t7.rows[1].cells[1].text
assert '0.8363' in t7.rows[1].cells[2].text

# Check Table 9
t9 = data_tables[8]
print('  Table 9 (Transformations) row 4:', [c.text.strip().replace('\n', ' ') for c in t9.rows[4].cells[:4]])
assert 'UNVERIFIED_TRANSFORM' in t9.rows[4].cells[6].text

# Check Table 10
t10 = data_tables[9]
print('  Table 10 (Scenarios) row 7:', [c.text.strip().replace('\n', ' ') for c in t10.rows[7].cells[:4]])
assert 'INTEGRITY_MISMATCH_UNLOCALIZED' in t10.rows[7].cells[7].text

# Check Table 11
t11 = data_tables[10]
print('  Table 11 (Cross-Dataset) row 1:', [c.text.strip().replace('\n', ' ') for c in t11.rows[1].cells[:4]])
assert '0.6745' in t11.rows[1].cells[1].text
assert '0.8363' in t11.rows[3].cells[1].text

# Check Table 12
t12 = data_tables[11]
print('  Table 12 (Hypothesis Testing) row 1:', [c.text.strip().replace('\n', ' ') for c in t12.rows[1].cells[:4]])
assert '0.68028' in t12.rows[1].cells[6].text

# Check Table 13
t13 = data_tables[12]
print('  Table 13 (Multi-Seed Raw Data) row 1:', [c.text.strip().replace('\n', ' ') for c in t13.rows[1].cells[:4]])
assert '0.4526' in t13.rows[1].cells[2].text

# 4. Figures Check
print('\n4. Figure Count Check:')
fig_caps = [p.text for p in doc.paragraphs if p.text.startswith('Figure ')]
print(f'  Figures embedded: {len(fig_caps)} (Expected: 8)')
for fc in fig_caps:
    print('   ', fc[:65] + '...')
assert len(fig_caps) == 8

# 5. OMML Equation Check
print('\n5. Native OMML Equations Check:')
omml_count = 0
for p in doc.paragraphs:
    if 'oMath' in p._p.xml:
        omml_count += 1
for t in doc.tables:
    for r in t.rows:
        for c in r.cells:
            for p in c.paragraphs:
                if 'oMath' in p._p.xml:
                    omml_count += 1
print(f'  Paragraphs/cells with OMML: {omml_count}')
assert omml_count >= 14

print('\n================================================================================')
if all_anchors_pass and meta_pass and len(data_tables) == 13 and len(eq_tables) == 14 and len(fig_caps) == 8:
    print('OVERALL VERIFICATION: 100% PERFECT PASS!')
else:
    print('OVERALL VERIFICATION: ISSUES DETECTED!')
print('================================================================================')
