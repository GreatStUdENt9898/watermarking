"""
Verify that all figures exist, are valid PNG files, and meet or exceed 400 DPI.
"""
from pathlib import Path
from PIL import Image

REQUIRED_FIGURES = [
    "Figure_01_Architecture.png",
    "Figure_02_Enrollment_Verification.png",
    "Figure_03_Model_Comparison.png",
    "Figure_04_Qualitative_Localization.png",
    "Figure_05_Computational_Efficiency.png",
    "Figure_06_Robustness_Analysis.png",
    "Figure_07_Cross_Dataset_Results.png",
    "Figure_08_Statistical_Analysis.png",
]

def verify_dir(img_dir: Path):
    print(f"\n=== Verifying Figures in {img_dir} ===")
    all_ok = True
    for fig_name in REQUIRED_FIGURES:
        p = img_dir / fig_name
        if not p.exists():
            print(f"[MISSING] {fig_name}")
            all_ok = False
            continue
        try:
            with Image.open(p) as img:
                dpi = img.info.get('dpi', (None, None))
                dpi_x = dpi[0] if dpi[0] is not None else 0
                width, height = img.size
                format_ok = (img.format == 'PNG')
                dpi_ok = (dpi_x >= 399)  # allow floating point rounding
                status = "PASS" if (format_ok and dpi_ok and width > 1000) else "WARN"
                print(f"[{status}] {fig_name}: Format={img.format}, Size=({width}x{height}), DPI={dpi[0]:.1f}x{dpi[1]:.1f}")
                if status == "WARN":
                    all_ok = False
        except Exception as e:
            print(f"[ERROR] {fig_name}: {e}")
            all_ok = False
    return all_ok

def main():
    dirs = [
        Path("Research_Paper_Final/Images"),
        Path("C:/Users/Abhay/Desktop/watermarking/Research_Paper_Final/Images")
    ]
    total_passed = True
    for d in dirs:
        if d.exists():
            if not verify_dir(d):
                total_passed = False
    if total_passed:
        print("\nALL 8 FIGURES VERIFIED: 100% COMPLIANT WITH 400 DPI PNG SPECIFICATION!")
    else:
        print("\nWARNING: Some figures did not pass validation.")

if __name__ == "__main__":
    main()
