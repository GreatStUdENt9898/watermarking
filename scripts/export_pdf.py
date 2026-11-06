import os
import sys
import win32com.client

def export_docx_to_pdf(docx_path, pdf_path):
    abs_docx = os.path.abspath(docx_path)
    abs_pdf = os.path.abspath(pdf_path)
    
    if os.path.exists(abs_pdf):
        try:
            os.remove(abs_pdf)
        except Exception:
            pass

    print(f"Converting {abs_docx} to {abs_pdf} via Word COM...")
    word = win32com.client.Dispatch("Word.Application")
    word.Visible = False
    try:
        doc = word.Documents.Open(abs_docx)
        doc.SaveAs(abs_pdf, FileFormat=17) # 17 = wdFormatPDF
        doc.Close()
        print("Conversion successful!")
    finally:
        word.Quit()

if __name__ == "__main__":
    export_docx_to_pdf(
        "Research_Paper_Final/Final_Submission/Final_ResearchPaper_Minor_Revisions.docx",
        "Research_Paper_Final/Final_Submission/Final_ResearchPaper_Minor_Revisions.pdf"
    )
    # Also copy to root
    import shutil
    shutil.copy2("Research_Paper_Final/Final_Submission/Final_ResearchPaper_Minor_Revisions.pdf", "Final_ResearchPaper_Minor_Revisions.pdf")
    if os.path.exists(r"C:\Users\Abhay\Desktop\watermarking\Research_Paper_Final\Final_Submission"):
        shutil.copy2("Research_Paper_Final/Final_Submission/Final_ResearchPaper_Minor_Revisions.pdf", r"C:\Users\Abhay\Desktop\watermarking\Research_Paper_Final\Final_Submission\Final_ResearchPaper_Minor_Revisions.pdf")
