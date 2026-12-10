import docx

orig_path = r'C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522\.user_uploaded\media_1795585794297_44f09bfc.docx'
latest_path = r'C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522\.user_uploaded\media_1795585784777_bf2b2718.docx'

d_orig = docx.Document(orig_path)
d_latest = docx.Document(latest_path)

with open('checklist_field_comparison.txt', 'w', encoding='utf-8') as out:
    out.write('=== DETAILED COMPARISON OF TABLES ===\n')
    for i in range(len(d_orig.tables)):
        t_orig = d_orig.tables[i]
        t_latest = d_latest.tables[i]
        out.write(f'\n=======================================================\n')
        out.write(f'--- TABLE {i}: rows={len(t_orig.rows)} vs {len(t_latest.rows)}, cols={len(t_orig.columns)} vs {len(t_latest.columns)} ---\n')
        out.write(f'=======================================================\n')
        for r in range(len(t_orig.rows)):
            c0_orig = t_orig.rows[r].cells[0].text.strip().replace('\n', ' ')
            c_last_orig = t_orig.rows[r].cells[-1].text.strip().replace('\n', ' ')
            c_last_latest = t_latest.rows[r].cells[-1].text.strip().replace('\n', ' ')
            out.write(f'\n[Table {i}, Row {r}]\n')
            out.write(f'  Field Name: "{c0_orig}"\n')
            out.write(f'  ORIGINAL REQUIRED: "{c_last_orig}"\n')
            out.write(f'  LATEST PROVIDED:   "{c_last_latest}"\n')
