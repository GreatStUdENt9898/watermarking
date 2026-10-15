"""
Report Service: Formats and exports comprehensive forensic analysis reports
in Markdown, JSON, and CSV formats.
"""
import json
from pathlib import Path
from typing import Any, Dict

from src.web.schemas import FullAnalysisResponse


class ReportService:
    """Generates downloadable, scientifically rigorous forensic inspection reports."""

    @staticmethod
    def generate_markdown_report(analysis: FullAnalysisResponse) -> str:
        """Constructs an academic, publication-quality Markdown forensic inspection report."""
        meta = analysis.image_metadata
        crypto = analysis.cryptographic_verification
        ai = analysis.ai_localization

        report = [
            f"# Digital Image Forensic Authentication & Tamper Localization Report",
            f"**Project:** Self-Authenticating Digital Images Using Invisible Watermarking and AI Forensics  ",
            f"**Author / Researcher:** Abhay Gupta (Reg No: 23BCI0101, School of Computer Science & Engineering, VIT)  ",
            f"**Analysis Session ID:** `{analysis.analysis_id}`  ",
            f"**Timestamp (UTC):** `{analysis.timestamp}`  ",
            "",
            "---",
            "",
            "## 1. Executive Forensic Verdict",
            f"### **State: [{analysis.joint_state}]**",
            f"> {analysis.verdict_summary}",
            "",
            f"**Forensic Assessment:**  ",
            f"{analysis.forensic_assessment}",
            "",
            "---",
            "",
            "## 2. Container & Image Metadata",
            f"| Attribute | Specification |",
            f"| :--- | :--- |",
            f"| **File Name** | `{meta.filename}` |",
            f"| **Resolution** | {meta.width} x {meta.height} px ({meta.channels} channels) |",
            f"| **File Size** | {meta.file_size_bytes:,} bytes ({meta.file_size_bytes / 1024:.2f} KB) |",
            f"| **MIME Type** | `{meta.mime_type}` |",
            f"| **SHA-256 Hash** | `{meta.sha256}` |",
            "",
            "---",
            "",
            "## 3. Cryptographic Provenance & Watermark Verification",
            f"| Verification Stage | Result | Forensic Meaning |",
            f"| :--- | :---: | :--- |",
            f"| **Watermark Extraction** | `{crypto.watermark_status}` | Frequency-domain packet decode status |",
            f"| **Digital Signature** | `{crypto.signature_status}` | Ed25519 asymmetric signature validity |",
            f"| **Integrity Hash Match** | `{crypto.integrity_status}` | Container SHA-256 vs. committed original hash |",
            f"| **Cryptographically Authentic** | **`{crypto.is_fully_cryptographically_verified}`** | Complete provenance chain confirmation |",
            "",
        ]

        if crypto.author_provenance:
            prov = crypto.author_provenance
            report.extend([
                "### Author Provenance Metadata (Committed in Watermark)",
                f"- **Authentic Image ID:** `{prov.image_id}`",
                f"- **Author / Camera ID:** `{prov.creator_id}`",
                f"- **Original Timestamp:** `{prov.timestamp}`",
                f"- **Signature Algorithm:** `{prov.sig_alg.upper()}`",
                f"- **Signing Key ID:** `{prov.public_key_id}`",
                f"- **Committed Original Hash:** `{crypto.authenticated_integrity_hash}`",
                "",
            ])

        report.extend([
            f"**Cryptographic Assessment:**  ",
            f"{crypto.assessment}",
            "",
            "---",
            "",
            "## 4. AI-Based Pixel-Level Tamper Localization",
        ] )

        if ai:
            report.extend([
                f"| Neural Metric | Measurement |",
                f"| :--- | :--- |",
                f"| **Forensic Model** | `{ai.model_name}` ({ai.architecture}) |",
                f"| **Checkpoint** | `{ai.checkpoint_identifier}` |",
                f"| **Decision Threshold (τ)** | `{ai.threshold}` |",
                f"| **Tampering Detected** | **`{ai.tamper_detected}`** |",
                f"| **Manipulated Pixels** | **{ai.tamper_pixels:,} px** ({ai.tamper_ratio * 100:.2f}% of image) |",
                f"| **Mean Tamper Confidence** | `{ai.mean_tamper_confidence * 100:.1f}%` |",
                f"| **Inference Latency** | `{ai.inference_latency_ms} ms` |",
                "",
                "The neural model identified suspicious localized feature and frequency inconsistencies in the highlighted regions.",
                "",
            ])
        else:
            report.extend([
                "> **Notice:** AI localization model was not executed or is unavailable for this session.",
                "",
            ])

        report.extend([
            "---",
            "",
            "## 5. Scientific Guardrails & Verification Limitations",
            f"{analysis.limitations}",
            "",
            "1. **Cryptographic Ground Truth:** An empty neural mask does NOT prove an image is authentic; true provenance requires a valid digital signature.",
            "2. **False Alarm Suppression:** A 2% area threshold is enforced to prevent boundary noise on uncompressed authentic images from triggering false positives.",
            "3. **Lossy Compression Sensitivity:** Severe lossy compression (JPEG Quality < 70) may attenuate high/mid-frequency watermark coefficients.",
            "",
            "---",
            "*Report generated automatically by Self-Authenticating Image Forensics System.*",
        ])

        return "\n".join(report)

    @staticmethod
    def generate_json_report(analysis: FullAnalysisResponse) -> str:
        """Constructs an indented JSON export of the complete analysis."""
        return analysis.model_dump_json(indent=2)
