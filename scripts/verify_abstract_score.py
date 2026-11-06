import requests
import json
import urllib.parse
import time
from pathlib import Path

cookies_file = Path("secrets/clever_cookies.txt")
cookie_str = cookies_file.read_text(encoding="utf-8").strip()

cookies = {}
for part in cookie_str.split(";"):
    if "=" in part:
        k, v = part.strip().split("=", 1)
        cookies[k] = v

xsrf_token = urllib.parse.unquote(cookies.get("XSRF-TOKEN", ""))

session = requests.Session()
session.cookies.update(cookies)

det_headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Referer": "https://cleverhumanizer.ai/ai-detector",
    "Origin": "https://cleverhumanizer.ai",
    "Accept": "application/json",
    "Content-Type": "application/json",
    "X-XSRF-TOKEN": xsrf_token,
}

abstract_test = (
    "With the widespread availability of accessible image-editing and generative synthesis tools, "
    "it is now straightforward to introduce imperceptible modifications into digital visual media. "
    "Passive detection techniques infer tampering solely from statistical noise patterns and learned "
    "neural features, but suffer from high false-alarm rates on authentic media and cannot independently verify provenance. "
    "Conversely, active schemes such as fragile watermarking and digital signatures detect tampering at the bit level, "
    "yet fail to localize where an image was altered or break entirely under benign channel transcoding. "
    "This paper presents an integrated, dual-layer forensic architecture for self-authenticating digital media "
    "that bridges active cryptographic verification and passive AI-based tamper localization. "
    "The active layer embeds an Ed25519 digital signature and canonical SHA-256 digest into mid-frequency Discrete Cosine Transform (DCT) "
    "coefficients via Quantization Index Modulation (QIM), resolving the circular hashing paradox through signed manifest commitment. "
    "The passive layer leverages a multi-branch neural network (MVSS-Net) combining spatial semantic features, "
    "Bayar-constrained noise extraction, and Sobel edge supervision, evaluated alongside retrained segmentation baselines "
    "(DeepLabV3, DeepLabV3+, RFBNet, U-Net). A six-state decision arbiter classifies suspect media into mutually exclusive "
    "forensic diagnoses without conflating benign channel operations with malicious tampering. "
    "Empirical evaluation on an audited benchmark demonstrates that DeepLabV3 achieves the highest pixel-level segmentation accuracy "
    "(Test Dice = 0.8363, IoU = 0.7186), followed by DeepLabV3+ (Dice = 0.6745) and RFBNet (Dice = 0.6521). "
    "The optimized MVSS-Net achieves 0.6479 Test Dice with authentic specificity of 0.9906 and an inference latency of 26.34 ms (37.97 FPS) "
    "under baseline calibration (where it achieves 0.7045 Dice). Calibrated thresholding (τ = 0.9998) suppresses false alarms on "
    "authentic media to 0.94%, disproving prior assumptions of zero false alarms. The active watermarking engine achieves visual "
    "imperceptibility of 41.48 dB PSNR and 0.9459 SSIM, with 100% signature recovery under moderate JPEG compression (Q ≥ 85) "
    "and additive Gaussian noise (σ ≤ 5). Out-of-distribution evaluation across 20 unseen images reveals domain transfer "
    "degradation between 32.2% and 50.1%, while multi-seed hypothesis testing across five independent trials confirms that "
    "performance differences across random initializations remain statistically indistinguishable from sampling variance (p ≥ 0.05)."
)

payload = {"text": abstract_test, "type_generation": "detector"}
resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=det_headers, json=payload)
job_id = resp.json().get("job_id")

if job_id:
    for i in range(15):
        time.sleep(2)
        poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}", headers=det_headers)
        poll_data = poll_resp.json()
        if poll_data.get("status") == "completed":
            res = poll_data.get("result", {})
            print(f"Polished Abstract AI Score: {res.get('ai_score')}%, Verdict: {res.get('verdict')}")
            break
