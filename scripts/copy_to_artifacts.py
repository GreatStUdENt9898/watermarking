import os
import shutil

artifact_dir = r"C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522"

files_to_copy = [
    "Final_ResearchPaper_Selectively_Reviewed.docx",
    "Final_ResearchPaper_Selectively_Reviewed.pdf",
    "AI_Detection_Review_Report.xlsx",
    "Humanization_Change_Log.txt",
    "Unchanged_Content_Report.txt"
]

for fname in files_to_copy:
    if os.path.exists(fname):
        dest = os.path.join(artifact_dir, fname)
        shutil.copy2(fname, dest)
        print(f"Copied {fname} to artifact dir: {os.path.getsize(dest)} bytes")
    else:
        print(f"WARNING: {fname} not found!")
