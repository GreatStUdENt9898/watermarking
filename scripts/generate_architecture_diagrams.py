"""
Publication-Quality Diagram Generator for Research Paper:
Generates vector-clean, high-resolution figures for:
1. Complete System Architecture (fig_system_architecture.png)
2. Forensic Decision & Verification Workflow (fig_forensic_workflow.png)
"""
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches


def generate_system_architecture_diagram():
    """Generates a professional 4-layer system architecture diagram."""
    out_path = Path("research_deliverables/figures/fig_system_architecture.png")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(14, 8.5), dpi=300)
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 9)
    ax.axis("off")
    fig.patch.set_facecolor("#ffffff")

    # Title
    ax.text(7, 8.6, "Dual-Layer Forensic Architecture for Self-Authenticating Digital Images",
            ha="center", va="center", fontsize=14, fontweight="bold", color="#0f172a")

    # Layer 1: Ingestion & Validation
    l1_box = patches.FancyBboxPatch((1.0, 7.2), 12.0, 1.0, boxstyle="round,pad=0.15",
                                    ec="#0284c7", fc="#f0f9ff", lw=2)
    ax.add_patch(l1_box)
    ax.text(7.0, 7.7, "Layer 1: Input Ingestion & Security Validation",
            ha="center", va="center", fontsize=11, fontweight="bold", color="#0369a1")
    ax.text(7.0, 7.4, "Multi-part File Upload  •  MIME / Header Verification  •  Dimension Check (>=32x32, <=25MB)  •  Container Sanitization",
            ha="center", va="center", fontsize=9, color="#334155")

    # Connecting arrow down
    ax.annotate("", xy=(7.0, 6.7), xytext=(7.0, 7.2),
                arrowprops=dict(arrowstyle="->", lw=2, color="#64748b"))

    # Branch Split Arrows
    ax.annotate("", xy=(3.8, 6.7), xytext=(7.0, 6.7),
                arrowprops=dict(arrowstyle="-", lw=2, color="#64748b"))
    ax.annotate("", xy=(10.2, 6.7), xytext=(7.0, 6.7),
                arrowprops=dict(arrowstyle="-", lw=2, color="#64748b"))
    ax.annotate("", xy=(3.8, 6.3), xytext=(3.8, 6.7),
                arrowprops=dict(arrowstyle="->", lw=2, color="#047857"))
    ax.annotate("", xy=(10.2, 6.3), xytext=(10.2, 6.7),
                arrowprops=dict(arrowstyle="->", lw=2, color="#4338ca"))

    # Layer 2A: Active Cryptographic Subsystem (Left Box)
    l2a_box = patches.FancyBboxPatch((1.0, 3.4), 5.6, 2.9, boxstyle="round,pad=0.2",
                                     ec="#059669", fc="#ecfdf5", lw=2)
    ax.add_patch(l2a_box)
    ax.text(3.8, 6.0, "Layer 2A: Active Cryptographic Subsystem",
            ha="center", va="center", fontsize=11, fontweight="bold", color="#047857")
    ax.text(3.8, 5.55, "• 8x8 Luminance Block Partitioning & 2D-DCT Transform",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(3.8, 5.2, "• Mid-Frequency QIM Modulation (Delta = 18.0)",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(3.8, 4.85, "• Payload Framing: Magic 'IMGW' + Length + CRC32",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(3.8, 4.5, "• Asymmetric Cryptography: Ed25519 (Curve25519) Sign/Verify",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(3.8, 4.15, "• Canonical Integrity Commitment: SHA-256 Digest (RFC 8785)",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(3.8, 3.75, "Outputs: [Signature Valid: T/F, Hash Matched: T/F, Payload Extracted: T/F]",
            ha="center", va="center", fontsize=8, fontweight="bold", color="#047857")

    # Layer 2B: Passive Neural Localization Subsystem (Right Box)
    l2b_box = patches.FancyBboxPatch((7.4, 3.4), 5.6, 2.9, boxstyle="round,pad=0.2",
                                     ec="#4f46e5", fc="#eef2ff", lw=2)
    ax.add_patch(l2b_box)
    ax.text(10.2, 6.0, "Layer 2B: Passive AI Localization Subsystem",
            ha="center", va="center", fontsize=11, fontweight="bold", color="#4338ca")
    ax.text(10.2, 5.55, "• Input Normalization & Bilinear Interpolation (128x128)",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(10.2, 5.2, "• Dual-Stream MVSS-Net: Semantic Branch + Noise Branch",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(10.2, 4.85, "• Constrained BayarConv Residual Extractor (Kernel 5x5)",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(10.2, 4.5, "• Multi-Scale Sobel Edge Supervision & Boundary Loss",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(10.2, 4.15, "• Calibrated Decision Thresholding (tau = 0.9998)",
            ha="center", va="center", fontsize=8.5, color="#1e293b")
    ax.text(10.2, 3.75, "Outputs: [Probability Heatmap, Binary Mask, Tamper Pixel Ratio]",
            ha="center", va="center", fontsize=8, fontweight="bold", color="#4338ca")

    # Arrows into Decision Arbiter
    ax.annotate("", xy=(3.8, 2.9), xytext=(3.8, 3.4),
                arrowprops=dict(arrowstyle="->", lw=2, color="#047857"))
    ax.annotate("", xy=(10.2, 2.9), xytext=(10.2, 3.4),
                arrowprops=dict(arrowstyle="->", lw=2, color="#4338ca"))
    ax.annotate("", xy=(7.0, 2.5), xytext=(3.8, 2.9),
                arrowprops=dict(arrowstyle="->", lw=2, color="#64748b"))
    ax.annotate("", xy=(7.0, 2.5), xytext=(10.2, 2.9),
                arrowprops=dict(arrowstyle="->", lw=2, color="#64748b"))

    # Layer 3: Multi-Tiered Non-Conflation Decision Arbiter
    l3_box = patches.FancyBboxPatch((1.0, 1.4), 12.0, 1.2, boxstyle="round,pad=0.15",
                                    ec="#b45309", fc="#fffbeb", lw=2)
    ax.add_patch(l3_box)
    ax.text(7.0, 2.3, "Layer 3: Multi-Tiered Non-Conflation Decision Arbiter",
            ha="center", va="center", fontsize=11, fontweight="bold", color="#b45309")
    ax.text(7.0, 1.95, "Strict Forensic Guardrails: Cryptographic Ground Truth Cannot Be Overridden by Probabilistic AI Predictions",
            ha="center", va="center", fontsize=8.5, fontweight="bold", color="#92400e")
    ax.text(7.0, 1.6, "1. VERIFIED_AUTHENTIC   2. AUTHENTICATED_TAMPERED   3. INTEGRITY_MISMATCH_NO_LOCALIZATION\n4. FORGERY_UNAUTHENTICATED   5. UNWATERMARKED_CLEAN   6. INVALID_SIGNATURE_CLEAN",
            ha="center", va="center", fontsize=8, color="#78350f")

    # Connecting arrow down to Layer 4
    ax.annotate("", xy=(7.0, 1.0), xytext=(7.0, 1.4),
                arrowprops=dict(arrowstyle="->", lw=2, color="#64748b"))

    # Layer 4: Output & Visualization
    l4_box = patches.FancyBboxPatch((1.0, 0.2), 12.0, 0.8, boxstyle="round,pad=0.15",
                                    ec="#475569", fc="#f8fafc", lw=2)
    ax.add_patch(l4_box)
    ax.text(7.0, 0.65, "Layer 4: Forensic Reporting & Interactive Diagnostics",
            ha="center", va="center", fontsize=11, fontweight="bold", color="#334155")
    ax.text(7.0, 0.35, "Original Container  •  Jet Heatmap  •  Binary Mask  •  Red Tamper Overlay  •  Cryptographic Audit Certificate",
            ha="center", va="center", fontsize=8.5, color="#64748b")

    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()
    print(f"Saved: {out_path}")


def generate_forensic_workflow_diagram():
    """Generates a step-by-step verification workflow flowchart."""
    out_path = Path("research_deliverables/figures/fig_forensic_workflow.png")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(13, 9), dpi=300)
    ax.set_xlim(0, 13)
    ax.set_ylim(0, 9)
    ax.axis("off")
    fig.patch.set_facecolor("#ffffff")

    ax.text(6.5, 8.6, "Step-by-Step Forensic Verification & Non-Conflation Decision Flowchart",
            ha="center", va="center", fontsize=13, fontweight="bold", color="#0f172a")

    # Step 1: Ingestion
    b1 = patches.FancyBboxPatch((4.5, 7.6), 4.0, 0.7, boxstyle="round,pad=0.1", ec="#2563eb", fc="#eff6ff", lw=1.5)
    ax.add_patch(b1)
    ax.text(6.5, 7.95, "Suspect Image Ingestion & Sanitization", ha="center", va="center", fontsize=9.5, fontweight="bold", color="#1e3a8a")

    # Arrow down
    ax.annotate("", xy=(6.5, 7.2), xytext=(6.5, 7.6), arrowprops=dict(arrowstyle="->", lw=1.5, color="#64748b"))

    # Diamond / Split: Watermark Search
    b_split = patches.Polygon([[6.5, 7.2], [8.8, 6.4], [6.5, 5.6], [4.2, 6.4]], ec="#059669", fc="#ecfdf5", lw=1.5)
    ax.add_patch(b_split)
    ax.text(6.5, 6.5, "DCT Mid-Freq Watermark\nExtracted & CRC-32 Valid?", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#047857")

    # YES Branch (Down)
    ax.annotate("YES (Watermark Present)", xy=(6.5, 5.1), xytext=(6.5, 5.6),
                arrowprops=dict(arrowstyle="->", lw=1.5, color="#047857"),
                ha="right", va="bottom", fontsize=8, color="#047857", fontweight="bold")

    # Crypto Verification Box
    b_crypto = patches.FancyBboxPatch((4.0, 4.3), 5.0, 0.8, boxstyle="round,pad=0.1", ec="#059669", fc="#ffffff", lw=1.5)
    ax.add_patch(b_crypto)
    ax.text(6.5, 4.7, "Verify Ed25519 Public Key Signature\nCompute SHA-256 Digest of Unwatermarked Container",
            ha="center", va="center", fontsize=8.5, color="#1e293b")

    # NO Branch (Right to Unwatermarked path)
    ax.annotate("NO", xy=(9.8, 6.4), xytext=(8.8, 6.4),
                arrowprops=dict(arrowstyle="->", lw=1.5, color="#dc2626"),
                ha="center", va="bottom", fontsize=8, color="#dc2626", fontweight="bold")
    b_no_wm = patches.FancyBboxPatch((9.8, 6.0), 2.8, 0.8, boxstyle="round,pad=0.1", ec="#dc2626", fc="#fef2f2", lw=1.5)
    ax.add_patch(b_no_wm)
    ax.text(11.2, 6.4, "Provenance Missing\n(Unsigned / Stripped)", ha="center", va="center", fontsize=8.5, fontweight="bold", color="#991b1b")

    # Passive AI Branch (Parallel left)
    b_ai = patches.FancyBboxPatch((0.4, 4.3), 3.2, 2.0, boxstyle="round,pad=0.1", ec="#4f46e5", fc="#eef2ff", lw=1.5)
    ax.add_patch(b_ai)
    ax.text(2.0, 5.9, "Parallel Passive AI Stream", ha="center", va="center", fontsize=9, fontweight="bold", color="#4338ca")
    ax.text(2.0, 5.3, "MVSS-Net Dual-Stream\nInference (128x128)", ha="center", va="center", fontsize=8, color="#1e293b")
    ax.text(2.0, 4.65, "Calibrated Thresholding\n(tau = 0.9998)\nTamper Ratio >= 0.05%?", ha="center", va="center", fontsize=8, color="#1e293b")

    # Connect ingestion to AI
    ax.annotate("", xy=(2.0, 6.3), xytext=(4.5, 7.95), arrowprops=dict(arrowstyle="->", lw=1.5, color="#4338ca", connectionstyle="arc3,rad=0.2"))

    # Decision Nodes
    # Left: AI prediction [Tamper Detected / Clean]
    # Center: Crypto status [Sig OK + Hash Match / Sig OK + Hash Diff / Sig Invalid]
    ax.annotate("", xy=(6.5, 3.6), xytext=(6.5, 4.3), arrowprops=dict(arrowstyle="->", lw=1.5, color="#64748b"))

    # Decision Matrix Box
    b_matrix = patches.FancyBboxPatch((0.5, 1.2), 12.0, 2.2, boxstyle="round,pad=0.15", ec="#0f172a", fc="#f8fafc", lw=2)
    ax.add_patch(b_matrix)
    ax.text(6.5, 3.1, "Non-Conflation Decision Arbiter: 6 Mutually Exclusive Joint States",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color="#0f172a")

    # 6 States mapped
    states = [
        ("1. VERIFIED_AUTHENTIC", "Sig: VALID | Hash: MATCH | AI: CLEAN", "#059669"),
        ("2. AUTHENTICATED_TAMPERED", "Sig: VALID | Hash: DIFF | AI: TAMPERED", "#d97706"),
        ("3. INTEGRITY_MISMATCH_NO_LOC", "Sig: VALID | Hash: DIFF | AI: CLEAN", "#b45309"),
        ("4. FORGERY_UNAUTHENTICATED", "Sig: NONE/FAIL | Hash: N/A | AI: TAMPERED", "#dc2626"),
        ("5. UNWATERMARKED_CLEAN", "Sig: NONE | Hash: N/A | AI: CLEAN", "#475569"),
        ("6. INVALID_SIGNATURE_CLEAN", "Sig: INVALID | Hash: N/A | AI: CLEAN", "#7c3aed"),
    ]
    for idx, (title, desc, col) in enumerate(states):
        x_pos = 1.0 + (idx % 3) * 3.8
        y_pos = 2.4 - (idx // 3) * 0.9
        sb = patches.FancyBboxPatch((x_pos, y_pos), 3.4, 0.7, boxstyle="round,pad=0.08", ec=col, fc="#ffffff", lw=1.2)
        ax.add_patch(sb)
        ax.text(x_pos + 1.7, y_pos + 0.45, title, ha="center", va="center", fontsize=7.5, fontweight="bold", color=col)
        ax.text(x_pos + 1.7, y_pos + 0.2, desc, ha="center", va="center", fontsize=6.8, color="#334155")

    # Arrow down to output
    ax.annotate("", xy=(6.5, 0.7), xytext=(6.5, 1.2), arrowprops=dict(arrowstyle="->", lw=1.5, color="#64748b"))

    # Final Output
    b_out = patches.FancyBboxPatch((3.0, 0.1), 7.0, 0.6, boxstyle="round,pad=0.1", ec="#334155", fc="#f1f5f9", lw=1.5)
    ax.add_patch(b_out)
    ax.text(6.5, 0.4, "Export Comprehensive 4-Panel Inspection Board & Cryptographic Verification Audit Certificate",
            ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1e293b")

    plt.tight_layout()
    plt.savefig(out_path, bbox_inches="tight")
    plt.close()
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    generate_system_architecture_diagram()
    generate_forensic_workflow_diagram()
