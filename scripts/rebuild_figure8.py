import matplotlib.pyplot as plt
import numpy as np

def generate_figure_8():
    plt.rcParams.update({
        'font.family': 'serif',
        'font.serif': ['Times New Roman', 'DejaVu Serif'],
        'mathtext.fontset': 'cm',
        'figure.dpi': 400
    })

    fig, ax = plt.subplots(figsize=(9, 5.5))

    # Verified 5-seed per-run test Dice data from benchmark_results/statistical_significance_results.json
    rfb_seeds = [0.5479, 0.7014, 0.1851, 0.5016, 0.4835]
    mvss_seeds = [0.4526, 0.5493, 0.5869, 0.4445, 0.4621]
    unet_seeds = [0.2737, 0.4828, 0.7021, 0.0000, 0.5707]

    data = [rfb_seeds, mvss_seeds, unet_seeds]
    labels = [
        'RFBNet\n(Mean=0.484, SEM=0.084)',
        'MVSS-Net\n(Mean=0.499, SEM=0.029)',
        'U-Net Baseline\n(Mean=0.406, SEM=0.123)'
    ]

    box = ax.boxplot(
        data,
        tick_labels=labels,
        patch_artist=True,
        widths=0.45,
        boxprops=dict(facecolor='#D9E1F2', color='#1F4E79', linewidth=1.5),
        medianprops=dict(color='#C00000', linewidth=2.0),
        whiskerprops=dict(color='#1F4E79', linewidth=1.5),
        capprops=dict(color='#1F4E79', linewidth=1.5)
    )

    # Overlay scatter jitter points for each individual seed
    colors = ['#1F4E79', '#ED7D31', '#70AD47']
    np.random.seed(42)  # Deterministic jitter
    for i, seeds in enumerate(data):
        x_jitter = np.random.normal(i + 1, 0.04, size=len(seeds))
        ax.scatter(x_jitter, seeds, color=colors[i], s=55, zorder=3, edgecolors='black', linewidth=0.8,
                   label='Trial Seed' if i == 0 else "")

    ax.set_ylabel('Test Dice Score Across 5 Independent Seeds', fontsize=11, fontweight='bold')
    ax.set_title('Five-Seed Statistical Replication: Performance Distribution & Hypothesis Testing', fontsize=12, fontweight='bold', pad=12)
    ax.grid(axis='y', linestyle='--', alpha=0.5)
    ax.set_ylim(-0.05, 0.85)

    # Hypothesis test annotations (p-values from actual paired t-tests)
    # RFBNet vs UNet: t = 0.444, p = 0.680
    ax.plot([1, 1, 3, 3], [0.73, 0.75, 0.75, 0.73], lw=1.2, c='black')
    ax.text(2, 0.76, r'$t=0.444,\; p=0.680$ (Not Significant, $p \geq 0.05$)', ha='center', va='bottom', fontsize=8.5, fontweight='bold')

    # MVSSNet vs UNet: t = 0.898, p = 0.420
    ax.plot([2, 2, 3, 3], [0.63, 0.65, 0.65, 0.63], lw=1.2, c='#595959')
    ax.text(2.5, 0.66, r'$t=0.898,\; p=0.420$ ($p \geq 0.05$)', ha='center', va='bottom', fontsize=8, color='#333333')

    # RFBNet vs MVSSNet: t = -0.153, p = 0.886
    ax.plot([1, 1, 2, 2], [0.58, 0.60, 0.60, 0.58], lw=1.0, c='#595959', linestyle=':')
    ax.text(1.5, 0.61, r'$t=-0.153,\; p=0.886$ ($p \geq 0.05$)', ha='center', va='bottom', fontsize=7.5, color='#444444')

    ax.legend(loc='lower left', frameon=True, facecolor='white', framealpha=0.9)
    plt.tight_layout()

    out_paths = [
        "Figure8_Updated.png",
        "Research_Paper_Final/Final_Submission/Figure8_Updated.png",
        "Research_Paper_Final/Final_Submission/Images/Figure_08_Statistical_Analysis.png",
        "Research_Paper_Final/Images/Figure_08_Statistical_Analysis.png"
    ]
    for p in out_paths:
        fig.savefig(p, dpi=400, bbox_inches='tight')
        print(f"Saved: {p}")
    plt.close()

if __name__ == "__main__":
    generate_figure_8()
