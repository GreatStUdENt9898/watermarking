"""
CLI and Programmatic Inference Engine: Run pixel-level tampering inference on a single image or folder.
Supports all registered forensic models (MVSS-Net, U-Net, DeepLabV3, DeepLabV3+, ResNet-FCN, TransForensics).
Generates tampering probability heatmaps, thresholded binary masks, visual overlays, and multi-panel inspection boards.

Usage:
    python inference.py --help
    python inference.py --folder test_images --model mvss_net
    python inference.py --folder test_images --model all
    python inference.py --image test_images/sample_copy_move.png --model deeplab
"""
import argparse
import csv
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np
import torch

from src.data.transforms import ForensicTransform
from src.data.visualization import ForensicVisualizer
from src.models.base import BaseForensicModel
from src.models.registry import ModelRegistry
from src.utils.logger import get_logger

logger = get_logger("inference_cli")

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}

# Optimal decision thresholds calibrated strictly on validation data
CALIBRATED_THRESHOLDS: Dict[str, float] = {
    "mvss_net": 0.9998,
    "rfb_net": 0.45,
    "deeplab": 0.95,
    "deeplabv3plus": 0.99,
    "resnet_fcn": 0.50,
    "transformer": 0.60,
    "unet": 0.99,
}

# Best available trained checkpoints prioritized
CHECKPOINT_FALLBACKS: Dict[str, List[Path]] = {
    "mvss_net": [
        Path("experiments/checkpoints_retrained/mvss_net_retrained/best.pt"),
        Path("experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt"),
        Path("benchmark_results/checkpoints/mvss_net/best.pt"),
        Path("experiments/checkpoints/exp0_baseline/best.pt"),
    ],
    "rfb_net": [
        Path("experiments/checkpoints_retrained/rfb_net_retrained/best.pt"),
    ],
    "deeplab": [
        Path("experiments/checkpoints_retrained/deeplab_retrained/best.pt"),
        Path("benchmark_results/checkpoints/deeplab/best.pt"),
    ],
    "deeplabv3plus": [
        Path("experiments/checkpoints_retrained/deeplabv3plus_retrained/best.pt"),
        Path("benchmark_results/checkpoints/deeplabv3plus/best.pt"),
    ],
    "resnet_fcn": [
        Path("experiments/checkpoints_retrained/resnet_fcn_retrained/best.pt"),
        Path("benchmark_results/checkpoints/resnet_fcn/best.pt"),
    ],
    "transformer": [
        Path("experiments/checkpoints_retrained/transformer_retrained/best.pt"),
        Path("benchmark_results/checkpoints/transformer/best.pt"),
    ],
    "unet": [
        Path("experiments/checkpoints_retrained/unet_retrained/best.pt"),
        Path("checkpoints/best_unet_baseline.pt"),
        Path("benchmark_results/checkpoints/unet/best.pt"),
    ],
}


def resolve_checkpoint(model_key: str, explicit_path: Optional[Union[str, Path]] = None) -> Tuple[Optional[Path], str]:
    """Resolves the best available checkpoint path for a model."""
    if explicit_path:
        p = Path(explicit_path)
        if p.exists():
            return p, "explicit_user_path"
        logger.warning(f"Specified checkpoint not found: {p}. Attempting auto-discovery.")

    candidates = CHECKPOINT_FALLBACKS.get(model_key.lower(), [])
    for c in candidates:
        if c.exists():
            return c, str(c)

    return None, "uncalibrated_random_weights"


def load_forensic_model(
    model_key: str,
    checkpoint_path: Optional[Union[str, Path]] = None,
    device: Optional[torch.device] = None,
) -> Tuple[BaseForensicModel, Path, float]:
    """Instantiates a registered forensic model and loads verified weights."""
    key = model_key.lower()
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    model = ModelRegistry.create(key).to(device)
    ckpt_file, provenance = resolve_checkpoint(key, checkpoint_path)

    if ckpt_file and ckpt_file.exists():
        data = torch.load(ckpt_file, map_location=device, weights_only=False)
        st = data.get("model_state_dict", data)
        if hasattr(model, "load_checkpoint_weights"):
            model.load_checkpoint_weights(st)
        else:
            try:
                model.load_state_dict(st)
            except Exception:
                model.load_state_dict(st, strict=False)
        logger.info(f"Loaded weights for [{key}] from {ckpt_file}")
    else:
        logger.warning(f"No checkpoint found for [{key}]. Using architecture default initialization.")

    model.eval()
    default_tau = CALIBRATED_THRESHOLDS.get(key, 0.5)
    return model, ckpt_file, default_tau


def run_inference_on_array(
    img_rgb: np.ndarray,
    model: BaseForensicModel,
    device: torch.device,
    threshold: float = 0.5,
    stem: str = "sample",
    output_dir: Optional[Path] = None,
    model_key: str = "model",
    min_tamper_ratio: float = 0.005,
    transform: Optional[Any] = None,
) -> Dict[str, Any]:
    """Performs end-to-end inference on an in-memory RGB NumPy array."""
    orig_h, orig_w = img_rgb.shape[:2]

    # Preprocessing
    if transform is None:
        transform = ForensicTransform(target_size=(128, 128), is_training=False)
    img_tensor, _ = transform(img_rgb, mask=None)
    img_tensor = img_tensor.unsqueeze(0).to(device)

    # Inference pass
    model.eval()
    t_start = time.perf_counter()
    with torch.no_grad():
        prob_tensor = model.predict_probability(img_tensor)
    latency_ms = (time.perf_counter() - t_start) * 1000.0

    # Extract 2D probability map
    prob_small = prob_tensor[0, 0].cpu().numpy().astype(np.float32)

    # Resize probability map and binary mask back to original image resolution
    prob_map_orig = cv2.resize(prob_small, (orig_w, orig_h), interpolation=cv2.INTER_LINEAR)
    prob_map_orig = np.clip(prob_map_orig, 0.0, 1.0)
    binary_mask_orig = (prob_map_orig >= threshold).astype(np.uint8)

    # Summary metrics
    tampered_pixels = int(np.sum(binary_mask_orig > 0))
    total_pixels = orig_h * orig_w
    tamper_ratio = tampered_pixels / total_pixels
    is_tampered = (tamper_ratio >= min_tamper_ratio) and (tampered_pixels >= 20)
    mean_confidence = float(np.mean(prob_map_orig[binary_mask_orig > 0])) if tampered_pixels > 0 else 0.0

    # Visualizations
    heatmap_colored_bgr = cv2.applyColorMap((prob_map_orig * 255).astype(np.uint8), cv2.COLORMAP_JET)
    heatmap_colored_rgb = cv2.cvtColor(heatmap_colored_bgr, cv2.COLOR_BGR2RGB)
    overlay_rgb = ForensicVisualizer.create_overlay(img_rgb, (binary_mask_orig * 255).astype(np.uint8))

    # Save to disk if output_dir provided
    saved_files = {}
    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        if model_key and model_key != "model":
            prob_path = output_dir / f"{stem}_{model_key}_heatmap.png"
            mask_path = output_dir / f"{stem}_{model_key}_mask.png"
            overlay_path = output_dir / f"{stem}_{model_key}_overlay.png"
            panel_path = output_dir / f"{stem}_{model_key}_panel.png"
        else:
            prob_path = output_dir / f"{stem}_heatmap.png"
            mask_path = output_dir / f"{stem}_mask.png"
            overlay_path = output_dir / f"{stem}_overlay.png"
            panel_path = output_dir / f"{stem}_inspection_panel.png"

        cv2.imwrite(str(prob_path), heatmap_colored_bgr)
        cv2.imwrite(str(mask_path), (binary_mask_orig * 255).astype(np.uint8))
        cv2.imwrite(str(overlay_path), cv2.cvtColor(overlay_rgb, cv2.COLOR_RGB2BGR))

        # Build 4-panel diagnostic board
        def annotate(img_arr: np.ndarray, text: str) -> np.ndarray:
            out = img_arr.copy()
            cv2.rectangle(out, (0, 0), (orig_w, 36), (20, 20, 20), -1)
            cv2.putText(
                out, text, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA
            )
            return out

        p1 = annotate(img_rgb, f"Input: {stem} ({orig_w}x{orig_h})")
        p2 = annotate(heatmap_colored_rgb, f"Heatmap (max: {np.max(prob_map_orig):.3f})")
        mask_vis_rgb = cv2.cvtColor((binary_mask_orig * 255).astype(np.uint8), cv2.COLOR_GRAY2RGB)
        p3 = annotate(mask_vis_rgb, f"Mask (tau={threshold})")
        p4 = annotate(overlay_rgb, f"Overlay ({tamper_ratio*100:.2f}%)")

        panel = np.hstack([p1, p2, p3, p4])
        cv2.imwrite(str(panel_path), cv2.cvtColor(panel, cv2.COLOR_RGB2BGR))

        saved_files = {
            "heatmap": str(prob_path),
            "mask": str(mask_path),
            "overlay": str(overlay_path),
            "panel": str(panel_path),
        }

    return {
        "stem": stem,
        "model_key": model_key,
        "dimensions": [orig_w, orig_h],
        "threshold": threshold,
        "max_probability": round(float(np.max(prob_map_orig)), 4),
        "mean_probability": round(float(np.mean(prob_map_orig)), 4),
        "tamper_pixel_count": tampered_pixels,
        "tamper_ratio": round(tamper_ratio, 6),
        "mean_confidence": round(mean_confidence, 4),
        "verdict": "TAMPERED" if is_tampered else "AUTHENTIC",
        "latency_ms": round(latency_ms, 2),
        "saved_files": saved_files,
    }


def run_inference(
    image_path: Path,
    model: BaseForensicModel,
    device: torch.device,
    threshold: float = 0.5,
    output_dir: Path = Path("inference_output"),
    model_key: str = "model",
    transform: Optional[Any] = None,
) -> Dict[str, Any]:
    """Performs end-to-end inference on a single image file."""
    img_bgr = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise ValueError(f"Could not read image file at: {image_path}")

    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    res = run_inference_on_array(
        img_rgb=img_rgb,
        model=model,
        device=device,
        threshold=threshold,
        stem=image_path.stem,
        output_dir=output_dir,
        model_key=model_key,
        transform=transform,
    )
    res["image_path"] = str(image_path)
    return res


def run_folder_inference(
    folder_path: Union[str, Path] = Path("test_images"),
    output_dir: Union[str, Path] = Path("inference_output"),
    model_keys: Optional[List[str]] = None,
    threshold: Optional[float] = None,
    device: Optional[torch.device] = None,
) -> Dict[str, Any]:
    """Discovers all supported images in a folder and runs multi-model or single-model forensic inference."""
    folder = Path(folder_path)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if not folder.exists() or not folder.is_dir():
        raise ValueError(f"Test-image folder not found: {folder}")

    # Discover valid images (skip output directories or generated panels)
    image_files = []
    for f in sorted(folder.iterdir()):
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS:
            # Skip if generated artifact
            if any(f.stem.endswith(sfx) for sfx in ["_heatmap", "_mask", "_overlay", "_panel"]):
                continue
            image_files.append(f)

    logger.info(f"Discovered {len(image_files)} test image(s) in {folder}.")

    if not image_files:
        return {
            "status": "EMPTY_FOLDER",
            "folder": str(folder),
            "images_found": 0,
            "results": [],
            "summary_file_json": None,
            "summary_file_csv": None,
        }

    # Resolve models to run
    available_models = ["rfb_net", "mvss_net", "deeplab", "deeplabv3plus", "resnet_fcn", "transformer", "unet"]
    if model_keys is None or "all" in [m.lower() for m in model_keys]:
        target_models = available_models
    else:
        target_models = [m.lower() for m in model_keys if m.lower() in available_models]

    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    all_results = []
    csv_rows = []

    # Run inference per model
    for m_key in target_models:
        try:
            model, ckpt_p, default_tau = load_forensic_model(m_key, device=device)
            tau_to_use = threshold if threshold is not None else default_tau
            logger.info(f"Running inference with model [{m_key.upper()}] (calibrated threshold={tau_to_use})...")

            for img_file in image_files:
                try:
                    res = run_inference(
                        image_path=img_file,
                        model=model,
                        device=device,
                        threshold=tau_to_use,
                        output_dir=out_dir,
                        model_key=m_key,
                    )
                    res["checkpoint_used"] = str(ckpt_p) if ckpt_p else "uncalibrated"
                    all_results.append(res)

                    csv_rows.append({
                        "image_name": img_file.name,
                        "image_path": str(img_file),
                        "model": m_key,
                        "verdict": res["verdict"],
                        "threshold": tau_to_use,
                        "max_prob": res["max_probability"],
                        "tamper_pixels": res["tamper_pixel_count"],
                        "tamper_ratio_pct": round(res["tamper_ratio"] * 100, 3),
                        "latency_ms": res["latency_ms"],
                        "checkpoint": str(ckpt_p) if ckpt_p else "uncalibrated",
                        "panel_path": res["saved_files"].get("panel", ""),
                    })
                except Exception as ie:
                    logger.error(f"Inference failed on {img_file.name} with {m_key}: {ie}")

        except Exception as me:
            logger.error(f"Failed to initialize model [{m_key}]: {me}")

    # Save summary JSON
    summary_json_path = out_dir / "batch_summary.json"
    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2)

    # Save summary CSV
    summary_csv_path = out_dir / "batch_summary.csv"
    if csv_rows:
        with open(summary_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
            writer.writeheader()
            writer.writerows(csv_rows)

    logger.info(f"Batch inference complete! Processed {len(image_files)} images across {len(target_models)} model(s).")
    logger.info(f"Summary JSON: {summary_json_path}")
    logger.info(f"Summary CSV:  {summary_csv_path}")

    return {
        "status": "COMPLETED",
        "folder": str(folder),
        "images_found": len(image_files),
        "models_evaluated": target_models,
        "total_inferences": len(all_results),
        "results": all_results,
        "summary_file_json": str(summary_json_path),
        "summary_file_csv": str(summary_csv_path),
    }


def main():
    parser = argparse.ArgumentParser(description="Forensic Image Tampering Localization Engine")
    parser.add_argument(
        "--folder",
        type=str,
        default=None,
        help="Path to folder containing test images to analyze (default: test_images/ if --image not specified)",
    )
    parser.add_argument(
        "--image",
        type=str,
        default=None,
        help="Path to a single image to analyze",
    )
    parser.add_argument(
        "--model",
        type=str,
        default="mvss_net",
        help="Forensic model: mvss_net, unet, deeplab, deeplabv3plus, resnet_fcn, transformer, or 'all'",
    )
    parser.add_argument(
        "--checkpoint",
        type=str,
        default=None,
        help="Path to custom model checkpoint (.pt). If omitted, optimal retrained checkpoint is auto-selected.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Probability threshold for binarization. If omitted, model-specific calibrated threshold is used.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="inference_output",
        help="Directory to save inspection heatmaps, masks, and panels (default: inference_output)",
    )
    parser.add_argument("--device", type=str, default=None, help="Compute device (cpu, cuda)")

    args = parser.parse_args()
    device = torch.device(args.device) if args.device else torch.device("cuda" if torch.cuda.is_available() else "cpu")
    out_dir = Path(args.output_dir)

    # If neither --image nor --folder is given, check default 'test_images'
    if not args.image and not args.folder:
        default_test_folder = Path("test_images")
        if default_test_folder.exists() and any(default_test_folder.iterdir()):
            args.folder = str(default_test_folder)
        else:
            parser.print_help()
            sys.exit(0)

    if args.folder:
        model_selection = [args.model] if args.model.lower() != "all" else ["all"]
        res = run_folder_inference(
            folder_path=args.folder,
            output_dir=out_dir,
            model_keys=model_selection,
            threshold=args.threshold,
            device=device,
        )
        print("\n" + "=" * 70)
        print("FOLDER INFERENCE SUMMARY:")
        print("=" * 70)
        print(f"Folder:          {res['folder']}")
        print(f"Images Found:    {res['images_found']}")
        print(f"Total Runs:      {res.get('total_inferences', 0)}")
        print(f"Summary JSON:    {res.get('summary_file_json')}")
        print(f"Summary CSV:     {res.get('summary_file_csv')}")
        print("=" * 70)

    elif args.image:
        img_p = Path(args.image)
        if not img_p.exists():
            logger.error(f"Image not found: {img_p}")
            sys.exit(1)

        model, ckpt_p, default_tau = load_forensic_model(args.model, args.checkpoint, device)
        tau = args.threshold if args.threshold is not None else default_tau
        res = run_inference(
            image_path=img_p,
            model=model,
            device=device,
            threshold=tau,
            output_dir=out_dir,
            model_key=args.model.lower(),
        )
        print("\n" + "=" * 70)
        print(f"SINGLE IMAGE INFERENCE RESULT: [{res['verdict']}]")
        print("=" * 70)
        print(f"Image:            {res['image_path']}")
        print(f"Model:            {args.model.upper()}")
        print(f"Dimensions:       {res['dimensions'][0]}x{res['dimensions'][1]}")
        print(f"Threshold:        {res['threshold']}")
        print(f"Max Probability:  {res['max_probability']:.4f}")
        print(f"Tamper Pixels:    {res['tamper_pixel_count']:,} ({res['tamper_ratio']*100:.2f}%)")
        print(f"Latency:          {res['latency_ms']} ms")
        print(f"Saved Panel:      {res['saved_files'].get('panel')}")
        print("=" * 70)


if __name__ == "__main__":
    main()
