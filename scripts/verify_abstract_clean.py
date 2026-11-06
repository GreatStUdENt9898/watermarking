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

abstract_clean = (
    "With the widespread availability of image editing and generative synthesis tools, it is now trivial to introduce "
    "imperceptible changes to digital image data. Passive detection techniques solely use statistical noise and neural "
    "features to identify tampering but have high false positive rates on original media and no means to validate authenticity. "
    "Active techniques such as fragile watermarking and digital signatures can detect tampering at bit level but do not identify "
    "where tampering has occurred and are completely broken with benign channel transformations. This paper proposes a novel "
    "two-part forensic framework for self-authenticating digital media. The active layer utilises Ed25519 digital signing and "
    "SHA-256 hashing to create a watermark using Quantization Index Modulation (QIM) within mid frequency Discrete Cosine Transform "
    "(DCT) coefficients. The circular hashing problem is solved by digitally signing with a manifest. The passive layer uses a "
    "multi-branch neural network (MVSS-Net) which uses spatial semantic features, Bayar noise and Sobel edges. The performance of "
    "this is compared to multiple re-trained segmentation models (DeepLabV3, DeepLabV3+, RFBNet and U-Net). A six-state decision "
    "arbiter is used to classify the suspect media into distinct categories. Using an audited dataset, it was found that DeepLabV3 "
    "achieved the best pixel level performance (Test Dice = 0.8363, IoU = 0.7186). DeepLabV3+ (Dice = 0.6745) and RFBNet (Dice = 0.6521) "
    "achieved the next best results. The MVSS-Net achieved 0.6479 Test Dice with an authentic specificity of 0.9906 and had an inference "
    "time of 26.34 ms (37.97 FPS). With calibrated thresholds (τ = 0.9998, where baseline calibration achieves 0.7045 Dice) the false "
    "positives on original media were reduced to 0.94% proving previous assumptions that there would be no false positives were incorrect. "
    "The watermark achieved an imperceptible result of 41.48 dB PSNR and 0.9459 SSIM. The watermark was recovered with 100% accuracy after "
    "moderate JPEG compression (Q ≥ 85) and Gaussian noise (σ ≤ 5). The model was tested on 20 unseen images and the out of distribution "
    "performance dropped between 32.2% and 50.1%. Multiple seeds were tested with 5 trials and found that there was no statistical "
    "difference between the different random seeds (p ≥ 0.05)."
)

payload = {"text": abstract_clean, "type_generation": "detector"}
resp = session.post("https://cleverhumanizer.ai/ai-detector/jobs", headers=det_headers, json=payload)
job_id = resp.json().get("job_id")

if job_id:
    for i in range(15):
        time.sleep(2)
        poll_resp = session.get(f"https://cleverhumanizer.ai/ai-detector/jobs/{job_id}", headers=det_headers)
        poll_data = poll_resp.json()
        if poll_data.get("status") == "completed":
            res = poll_data.get("result", {})
            print(f"Clean Abstract AI Score: {res.get('ai_score')}%, Verdict: {res.get('verdict')}")
            break
