# Cryptographic Authentication & Invisible Watermarking Architecture

**Project:** Self-Authenticating Digital Images Using Invisible Watermarking and AI-Based Tamper Localization  
**Author / Researcher:** Abhay Gupta (Reg. No: 23BCI0101)  
**Institution:** School of Computer Science and Engineering (SCOPE), Vellore Institute of Technology (VIT)  
**Document Type:** Technical Architecture Specification & Security Analysis  
**Status:** Historical Architecture Reference (Single-image smoke benchmark below; see [../Team21_Dataset_Reporting_Checklist_Final.docx](../Team21_Dataset_Reporting_Checklist_Final.docx) and [../Research_Paper_Final/cas-sc-template.pdf](../Research_Paper_Final/cas-sc-template.pdf) for final 500-image audited watermarking results: `38.7791 ± 1.3960 dB` PSNR, `0.9648` SSIM, `397/500` JPEG Q85 recovery)  
**Date:** October 2026  

---

## 1. Executive Overview

This document formally specifies the corrected cryptographic authentication and frequency-domain invisible watermarking pipeline. It directly addresses the review requirements identified by the evaluation committee:
1. **Explicit Hash-and-Sign Timing:** Disentangling the unwatermarked master image ($I_{\text{orig}}$), the watermarked distribution container ($I_{\text{wm}}$), and the digital signature.
2. **Resolution of the SHA-256 Invalidation Paradox:** Replacing ambiguous single-hash equality with a rigorous **4-Level Forensic Verification Protocol**.
3. **Capacity vs. Signature Size Analysis:** Mathematical proofs and implementations for 128×128 (constrained capacity) and $\ge 256 \times 256$ (standard capacity) containers.
4. **Formal Attacker Model & Cryptographic Threat Analysis:** Explicit security reductions and physical limitations against removal, replacement, re-embedding, and private-key compromise.
5. **Closed-Loop Adaptive Feedback:** Empirical guarantees ensuring freshly watermarked containers achieve 100% extraction success.

---

## 2. Corrected Authentication Workflow

The workflow separates **author provenance** (who signed the asset metadata) from **exact pixel integrity** (whether pixels match bit-for-bit) and **spatial tamper localization** (identifying spliced/forged regions when pixels differ).

```mermaid
flowchart TD
    subgraph STAGE_1["Stage 1: Ingestion & Commitment"]
        A["Original Master Image (I_orig)"] --> B["Memory Canonicalization (C-contiguous uint8)"]
        B --> C["Compute Master SHA-256 Digest (H_orig)"]
        C --> D["Construct Authentication Manifest / Payload"]
        D --> E["Canonical Serialization (RFC 8785 / Compact Binary)"]
        E --> F["Ed25519 Private Key Signing (Sign_SK)"]
    end

    subgraph STAGE_2["Stage 2: Closed-Loop Watermark Embedding"]
        F --> G["Determine Wire Mode (MODE_COMPACT vs MODE_LOCATOR)"]
        G --> H["DCT Mid-Frequency Differential Modulation (8x8 Y Blocks)"]
        H --> I["Inverse DCT & Dynamic Range Clamping [0, 255]"]
        I --> J{"Closed-Loop Extraction Verification"}
        J -- "Failure (Boundary Clipping)" --> K["Adaptive Delta Boost (+4.0)"]
        K --> H
        J -- "Success (CRC-32 Verified)" --> L["Watermarked Distribution Container (I_wm)"]
        L --> M["Compute Container SHA-256 Digest (H_container)"]
    end

    subgraph STAGE_3["Stage 3: 4-Level Forensic Inspection"]
        N["Received Image (I_received)"] --> O["Level 1: Robust Watermark Extraction (DCT Domain)"]
        O --> P["Level 2: Manifest Digital Signature Verification (Ed25519 PK)"]
        P --> Q["Level 3: Exact Bit-Level Integrity Check (H_received vs H_container / H_orig)"]
        Q --> R["Level 4: AI Deep Forensic Localization (MVSS-Net / Dual-Stream)"]
        R --> S["Joint Forensic State Classification"]
    end
```

### Detailed Pipeline Steps:

1. **Ingestion & Canonicalization:**
   - Raw image input $I_{\text{orig}} \in \mathbb{R}^{H \times W \times 3}$ is canonicalized into contiguous, C-order, 8-bit unsigned integer bytes.
2. **Master Hash Commitment ($H_{\text{orig}}$):**
   - Cryptographic SHA-256 is computed over canonical bytes:
     $$H_{\text{orig}} = \text{SHA-256}(\text{bytes}(I_{\text{orig}}))$$
3. **Payload Construction:**
   - Metadata is assembled: unique UUID (`image_id`), timestamp (UTC ISO 8601), author identifier (`creator_id`), image dimensions ($W \times H$), and $H_{\text{orig}}$.
4. **Digital Signature Generation:**
   - An Ed25519 elliptic-curve private key signs the canonical payload bytes:
     $$\sigma = \text{Ed25519\_Sign}_{SK}(\text{canonical\_bytes}(\text{Payload}))$$
5. **Closed-Loop DCT Embedding:**
   - $I_{\text{orig}}$ is converted to $Y\text{Cr}\text{Cb}$.
   - The luminance ($Y$) channel is partitioned into non-overlapping $8 \times 8$ blocks.
   - Payload bits are modulated into mid-frequency AC coefficient pairs along diagonal 7:
     $$\text{Pair}_1 = ((4,3), (3,4)), \quad \text{Pair}_2 = ((5,2), (2,5))$$
   - Differential Modulation Rule with step size $\Delta$:
     $$\text{If } b = 1 \text{ and } (c_1 - c_2) < \Delta: \quad c_1 \leftarrow c_1 + \frac{\Delta - (c_1 - c_2)}{2}, \quad c_2 \leftarrow c_2 - \frac{\Delta - (c_1 - c_2)}{2}$$
     $$\text{If } b = 0 \text{ and } (c_2 - c_1) < \Delta: \quad c_2 \leftarrow c_2 + \frac{\Delta - (c_2 - c_1)}{2}, \quad c_1 \leftarrow c_1 - \frac{\Delta - (c_2 - c_1)}{2}$$
   - **Feedback Verification:** After IDCT and clamping to $[0, 255]$, an immediate extraction trial is executed. If boundary clipping corrupted any bit, $\Delta$ is incremented by $+4.0$ and re-embedded, guaranteeing 100% extraction on pristine containers.
6. **Container Hash Commitment ($H_{\text{container}}$):**
   - The SHA-256 hash of the resulting watermarked image $I_{\text{wm}}$ is computed and recorded in the sidecar manifest `image.manifest.json`:
     $$H_{\text{container}} = \text{SHA-256}(\text{bytes}(I_{\text{wm}}))$$

---

## 3. The 4-Level Forensic Verification Framework

The system enforces an explicit separation between cryptographic proof of origin, exact bit integrity, and spatial localization:

| Level | Verification Scope | Mechanism | Success Criteria | Forensic Meaning |
| :--- | :--- | :--- | :--- | :--- |
| **Level 1** | **Watermark Extraction** | DCT AC pair sign detection + CRC-32 | CRC matches packet header | In-band provenance signal survived transmission. |
| **Level 2** | **Manifest Provenance** | Ed25519 Curve25519 verification | $PK \cdot \sigma \stackrel{?}{=} \text{valid}$ | Metadata and commitments were authentically signed by keyholder. |
| **Level 3** | **Exact Pixel Integrity** | SHA-256 hash comparison | $H_{\text{received}} == H_{\text{container}}$ or $H_{\text{orig}}$ | Distinguishes bit-exact authentic containers from altered images. |
| **Level 4** | **Spatial Tamper Localization** | MVSS-Net BayarConv + RGB streams | Density $\ge 0.02$, $N \ge 15\text{ px}$ | Distinguishes benign global edits from malicious localized forgeries. |

> [!IMPORTANT]
> **Cryptographic Principle:** A valid Ed25519 signature alone NEVER proves an image's pixel content is pristine. It only proves that the *manifest* was authored by the keyholder. Exact pixel integrity requires Level 3, and localized manipulation detection requires Level 4.

---

## 4. Mathematical Payload Capacity vs. Signature Size Analysis

### 4.1 Block Geometry and Raw Capacity
Let an image have spatial dimensions $H \times W$ pixels. Partitioning the luminance channel into $B \times B$ blocks ($B=8$) yields:
$$N_{\text{blocks}} = \left\lfloor \frac{H}{8} \right\rfloor \times \left\lfloor \frac{W}{8} \right\rfloor$$
Using $k=2$ bit-pairs per block (mid-frequency diagonal 7), total raw embedding capacity $C$ is:
$$C = N_{\text{blocks}} \times k \quad \text{bits} = \frac{N_{\text{blocks}} \times k}{8} \quad \text{bytes}$$

- **For $128 \times 128$:** $N_{\text{blocks}} = 16 \times 16 = 256 \implies C = 512\text{ bits} = 64\text{ bytes}$.
- **For $256 \times 256$:** $N_{\text{blocks}} = 32 \times 32 = 1,024 \implies C = 2,048\text{ bits} = 256\text{ bytes}$.
- **For $512 \times 512$:** $N_{\text{blocks}} = 64 \times 64 = 4,096 \implies C = 8,192\text{ bits} = 1,024\text{ bytes}$.

### 4.2 Payload Wire Formats

#### Format A: Self-Contained Signed Manifest (`MODE_COMPACT`, Version 2)
Used when image capacity $C \ge 1,096\text{ bits}$ (resolutions $\ge 256 \times 256$):

| Field | Description | Type / Encoding | Size |
| :--- | :--- | :--- | :---: |
| Magic Header | System framing identifier (`SAIF`) | ASCII bytes | 4 bytes |
| Version | Wire format identifier (`0x02`) | uint8 | 1 byte |
| Image UUID | Content / asset identifier | Raw 128-bit UUID | 16 bytes |
| Master SHA-256 ($H_{\text{orig}}$) | Canonical master image hash | Raw 256-bit digest | 32 bytes |
| Creation Timestamp | UTC creation epoch | uint32 (seconds) | 4 bytes |
| Creator Hash | CRC-32 hash of author ID | uint32 | 4 bytes |
| Public Key Fingerprint | First 8 bytes of SHA-256(PK) | Raw 64-bit fingerprint | 8 bytes |
| Digital Signature | Ed25519 cryptographic signature | Raw 512-bit signature | 64 bytes |
| Checksum | Packet CRC-32 | uint32 | 4 bytes |
| **Total Packet Size** | | | **137 bytes (1,096 bits)** |

- **Capacity Fit at $256 \times 256$:** Available $2,048\text{ bits} \ge 1,096\text{ bits}$ (Repetition factor: $1.86\times$).
- **Capacity Fit at $512 \times 512$:** Available $8,192\text{ bits} \ge 1,096\text{ bits}$ (Repetition factor: $7.47\times$).

#### Format B: Compact Authenticated Provenance Locator (`MODE_LOCATOR`, Version 3)
Designed specifically for constrained resolutions ($128 \times 128$) where total capacity is exactly 512 bits (64 bytes). The 64-byte Ed25519 signature is stored in an external/sidecar manifest `image.manifest.json`, and the in-band watermark anchors the cryptographic commitment:

| Field | Description | Type / Encoding | Size |
| :--- | :--- | :--- | :---: |
| Magic Header | System framing identifier (`SAIF`) | ASCII bytes | 4 bytes |
| Version | Wire format identifier (`0x03`) | uint8 | 1 byte |
| Image UUID | Asset identifier | Raw 128-bit UUID | 16 bytes |
| Manifest / Master Hash | SHA-256 commitment ($H_{\text{manifest}}$ / $H_{\text{orig}}$) | Raw 256-bit digest | 32 bytes |
| Creation Timestamp | UTC creation epoch | uint32 (seconds) | 4 bytes |
| Creator Hash | CRC-16 of author ID | uint16 | 2 bytes |
| Flags | Reserved flags / dimensions | uint8 | 1 byte |
| Checksum | Packet CRC-32 | uint32 | 4 bytes |
| **Total Packet Size** | | | **64 bytes (512 bits)** |

- **Capacity Fit at $128 \times 128$:** Available $512\text{ bits} == 512\text{ bits}$ (Exact 100% fit, zero truncation).

---

## 5. Attacker Model & Threat Matrix

We define the threat model using Kerckhoffs' principle: the attacker knows the algorithms, frequency bands, block sizes, and model architectures.

```
Attacker Hierarchy:
├── Level 0: Casual Attacker (Unaware of watermarking; applies copy-move/splicing).
├── Level 1: Benign Transmission Channel (Applies lossy compression, resizing, social media transcoding).
├── Level 2: Informed Adversary (Knows DCT watermarking; attempts removal, scrubbing, or transplanting).
└── Level 3: Cryptographic Adversary (Attempts key extraction, signature forging, or collision creation).
```

### Threat Analysis & Physical Limitations:

| Threat / Attack Vector | Attacker Objective | System Defense Mechanism | Result & Residual Limitation |
| :--- | :--- | :--- | :--- |
| **Local Image Tampering (Splicing / Inpainting)** | Alter visual semantics (e.g. splice face or weapon). | Level 3 detects $H_{\text{received}} \ne H_{\text{orig}}$. Level 4 (MVSS-Net) localizes manipulated pixels. | **DEFENDED:** Flagged as `AUTHENTICATED_TAMPERED`. Spliced mask localized with pixel heatmap. |
| **Watermark Removal (Scrubbing / Heavy Filtering)** | Strip watermark to claim image is untrusted or unwatermarked. | Verifier detects absence of `SAIF` packet (`NOT_FOUND`). | **LIMITATION:** An attacker can strip the watermark via extreme lossy compression (JPEG $Q < 50$) or heavy low-pass filtering. However, the system reports `UNWATERMARKED_CLEAN`, preventing the attacker from claiming authenticated status. |
| **Watermark Transplant / Splicing** | Extract watermark from Image A and embed into fraudulent Image B. | Signature verification binds Image A's UUID, dimensions, and $H_{\text{orig}}$ to creator's public key. | **DEFENDED:** On Image B, $H_{\text{received}} \ne H_{\text{orig}}(A)$. Flagged as `HASH_MISMATCH` or `INVALID_SIGNATURE`. |
| **Unauthorized Signature Creation** | Forge signature of authentic creator. | Under discrete logarithm hardness on Curve25519 (128-bit security), forging an Ed25519 signature is computationally infeasible ($> 2^{128}$ ops). | **DEFENDED:** Attacker cannot forge signature without the private key. |
| **Private-Key Compromise** | Steal author private key. | Private keys stored offline in encrypted PKCS#8 PEM. Never sent to client or embedded in image. | **LIMITATION:** If private key is stolen, attacker can sign arbitrary images. Requires external PKI / Certificate Revocation List (CRL). |
| **Re-Embedding / Replay Attack** | Take old watermarked image and re-publish with modified timestamp. | UTC timestamp, nonces, and image dimensions are cryptographically bound inside the signed payload. | **DEFENDED:** Modifying timestamp alters canonical bytes, invalidating Ed25519 signature. |

---

## 6. Empirical Benchmark Results

Measured using [`src/security/watermark/benchmarking.py`](../src/security/watermark/benchmarking.py) on authentic reference image `data/raw/synthetic_smoke/images/auth_001.png`:

### 6.1 Visual Imperceptibility & Efficiency
| Algorithm | Domain | PSNR (dB) | SSIM | Capacity (bits) | Embedding Time | Extraction Time |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **DCT-Block8x8-DualPair ($\Delta=18.0$)** | Frequency (DCT) | **41.48 dB** | **0.9459** | 2,738 bits | 45.12 ms | 15.34 ms |
| **DWT-2D-HAAR-DiffMod ($\Delta=16.0$)** | Frequency (DWT) | **35.99 dB** | **0.8283** | 11,250 bits | 24.25 ms | 8.11 ms |
| **LSB-Spatial-PRNG (Seed=42)** | Spatial (LSB) | **75.18 dB** | **1.0000** | 90,000 bits | 4.90 ms | 3.71 ms |

### 6.2 Robustness & Survival Across Transformations
| Attack Vector | Parameter / Severity | DCT (Survival / BER) | Signature Verified | DWT Survival | LSB Survival |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **No Distortion (Clean)** | Baseline container | **PASSED (0.00)** | **YES** | PASSED (0.00) | PASSED (0.00) |
| **JPEG Compression** | Quality = 95 | **PASSED (0.00)** | **YES** | PASSED (0.00) | FAILED (1.00) |
| **JPEG Compression** | Quality = 85 | **PASSED (0.00)** | **YES** | FAILED (1.00) | FAILED (1.00) |
| **JPEG Compression** | Quality = 70 | FAILED (1.00)* | NO | FAILED (1.00) | FAILED (1.00) |
| **JPEG Compression** | Quality = 50 | FAILED (1.00)* | NO | FAILED (1.00) | FAILED (1.00) |
| **Gaussian Noise** | $\sigma = 2.0$ | **PASSED (0.00)** | **YES** | PASSED (0.00) | FAILED (1.00) |
| **Gaussian Noise** | $\sigma = 5.0$ | **PASSED (0.00)** | **YES** | PASSED (0.00) | FAILED (1.00) |
| **Gaussian Blur** | $3 \times 3, \sigma=0.8$ | FAILED (1.00) | NO | FAILED (1.00) | FAILED (1.00) |
| **Resizing (Bicubic)** | $0.9\times \rightarrow 1.0\times$ | FAILED (1.00) | NO | FAILED (1.00) | FAILED (1.00) |
| **Border Cropping** | $5\%$ margin crop | FAILED (1.00) | NO | FAILED (1.00) | FAILED (1.00) |
| **Format Conversion** | WebP ($Q=90$) | **PASSED (0.00)** | **YES** | PASSED (0.00) | FAILED (1.00) |
| **Format Conversion** | BMP (Lossless) | **PASSED (0.00)** | **YES** | PASSED (0.00) | PASSED (0.00) |

*\*Note on Severe JPEG & Spatial Attacks:* Under unquantized differential modulation without Reed-Solomon error correction, high-frequency quantization at $Q \le 70$ flips isolated mid-frequency coefficient pairs. Because CRC-32 detects all single-byte corruptions, the packet is safely rejected rather than outputting forged or corrupted metadata.

---

## 7. Joint State Classification Matrix

The integration between cryptographic provenance (Levels 1–3) and AI localization (Level 4) is formalized by the decision table:

| Level 1: Watermark | Level 2: Signature | Level 3: Pixel Hash | Level 4: AI Tamper | Final Joint State Classification | Summary Assessment |
| :---: | :---: | :---: | :---: | :--- | :--- |
| **VALID** | **VALID** | **MATCH** | **CLEAN** | `VERIFIED_AUTHENTIC` | Pristine container or unwatermarked master verified bit-exact. |
| **VALID** | **VALID** | **MISMATCH** | **TAMPER DETECTED** | `AUTHENTICATED_TAMPERED` | Authentic author signed asset, but localized forgery detected. |
| **VALID** | **VALID** | **MISMATCH** | **CLEAN** | `INTEGRITY_MISMATCH_NO_LOCALIZATION` | Global benign re-compression/filter; no localized splice found. |
| **NOT FOUND** | **MISSING** | **N/A** | **TAMPER DETECTED** | `FORGERY_UNAUTHENTICATED_SOURCE` | Unsigned image with neural evidence of pixel tampering. |
| **NOT FOUND** | **MISSING** | **N/A** | **CLEAN** | `UNWATERMARKED_CLEAN` | Clean image lacking cryptographic protection. |
| **VALID** | **INVALID** | **MISMATCH** | **ANY** | `INVALID_SIGNATURE_CLEAN` / `FORGERY` | Forged or corrupted digital signature detected. |
