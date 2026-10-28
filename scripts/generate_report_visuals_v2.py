"""
Generate publication-grade figures for the updated final research report:
1. Updated Multi-Model In-Domain Benchmark Chart (all 7 verified models)
2. Cross-Dataset Generalization Gap Chart
3. 5-Seed Statistical Significance Comparison Chart
"""
import json
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

FIG_DIR = Path("research_deliverables/figures")
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Set consistent matplotlib styling for academic publication
plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.size'] = 10
plt.rcParams['axes.labelsize'] = 11
plt.rcParams['axes.titlesize'] = 12
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9
plt.rcParams['figure.titlesize'] = 13


def generate_multimodel_benchmark_chart():
    test_lb_p = Path("benchmark_results/test_set_leaderboard.json")
    with open(test_lb_p, encoding="utf-8") as f:
        data = json.load(f)

    # Filter to retrained / optimized models (7 distinct architectures)
    models = []
    seen = set()
    for m in data:
        fam = m["architecture_family"]
        if "Baseline" not in m["model_name"] and fam not in seen:
            seen.add(fam)
            models.append(m)

    # Order by balanced score descending
    models.sort(key=lambda x: x["score_out_of_100"], reverse=True)

    names = [m["model_name"].split(" (")[0] for m in models]
    dice = [m["tamper_dice"] for m in models]
    iou = [m["tamper_iou"] for m in models]
    recall = [m["tamper_recall"] for m in models]
    precision = [m["tamper_precision"] for m in models]
    fpr = [m["auth_fpr_percent"] / 100.0 for m in models]

    x = np.arange(len(names))
    width = 0.16

    fig, ax = plt.subplots(figsize=(10, 5), dpi=300)
    rects1 = ax.bar(x - 2 * width, dice, width, label='Tamper Dice', color='#1f77b4', edgecolor='black', linewidth=0.6)
    rects2 = ax.bar(x - 1 * width, iou, width, label='Tamper IoU', color='#2ca02c', edgecolor='black', linewidth=0.6)
    rects3 = ax.bar(x, recall, width, label='Tamper Recall', color='#ff7f0e', edgecolor='black', linewidth=0.6)
    rects4 = ax.bar(x + 1 * width, precision, width, label='Tamper Precision', color='#9467bd', edgecolor='black', linewidth=0.6)
    rects5 = ax.bar(x + 2 * width, fpr, width, label='Authentic FPR', color='#d62728', edgecolor='black', linewidth=0.6)

    ax.set_ylabel('Metric Score [0.0 - 1.0]')
    ax.set_title('In-Domain Test Set Forensic Localization Metrics Across All 7 Retrained Architectures')
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=20, ha='right')
    ax.set_ylim(0, 1.1)
    ax.grid(axis='y', linestyle='--', alpha=0.5)
    ax.legend(loc='upper right', ncol=3)

    plt.tight_layout()
    out_p = FIG_DIR / "fig_benchmark_dice_iou_comparison_updated.png"
    plt.savefig(out_p)
    plt.close()
    print(f"Saved: {out_p}")


def generate_cross_dataset_chart():
    cross_lb_p = Path("benchmark_results/cross_dataset_leaderboard.json")
    with open(cross_lb_p, encoding="utf-8") as f:
        data = json.load(f)

    # Filter to retrained / optimized models
    models = []
    seen = set()
    for m in data:
        fam = m["architecture_family"]
        if "Baseline" not in m["model_name"] and fam not in seen:
            seen.add(fam)
            models.append(m)

    models.sort(key=lambda x: x["cross_dataset_dice"], reverse=True)

    names = [m["model_name"].split(" (")[0] for m in models]
    in_dice = [m["in_domain_test_dice"] for m in models]
    cross_dice = [m["cross_dataset_dice"] for m in models]
    gaps = [m["generalization_gap_delta_dice"] for m in models]

    x = np.arange(len(names))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=300)
    r1 = ax.bar(x - width / 2, in_dice, width, label='In-Domain Test Dice', color='#2b5c8f', edgecolor='black', linewidth=0.7)
    r2 = ax.bar(x + width / 2, cross_dice, width, label='Cross-Dataset Unseen Forgery Dice', color='#e67e22', edgecolor='black', linewidth=0.7)

    # Annotate generalization gap
    for i in range(len(names)):
        ax.annotate(f"Δ={gaps[i]:.2f}",
                    xy=(x[i] + width / 2, cross_dice[i]),
                    xytext=(0, 6), textcoords="offset points",
                    ha='center', va='bottom', fontsize=8, fontweight='bold', color='#c0392b')

    ax.set_ylabel('Tamper Dice Score')
    ax.set_title('Cross-Dataset Generalization Gap: In-Domain vs. Unseen Manipulation Families')
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=20, ha='right')
    ax.set_ylim(0, 1.05)
    ax.grid(axis='y', linestyle='--', alpha=0.5)
    ax.legend(loc='upper right')

    plt.tight_layout()
    out_p = FIG_DIR / "fig_cross_dataset_generalization.png"
    plt.savefig(out_p)
    plt.close()
    print(f"Saved: {out_p}")


def generate_statistical_significance_chart():
    stat_p = Path("benchmark_results/statistical_significance_results.json")
    with open(stat_p, encoding="utf-8") as f:
        data = json.load(f)

    stats = data["summary_statistics"]
    models = ["mvss_net", "rfb_net", "unet"]
    labels = ["MVSS-Net (Dual-Stream)", "RFBNet (Receptive Block)", "U-Net (Encoder-Decoder)"]
    per_seed_data = [stats[m]["per_seed_dice"] for m in models]
    means = [stats[m]["dice_mean"] for m in models]
    sems = [stats[m]["dice_sem"] for m in models]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.5), dpi=300)

    # Subplot 1: Boxplot of per-seed Dice scores
    bp = ax1.boxplot(per_seed_data, tick_labels=labels, patch_artist=True,
                     boxprops=dict(facecolor='#d0e1f9', color='#1f4e78'),
                     medianprops=dict(color='#c0392b', linewidth=2),
                     whiskerprops=dict(color='#1f4e78'),
                     capprops=dict(color='#1f4e78'))
    
    # Overlay individual seed points
    for idx, d in enumerate(per_seed_data):
        y = d
        x = np.random.normal(idx + 1, 0.04, size=len(y))
        ax1.plot(x, y, 'o', color='#2c3e50', alpha=0.7, markersize=6)

    ax1.set_ylabel('Tamper Dice Across 5 Random Seeds')
    ax1.set_title('(a) Multi-Seed Stability Distribution')
    ax1.grid(axis='y', linestyle='--', alpha=0.5)
    ax1.set_xticklabels(labels, rotation=15, ha='right')

    # Subplot 2: Mean +/- SEM with p-value annotations
    x_pos = np.arange(len(labels))
    colors_bar = ['#3498db', '#2ecc71', '#95a5a6']
    bars = ax2.bar(x_pos, means, yerr=sems, capsize=6, color=colors_bar, edgecolor='black', linewidth=0.7, alpha=0.85)

    for i, bar in enumerate(bars):
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width() / 2.0, h / 2.0, f"Mean:\n{means[i]:.4f}\n(±{sems[i]:.3f})",
                 ha='center', va='center', color='white', fontweight='bold', fontsize=8)

    ax2.set_ylabel('Mean Tamper Dice Score')
    ax2.set_title('(b) Mean ± Standard Error of Mean (SEM)')
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(labels, rotation=15, ha='right')
    ax2.set_ylim(0, 0.75)
    ax2.grid(axis='y', linestyle='--', alpha=0.5)

    # Annotate p-value comparisons
    ax2.annotate("t=0.44, p=0.68 (NS)", xy=(1, 0.62), xytext=(1.5, 0.68),
                 ha='center', fontsize=8, arrowprops=dict(arrowstyle="->", color="black"))

    plt.tight_layout()
    out_p = FIG_DIR / "fig_statistical_significance_boxplots.png"
    plt.savefig(out_p)
    plt.close()
    print(f"Saved: {out_p}")


if __name__ == "__main__":
    generate_multimodel_benchmark_chart()
    generate_cross_dataset_chart()
    generate_statistical_significance_chart()
    print("All figures successfully generated!")
