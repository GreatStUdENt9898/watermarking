import torch
import json
import cv2
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import numpy as np
import pandas as pd
from src.models.registry import ModelRegistry
from src.data.transforms import ForensicTransform
from src.evaluation.metrics import compute_pixel_metrics

val_df = pd.read_csv('data/splits/val.csv')
transform = ForensicTransform(target_size=(128, 128), is_training=False)

models = ['mvss_net', 'unet', 'deeplab', 'deeplabv3plus', 'resnet_fcn', 'transformer']
print("=" * 80)
print("AUDIT 1: OLD CHECKPOINTS IN benchmark_results/checkpoints/ (Evaluated at tau=0.50)")
print("=" * 80)

for m in models:
    ckpt_p = Path(f"benchmark_results/checkpoints/{m}/best.pt")
    if not ckpt_p.exists():
        print(f"[{m}] Checkpoint missing: {ckpt_p}")
        continue
    ckpt = torch.load(ckpt_p, map_location="cpu")
    model = ModelRegistry.create(m)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    max_probs = []
    min_probs = []
    dices_50 = []
    dices_10 = []
    tamper_counts_50 = []

    for _, row in val_df.iterrows():
        img = cv2.cvtColor(cv2.imread(row["image_path"]), cv2.COLOR_BGR2RGB)
        if pd.notna(row["mask_path"]) and str(row["mask_path"]).strip():
            gt = (cv2.imread(row["mask_path"], cv2.IMREAD_GRAYSCALE) > 127).astype(np.float32)
        else:
            gt = np.zeros(img.shape[:2], dtype=np.float32)

        t_img, t_gt = transform(img, gt)
        with torch.no_grad():
            prob = model.predict_probability(t_img.unsqueeze(0))[0, 0]

        max_p = prob.max().item()
        min_p = prob.min().item()
        max_probs.append(max_p)
        min_probs.append(min_p)

        if row["class_label"] == "tampered":
            p50 = (prob >= 0.5).float()
            p10 = (prob >= 0.1).float()
            tamper_counts_50.append(int(p50.sum().item()))
            m50 = compute_pixel_metrics(p50, t_gt)
            m10 = compute_pixel_metrics(p10, t_gt)
            dices_50.append(m50["dice"])
            dices_10.append(m10["dice"])

    history_p = Path(f"benchmark_results/checkpoints/{m}/history.json")
    hist_info = ""
    if history_p.exists():
        with open(history_p, "r") as hf:
            hdata = json.load(hf)
            hist_info = f"HistEpochs: {len(hdata)}"

    print(
        f"[{m:14s}] Epoch: {ckpt.get('epoch', 'N/A')} | {hist_info:14s} | "
        f"Prob Range: [{min(min_probs):.4f}, {max(max_probs):.4f}] | "
        f"Pred Tamper Pixels @0.5: {tamper_counts_50} | "
        f"Val Tamper Dice@0.5: {np.mean(dices_50):.4f} | "
        f"Dice@0.1: {np.mean(dices_10):.4f}"
    )

print("\n" + "=" * 80)
print("AUDIT 2: RETRAINED CHECKPOINTS IN experiments/checkpoints_retrained/ AND exp7")
print("=" * 80)

retrained_map = {
    "mvss_net": ("experiments/checkpoints/exp7_optimized_tversky_rot90_tau9998/best.pt", 0.9998),
    "deeplab": ("experiments/checkpoints_retrained/deeplab_retrained/best.pt", 0.95),
    "deeplabv3plus": ("experiments/checkpoints_retrained/deeplabv3plus_retrained/best.pt", 0.99),
    "unet": ("experiments/checkpoints_retrained/unet_retrained/best.pt", 0.99),
    "transformer": ("experiments/checkpoints_retrained/transformer_retrained/best.pt", 0.60),
    "resnet_fcn": ("experiments/checkpoints_retrained/resnet_fcn_retrained/best.pt", 0.50),
}

for m, (ckpt_p_str, opt_tau) in retrained_map.items():
    ckpt_p = Path(ckpt_p_str)
    if not ckpt_p.exists():
        print(f"[{m}] Retrained checkpoint missing: {ckpt_p}")
        continue
    ckpt = torch.load(ckpt_p, map_location="cpu")
    model = ModelRegistry.create(m)
    state = ckpt.get("model_state_dict", ckpt)
    model.load_state_dict(state, strict=False)
    model.eval()

    max_probs = []
    min_probs = []
    dices_opt = []
    ious_opt = []
    f1s_opt = []
    recalls_opt = []
    precisions_opt = []
    specificities_auth = []

    for _, row in val_df.iterrows():
        img = cv2.cvtColor(cv2.imread(row["image_path"]), cv2.COLOR_BGR2RGB)
        if pd.notna(row["mask_path"]) and str(row["mask_path"]).strip():
            gt = (cv2.imread(row["mask_path"], cv2.IMREAD_GRAYSCALE) > 127).astype(np.float32)
        else:
            gt = np.zeros(img.shape[:2], dtype=np.float32)

        t_img, t_gt = transform(img, gt)
        with torch.no_grad():
            prob = model.predict_probability(t_img.unsqueeze(0))[0, 0]

        max_p = prob.max().item()
        min_p = prob.min().item()
        max_probs.append(max_p)
        min_probs.append(min_p)

        pred_opt = (prob >= opt_tau).float()
        metrics = compute_pixel_metrics(pred_opt, t_gt)

        if row["class_label"] == "tampered":
            dices_opt.append(metrics["dice"])
            ious_opt.append(metrics["iou"])
            f1s_opt.append(metrics["f1"])
            recalls_opt.append(metrics["recall"])
            precisions_opt.append(metrics["precision"])
        else:
            specificities_auth.append(metrics["specificity"])

    print(
        f"[{m:14s}] Calibrated Tau: {opt_tau:.4f} | "
        f"Prob Range: [{min(min_probs):.4f}, {max(max_probs):.4f}] | "
        f"Val Tamper Dice: {np.mean(dices_opt):.4f} | "
        f"Val Tamper IoU: {np.mean(ious_opt):.4f} | "
        f"Val Tamper F1: {np.mean(f1s_opt):.4f} | "
        f"Auth Spec: {np.mean(specificities_auth):.4f}"
    )
