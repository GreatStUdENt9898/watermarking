"""
Statistical Significance and Multi-Seed Replication Suite.
Performs 5 independent training and evaluation trials across documented random seeds:
seeds = [42, 101, 202, 303, 404]

Computes:
1. Per-run metrics on held-out test split.
2. Sample Mean and Sample Standard Deviation.
3. Paired Student's t-tests (t-statistic, df, two-tailed p-value).
4. Statistically verified performance claim justification (p < 0.05 threshold).
"""
import argparse
import json
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats
import torch
from torch.utils.data import DataLoader

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.train_and_audit_all_models import train_single_model
from src.data.dataset import ForensicTamperDataset
from src.evaluation.metrics import MetricTracker, compute_pixel_metrics
from src.models.registry import ModelRegistry
from src.training.trainer import set_seed
from src.utils.logger import get_logger

logger = get_logger("statistical_significance")


def evaluate_checkpoint_on_test(
    model_key: str,
    checkpoint_path: Path,
    threshold: float,
    test_ds: ForensicTamperDataset,
    device: torch.device,
) -> Dict[str, float]:
    """Evaluates a single checkpoint on test split."""
    model = ModelRegistry.create(model_key).to(device)
    ckpt = torch.load(checkpoint_path, map_location=device)
    model.load_state_dict(ckpt.get("model_state_dict", ckpt), strict=False)
    model.eval()

    tamper_tp = 0
    tamper_fp = 0
    tamper_fn = 0
    auth_fp = 0
    auth_tn = 0

    for idx in range(len(test_ds)):
        img, mask, meta = test_ds[idx]
        img_b = img.unsqueeze(0).to(device)
        mask_b = mask.unsqueeze(0).to(device)

        with torch.no_grad():
            probs = torch.sigmoid(model(img_b))
            pred_binary = (probs >= threshold).float()

        is_tampered = (mask.sum().item() > 0)
        p_flat = pred_binary[0, 0].cpu().view(-1)
        g_flat = mask[0].view(-1)

        if is_tampered:
            tamper_tp += (p_flat * g_flat).sum().item()
            tamper_fp += (p_flat * (1.0 - g_flat)).sum().item()
            tamper_fn += ((1.0 - p_flat) * g_flat).sum().item()
        else:
            auth_fp += (p_flat == 1.0).sum().item()
            auth_tn += (p_flat == 0.0).sum().item()

    eps = 1e-7
    tamper_prec = tamper_tp / (tamper_tp + tamper_fp + eps)
    tamper_rec = tamper_tp / (tamper_tp + tamper_fn + eps)
    tamper_iou = tamper_tp / (tamper_tp + tamper_fp + tamper_fn + eps)
    tamper_dice = (2.0 * tamper_tp) / (2.0 * tamper_tp + tamper_fp + tamper_fn + eps)
    auth_spec = auth_tn / (auth_fp + auth_tn + eps)

    if tamper_rec == 0.0 or tamper_tp == 0:
        score_100 = 0.0
    else:
        score_100 = round((0.40 * tamper_dice + 0.30 * tamper_rec + 0.20 * tamper_iou + 0.10 * auth_spec) * 100.0, 2)

    return {
        "tamper_dice": round(tamper_dice, 4),
        "tamper_iou": round(tamper_iou, 4),
        "tamper_recall": round(tamper_rec, 4),
        "tamper_precision": round(tamper_prec, 4),
        "auth_specificity": round(auth_spec, 4),
        "score_out_of_100": score_100,
    }


def run_multi_seed_experiment(
    models_to_run: List[str] = ["rfb_net", "mvss_net", "unet"],
    seeds: List[int] = [42, 101, 202, 303, 404],
    epochs: int = 8,
    device: torch.device = torch.device("cpu"),
) -> Tuple[Dict[str, Any], pd.DataFrame]:
    """Executes multi-seed training and paired statistical significance testing."""
    manifest_p = Path("data/processed/dataset_manifest.csv")
    train_ds = ForensicTamperDataset(manifest=manifest_p, split="train", target_size=(128, 128), is_training=True)
    val_ds = ForensicTamperDataset(manifest=manifest_p, split="val", target_size=(128, 128), is_training=False)
    test_ds = ForensicTamperDataset(manifest=manifest_p, split="test", target_size=(128, 128), is_training=False)

    train_loader = DataLoader(train_ds, batch_size=2, shuffle=True, drop_last=True)
    val_loader = DataLoader(val_ds, batch_size=1, shuffle=False)

    ckpt_base = Path("experiments/checkpoints_statistical")
    ckpt_base.mkdir(parents=True, exist_ok=True)

    all_run_records = []
    model_dice_arrays = {m: [] for m in models_to_run}
    model_score_arrays = {m: [] for m in models_to_run}

    for seed in seeds:
        logger.info(f"========== RUNNING STATISTICAL REPLICATION SEED: {seed} ==========")
        set_seed(seed)

        for m_key in models_to_run:
            run_name = f"{m_key}_seed{seed}"
            out = train_single_model(
                model_name=run_name,
                model_key=m_key,
                pretrained=False,
                lr=0.001,
                epochs=epochs,
                train_loader=train_loader,
                val_loader=val_loader,
                device=device,
                output_dir=ckpt_base,
            )

            test_metrics = evaluate_checkpoint_on_test(
                model_key=m_key,
                checkpoint_path=Path(out["checkpoint_path"]),
                threshold=out["calibrated_tau"],
                test_ds=test_ds,
                device=device,
            )

            rec = {
                "model_key": m_key,
                "seed": seed,
                "calibrated_tau": out["calibrated_tau"],
                "best_val_dice": round(out["best_val_dice"], 4),
                **test_metrics,
            }
            all_run_records.append(rec)
            model_dice_arrays[m_key].append(test_metrics["tamper_dice"])
            model_score_arrays[m_key].append(test_metrics["score_out_of_100"])

            logger.info(
                f"[{m_key.upper()} - Seed {seed}]: TestDice={test_metrics['tamper_dice']:.4f} | "
                f"TestRec={test_metrics['tamper_recall']:.4f} | Spec={test_metrics['auth_specificity']:.4f} | "
                f"Score={test_metrics['score_out_of_100']:.2f}"
            )

    # Compute Summary Statistics (Mean, Std, SE)
    summary_stats = {}
    for m_key in models_to_run:
        dices = np.array(model_dice_arrays[m_key])
        scores = np.array(model_score_arrays[m_key])
        summary_stats[m_key] = {
            "n_trials": len(seeds),
            "seeds": seeds,
            "dice_mean": round(float(np.mean(dices)), 4),
            "dice_std": round(float(np.std(dices, ddof=1)), 4),
            "dice_sem": round(float(stats.sem(dices)), 4),
            "score_mean": round(float(np.mean(scores)), 2),
            "score_std": round(float(np.std(scores, ddof=1)), 2),
            "score_sem": round(float(stats.sem(scores)), 2),
            "per_seed_dice": [round(float(d), 4) for d in dices],
            "per_seed_scores": [round(float(s), 2) for s in scores],
        }

    # Hypothesis Testing (Paired Two-Sample Student's t-test)
    pairwise_tests = {}
    comparisons = [
        ("rfb_net", "unet", "RFBNet vs UNet Baseline"),
        ("mvss_net", "unet", "MVSSNet vs UNet Baseline"),
        ("rfb_net", "mvss_net", "RFBNet vs MVSSNet"),
    ]

    for m_a, m_b, label in comparisons:
        arr_a = np.array(model_dice_arrays[m_a])
        arr_b = np.array(model_dice_arrays[m_b])

        t_stat, p_val = stats.ttest_rel(arr_a, arr_b)
        df = len(arr_a) - 1
        is_significant = bool(p_val < 0.05)

        pairwise_tests[label] = {
            "model_a": m_a,
            "model_b": m_b,
            "mean_a": round(float(np.mean(arr_a)), 4),
            "mean_b": round(float(np.mean(arr_b)), 4),
            "mean_diff": round(float(np.mean(arr_a) - np.mean(arr_b)), 4),
            "t_statistic": round(float(t_stat), 4),
            "degrees_of_freedom": df,
            "p_value_two_tailed": round(float(p_val), 5),
            "statistically_significant_at_05": is_significant,
            "conclusion": (
                f"Statistically significant improvement (p={p_val:.5f} < 0.05, t={t_stat:.2f})"
                if is_significant and t_stat > 0
                else f"No statistically significant difference (p={p_val:.5f} >= 0.05, t={t_stat:.2f})"
            ),
        }

    df_runs = pd.DataFrame(all_run_records)
    final_output = {
        "metadata": {
            "n_seeds": len(seeds),
            "seeds": seeds,
            "epochs_per_run": epochs,
            "test_sample_count": len(test_ds),
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        },
        "summary_statistics": summary_stats,
        "pairwise_hypothesis_tests": pairwise_tests,
        "per_run_records": all_run_records,
    }

    return final_output, df_runs


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Statistical significance engine executing on: {device}")

    seeds = [42, 101, 202, 303, 404]
    models = ["rfb_net", "mvss_net", "unet"]

    final_output, df_runs = run_multi_seed_experiment(
        models_to_run=models,
        seeds=seeds,
        epochs=8,
        device=device,
    )

    out_dir = Path("benchmark_results")
    out_dir.mkdir(parents=True, exist_ok=True)

    df_runs.to_csv(out_dir / "statistical_significance_runs.csv", index=False)
    with open(out_dir / "statistical_significance_results.json", "w", encoding="utf-8") as f:
        json.dump(final_output, f, indent=2)

    print("\n" + "=" * 90)
    print("STATISTICAL SIGNIFICANCE SUMMARY (5 Independent Seeds: 42, 101, 202, 303, 404)")
    print("=" * 90)
    for m, stat in final_output["summary_statistics"].items():
        print(f"Model [{m.upper()}]: Tamper Dice = {stat['dice_mean']:.4f} ± {stat['dice_std']:.4f} (SE: {stat['dice_sem']:.4f}) | Score = {stat['score_mean']:.2f} ± {stat['score_std']:.2f}")
    print("-" * 90)
    print("PAIRED STUDENT'S T-TESTS (df=4):")
    for lbl, test in final_output["pairwise_hypothesis_tests"].items():
        sig_str = "YES (p < 0.05)" if test["statistically_significant_at_05"] else "NO (p >= 0.05)"
        print(f"  * {lbl:<30}: diff={test['mean_diff']:+.4f} | t={test['t_statistic']:>7.3f} | p={test['p_value_two_tailed']:.5f} | Significant? {sig_str}")
    print("=" * 90)


if __name__ == "__main__":
    main()
