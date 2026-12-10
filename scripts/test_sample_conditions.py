import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cv2
import io
import numpy as np
from PIL import Image
from src.security.crypto import KeyManager, CryptoSigner, compute_image_sha256
from src.security.payload import AuthenticationPayload
from src.security.watermark.dct import DCTWatermarker
from src.security.verifier import CryptographicVerifier, SignatureStatus, IntegrityStatus
from src.security.watermark.benchmarking import compute_bit_error_rate

img = cv2.imread('data/standard_datasets/Kodak/kodim01.png')
priv_k, pub_k = KeyManager.generate_keypair()
wm = DCTWatermarker(delta=16.0)
h, w = img.shape[:2]
payload = AuthenticationPayload(
    image_id='test-01',
    integrity_hash=compute_image_sha256(img),
    creator_id='tester',
    version=2,
    image_width=w,
    image_height=h
)
signed_pl = CryptoSigner.sign_payload(payload, priv_k)
w_img, stats = wm.embed(img, signed_pl)
c_hash = compute_image_sha256(w_img)
raw_bytes = signed_pl.to_binary()

def do_jpeg(im, q):
    p = Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
    b = io.BytesIO()
    p.save(b, 'JPEG', quality=q)
    b.seek(0)
    return cv2.cvtColor(np.array(Image.open(b)), cv2.COLOR_RGB2BGR)

conditions = [
    ('Clean', w_img),
    ('JPEG Q95', do_jpeg(w_img, 95)),
    ('JPEG Q85', do_jpeg(w_img, 85)),
    ('JPEG Q70', do_jpeg(w_img, 70)),
    ('JPEG Q50', do_jpeg(w_img, 50)),
    ('Noise s=2', np.clip(w_img.astype(float) + np.random.RandomState(42).normal(0, 2, w_img.shape), 0, 255).astype(np.uint8)),
    ('Noise s=5', np.clip(w_img.astype(float) + np.random.RandomState(42).normal(0, 5, w_img.shape), 0, 255).astype(np.uint8)),
    ('Blur 3x3', cv2.GaussianBlur(w_img, (3, 3), 0.8)),
    ('Resize 0.9x', cv2.resize(cv2.resize(w_img, (int(w*0.9), int(h*0.9)), interpolation=cv2.INTER_LINEAR), (w, h), interpolation=cv2.INTER_LINEAR)),
    ('Bright +25', np.clip(w_img.astype(int) + 25, 0, 255).astype(np.uint8)),
    ('Contrast 1.2x', np.clip(128.0 + 1.2 * (w_img.astype(float) - 128.0), 0, 255).astype(np.uint8))
]

verifier = CryptographicVerifier(watermarker=wm)
for name, att in conditions:
    rec_b, ext_s = wm.extract(att)
    ber, _ = compute_bit_error_rate(raw_bytes, rec_b)
    res = verifier.verify(att, pub_k, reference_hash=c_hash)
    ext_ok = ext_s.get('extraction_success', False)
    sig_ok = (res.signature_status == SignatureStatus.VALID)
    hash_ok = (res.integrity_status == IntegrityStatus.VERIFIED_MATCH)
    print(f"{name:15s}: BER={ber:.4f}, ext={ext_ok}, sig={sig_ok}, hash={hash_ok}")
