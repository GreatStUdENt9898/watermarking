import cv2
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

# Paths
test_dir = Path("test_images")
smoke_masks = Path("data/raw/synthetic_smoke/masks")
inf_dir = Path("inference_output")

# Sample data
samples = [
    {
        "row_label": "Authentic Clean",
        "img_path": test_dir / "sample_authentic_01.png",
        "gt_mask": np.zeros((300, 300), dtype=np.uint8),
        "heatmap_path": inf_dir / "sample_authentic_01_mvss_net_heatmap.png",
        "mask_path": inf_dir / "sample_authentic_01_mvss_net_mask.png",
        "overlay_path": inf_dir / "sample_authentic_01_mvss_net_overlay.png",
    },
    {
        "row_label": "Splicing Forgery",
        "img_path": test_dir / "sample_splicing.png",
        "gt_mask": cv2.imread(str(smoke_masks / "splice_005.png"), cv2.IMREAD_GRAYSCALE),
        "heatmap_path": inf_dir / "sample_splicing_mvss_net_heatmap.png",
        "mask_path": inf_dir / "sample_splicing_mvss_net_mask.png",
        "overlay_path": inf_dir / "sample_splicing_mvss_net_overlay.png",
    },
    {
        "row_label": "Copy-Move Forgery",
        "img_path": test_dir / "sample_copy_move.png",
        "gt_mask": cv2.imread(str(smoke_masks / "cm_003.png"), cv2.IMREAD_GRAYSCALE),
        "heatmap_path": inf_dir / "sample_copy_move_mvss_net_heatmap.png",
        "mask_path": inf_dir / "sample_copy_move_mvss_net_mask.png",
        "overlay_path": inf_dir / "sample_copy_move_mvss_net_overlay.png",
    }
]

def make_candidate_a(out_path):
    fig, axes = plt.subplots(3, 5, figsize=(14, 8.5), dpi=300)
    fig.patch.set_facecolor('#ffffff')

    cols = ['Input Image', 'Ground Truth Mask', 'Forensic Heatmap', 'Calibrated Mask (τ=0.9998)', 'Error / Tamper Overlay']

    for r_idx, s in enumerate(samples):
        img_rgb = cv2.cvtColor(cv2.imread(str(s["img_path"])), cv2.COLOR_BGR2RGB)
        gt_mask = (s["gt_mask"] > 127).astype(np.uint8)
        heatmap_rgb = cv2.cvtColor(cv2.imread(str(s["heatmap_path"])), cv2.COLOR_BGR2RGB)
        pred_mask = (cv2.imread(str(s["mask_path"]), cv2.IMREAD_GRAYSCALE) > 127).astype(np.uint8)
        
        # Tamper overlay: red highlight with bright cyan border if tampered, green tint if clean
        overlay = img_rgb.copy()
        if np.any(pred_mask):
            overlay[pred_mask == 1] = (overlay[pred_mask == 1] * 0.35 + np.array([245, 25, 25]) * 0.65).astype(np.uint8)
            contours, _ = cv2.findContours(pred_mask.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(overlay, contours, -1, (0, 255, 255), 2)
        else:
            # Authentic clean overlay
            overlay = (overlay * 0.95 + np.array([25, 180, 25]) * 0.05).astype(np.uint8)

        # Plot 5 columns
        row_imgs = [img_rgb, gt_mask, heatmap_rgb, pred_mask, overlay]

        for c_idx in range(5):
            ax = axes[r_idx, c_idx]
            ax.set_xticks([])
            ax.set_yticks([])

            if r_idx == 0:
                ax.set_title(cols[c_idx], fontsize=11, fontweight='bold', pad=8)
            if c_idx == 0:
                ax.set_ylabel(s["row_label"], fontsize=12, fontweight='bold', labelpad=8)

            if c_idx in [1, 3]:
                ax.imshow(row_imgs[c_idx], cmap='gray', vmin=0, vmax=1)
            else:
                ax.imshow(row_imgs[c_idx])

    plt.tight_layout()
    plt.savefig(out_path, bbox_inches='tight', dpi=300)
    plt.close()
    print(f"Candidate A generated: {out_path}")

make_candidate_a("candidate_figure4_3x5_grid.png")
