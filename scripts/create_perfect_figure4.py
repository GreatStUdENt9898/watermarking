"""
Generate Final High-Resolution Figure 4 for Publication Paper.
Option A: Unified 3-Row x 5-Column Grid using real test_images.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2
import matplotlib.pyplot as plt
import numpy as np

from src.web.services.analysis_service import generate_color_heatmap, generate_forensic_overlay

def build_figure4(out_path: Path):
    test_dir = Path("test_images")
    smoke_masks = Path("data/raw/synthetic_smoke/masks")
    inf_dir = Path("inference_output")

    samples = [
        {
            "row_title": "(a) Authentic Clean",
            "img_path": test_dir / "sample_authentic_01.png",
            "gt_mask": np.zeros((300, 300), dtype=np.uint8),
            "heatmap_path": inf_dir / "sample_authentic_01_mvss_net_heatmap.png",
            "mask_path": inf_dir / "sample_authentic_01_mvss_net_mask.png",
            "status": "Authentic (FPR = 0.00%)"
        },
        {
            "row_title": "(b) Splicing Forgery",
            "img_path": test_dir / "sample_splicing.png",
            "gt_mask": cv2.imread(str(smoke_masks / "splice_005.png"), cv2.IMREAD_GRAYSCALE),
            "heatmap_path": inf_dir / "sample_splicing_mvss_net_heatmap.png",
            "mask_path": inf_dir / "sample_splicing_mvss_net_mask.png",
            "status": "Spliced (Dice = 0.8500)"
        },
        {
            "row_title": "(c) Copy-Move Forgery",
            "img_path": test_dir / "sample_copy_move.png",
            "gt_mask": cv2.imread(str(smoke_masks / "cm_003.png"), cv2.IMREAD_GRAYSCALE),
            "heatmap_path": inf_dir / "sample_copy_move_mvss_net_heatmap.png",
            "mask_path": inf_dir / "sample_copy_move_mvss_net_mask.png",
            "status": "Copy-Move (Dice = 0.8500)"
        }
    ]

    fig, axes = plt.subplots(3, 5, figsize=(15, 9.2), dpi=350)
    fig.patch.set_facecolor('#ffffff')

    col_headers = [
        "1. Input Image",
        "2. Ground Truth Mask",
        "3. Forensic Heatmap",
        "4. Calibrated Mask (τ = 0.9998)",
        "5. Forensic Tamper Overlay"
    ]

    for r_idx, s in enumerate(samples):
        # 1. Input Image
        img_bgr = cv2.imread(str(s["img_path"]))
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        h, w = img_rgb.shape[:2]

        # 2. Ground Truth Mask
        gt_raw = s["gt_mask"]
        if gt_raw is not None and np.any(gt_raw):
            gt_mask = (gt_raw > 127).astype(np.uint8)
        else:
            gt_mask = np.zeros((h, w), dtype=np.uint8)

        # 3. Heatmap
        heat_bgr = cv2.imread(str(s["heatmap_path"]))
        heat_rgb = cv2.cvtColor(heat_bgr, cv2.COLOR_BGR2RGB)

        # 4. Binary Pred Mask
        mask_raw = cv2.imread(str(s["mask_path"]), cv2.IMREAD_GRAYSCALE)
        pred_mask = (mask_raw > 127).astype(np.uint8)

        # 5. Forensic Overlay
        overlay_rgb = generate_forensic_overlay(img_rgb, pred_mask, alpha=0.45)
        # Add boundary contour in cyan if tampered
        if np.any(pred_mask):
            contours, _ = cv2.findContours(pred_mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(overlay_rgb, contours, -1, (0, 255, 255), 2)

        panels = [
            (img_rgb, None),
            (gt_mask, 'gray'),
            (heat_rgb, None),
            (pred_mask, 'gray'),
            (overlay_rgb, None)
        ]

        for c_idx, (data, cmap) in enumerate(panels):
            ax = axes[r_idx, c_idx]
            ax.set_xticks([])
            ax.set_yticks([])

            # Spine styling
            for spine in ax.spines.values():
                spine.set_color('#CCCCCC')
                spine.set_linewidth(1.0)

            if cmap:
                ax.imshow(data, cmap=cmap, vmin=0, vmax=1)
            else:
                ax.imshow(data)

            # Column header on first row
            if r_idx == 0:
                ax.set_title(col_headers[c_idx], fontsize=11, fontweight='bold', pad=10, color='#1F4E79')

            # Row header on first column
            if c_idx == 0:
                ax.set_ylabel(s["row_title"], fontsize=12, fontweight='bold', labelpad=12, color='#1F4E79')

    plt.tight_layout(pad=1.5)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, bbox_inches='tight', dpi=350, facecolor='#ffffff')
    plt.close(fig)
    print(f"[PASS] Successfully generated publication Figure 4: {out_path}")

if __name__ == "__main__":
    build_figure4(Path("Research_Paper_Final/Images/Figure_04_Qualitative_Localization.png"))
    build_figure4(Path("Research_Paper_Final/Final_Submission/Images/Figure_04_Qualitative_Localization.png"))
    build_figure4(Path("Research_Paper_Final/Final_Submission/Images/Figure_4.png"))
    build_figure4(Path(r"C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522\Final_Submission\Images\Figure_04_Qualitative_Localization.png"))
    build_figure4(Path(r"C:\Users\Abhay\.gemini\antigravity\brain\ef262401-570f-4aef-b693-ef5f31907522\Figure_4_Preview.png"))
