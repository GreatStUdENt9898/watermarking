"""
CLI Command: Run pixel-level tampering inference on a single image or folder.
Generates tampering probability heatmaps, thresholded binary masks, and visual overlays.
Usage:
    python inference.py --help
    python inference.py --image path/to/suspect_image.png --checkpoint checkpoints/best_unet_baseline.pt
"""
import argparse
from pathlib import Path
import sys

import cv2
import numpy as np
import torch

from src.data.transforms import ForensicTransform
from src.data.visualization import ForensicVisualizer
from src.models.unet import UNet
from src.utils.logger import get_logger

logger = get_logger("inference_cli")


def run_inference(
    image_path: Path,
    model: UNet,
    transform: ForensicTransform,
    device: torch.device,
    threshold: float = 0.5,
    output_dir: Path = Path("inference_output"),
) -> dict:
    """Performs end-to-end inference on a single image."""
    img_bgr = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise ValueError(f"Could not read image file at: {image_path}")

    orig_h, orig_w = img_bgr.shape[:2]
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    # Transform to tensor
    img_tensor, _ = transform(img_rgb, mask=None)
    img_tensor = img_tensor.unsqueeze(0).to(device)  # (1, 3, H, W)

    # Forward pass
    model.eval()
    with torch.no_grad():
        prob_map_tensor = model.predict_probability(img_tensor)  # (1, 1, H, W)
        binary_mask_tensor = (prob_map_tensor >= threshold).float()

    # Convert to NumPy
    prob_map = prob_map_tensor.squeeze().cpu().numpy()  # (H_target, W_target) float in [0, 1]
    binary_mask = (binary_mask_tensor.squeeze().cpu().numpy() * 255).astype(np.uint8)

    # Resize probability map and mask back to original image resolution for overlay
    prob_map_orig = cv2.resize(prob_map, (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)
    binary_mask_orig = cv2.resize(binary_mask, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)

    # Summary metrics
    tampered_pixels = int(np.sum(binary_mask_orig > 0))
    total_pixels = orig_h * orig_w
    tamper_ratio = tampered_pixels / total_pixels
    is_tampered = tamper_ratio > 0.001  # > 0.1% pixels flagged

    # Generate colored heatmap
    heatmap_colored = cv2.applyColorMap((prob_map_orig * 255).astype(np.uint8), cv2.COLORMAP_JET)
    heatmap_colored_rgb = cv2.cvtColor(heatmap_colored, cv2.COLOR_BGR2RGB)

    # Generate visual overlay
    overlay_rgb = ForensicVisualizer.create_overlay(img_rgb, binary_mask_orig)

    # Save outputs
    output_dir.mkdir(parents=True, exist_ok=True)
    stem = image_path.stem

    prob_path = output_dir / f"{stem}_heatmap.png"
    mask_path = output_dir / f"{stem}_mask.png"
    overlay_path = output_dir / f"{stem}_overlay.png"
    panel_path = output_dir / f"{stem}_inspection_panel.png"

    cv2.imwrite(str(prob_path), heatmap_colored)
    cv2.imwrite(str(mask_path), binary_mask_orig)
    cv2.imwrite(str(overlay_path), cv2.cvtColor(overlay_rgb, cv2.COLOR_RGB2BGR))

    # Build 4-panel comparison: [Input] | [Heatmap] | [Binary Mask] | [Overlay]
    def annotate(img_arr: np.ndarray, text: str) -> np.ndarray:
        out = img_arr.copy()
        cv2.rectangle(out, (0, 0), (orig_w, 35), (25, 25, 25), -1)
        cv2.putText(
            out, text, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 255, 255), 2, cv2.LINE_AA
        )
        return out

    p1 = annotate(img_rgb, f"Input: {stem} ({orig_w}x{orig_h})")
    p2 = annotate(heatmap_colored_rgb, f"Probability Heatmap (max: {np.max(prob_map):.3f})")
    mask_vis_rgb = cv2.cvtColor(binary_mask_orig, cv2.COLOR_GRAY2RGB)
    p3 = annotate(mask_vis_rgb, f"Binary Mask (tau={threshold})")
    p4 = annotate(overlay_rgb, f"Tamper Overlay ({tamper_ratio*100:.2f}%)")

    panel = np.hstack([p1, p2, p3, p4])
    cv2.imwrite(str(panel_path), cv2.cvtColor(panel, cv2.COLOR_RGB2BGR))

    results = {
        "image": str(image_path),
        "dimensions": [orig_w, orig_h],
        "threshold": threshold,
        "max_probability": float(np.max(prob_map)),
        "mean_probability": float(np.mean(prob_map)),
        "tamper_pixel_count": tampered_pixels,
        "tamper_ratio": round(tamper_ratio, 6),
        "verdict": "TAMPERED" if is_tampered else "AUTHENTIC",
        "output_panel": str(panel_path),
    }

    return results


def main():
    parser = argparse.ArgumentParser(description="Run Pixel-Level Tampering Inference")
    parser.add_argument("--image", type=str, required=True, help="Path to input image to analyze")
    parser.add_argument(
        "--checkpoint",
        type=str,
        default="checkpoints/best_unet_baseline.pt",
        help="Path to trained model checkpoint",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Decision threshold for probability to binary mask",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="inference_output",
        help="Directory to save output heatmaps and inspection panels",
    )
    parser.add_argument("--device", type=str, default=None, help="Compute device (cpu, cuda)")

    args = parser.parse_args()
    image_path = Path(args.image)
    checkpoint_path = Path(args.checkpoint)

    if not image_path.exists():
        logger.error(f"Input image not found: {image_path}")
        sys.exit(1)
    if not checkpoint_path.exists():
        logger.error(f"Checkpoint not found: {checkpoint_path}")
        sys.exit(1)

    # Resolve device
    if args.device:
        device = torch.device(args.device)
    else:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Load model
    checkpoint = torch.load(checkpoint_path, map_location=device)
    config = checkpoint.get("config", {})
    model_cfg = config.get("model", {})

    model = UNet(
        in_channels=model_cfg.get("in_channels", 3),
        out_channels=model_cfg.get("out_channels", 1),
        init_features=model_cfg.get("init_features", 32),
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)

    target_size = tuple(config.get("training", {}).get("target_size", [128, 128]))
    transform = ForensicTransform(target_size=target_size, is_training=False)

    results = run_inference(
        image_path=image_path,
        model=model,
        transform=transform,
        device=device,
        threshold=args.threshold,
        output_dir=Path(args.output_dir),
    )

    logger.info("=" * 60)
    logger.info(f"FORENSIC INFERENCE RESULT: [{results['verdict']}]")
    logger.info(f"Image:            {results['image']}")
    logger.info(f"Max Probability:  {results['max_probability']:.4f}")
    logger.info(f"Mean Probability: {results['mean_probability']:.4f}")
    logger.info(f"Tampered Pixels:  {results['tamper_pixel_count']:,} ({results['tamper_ratio']*100:.2f}%)")
    logger.info(f"Inspection Panel: {results['output_panel']}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
