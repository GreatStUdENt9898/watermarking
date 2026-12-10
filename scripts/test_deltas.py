import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import cv2
from src.security.crypto import KeyManager, CryptoSigner, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.watermark.dct import DCTWatermarker
from scripts.test_sample_conditions import do_jpeg

priv_k, pub_k = KeyManager.generate_keypair()
for delta in [16.0, 18.0]:
    wm = DCTWatermarker(delta=delta)
    successes = 0
    psnrs = []
    ssims = []
    for i in range(1, 6):
        img = cv2.imread(f"data/standard_datasets/Kodak/kodim{i:02d}.png")
        h, w = img.shape[:2]
        pl = CryptoSigner.sign_payload(AuthenticationPayload(image_id=f"k{i}", integrity_hash=compute_image_sha256(img), creator_id="t", version=2, image_width=w, image_height=h), priv_k)
        w_img, st = wm.embed(img, pl)
        psnrs.append(st["psnr_db"])
        ssims.append(st["ssim"])
        att = do_jpeg(w_img, 85)
        rec, ext_st = wm.extract(att)
        if ext_st["extraction_success"]:
            successes += 1
    print(f"Delta {delta}: JPEG Q85 success {successes}/5, embed PSNR = {sum(psnrs)/len(psnrs):.2f} dB, SSIM = {sum(ssims)/len(ssims):.4f}")
