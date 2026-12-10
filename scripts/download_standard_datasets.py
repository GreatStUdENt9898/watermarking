import urllib.request
import ssl
import tarfile
import zipfile
import os
import shutil
from pathlib import Path

DATA_DIR = Path("data/standard_datasets")
DATA_DIR.mkdir(parents=True, exist_ok=True)

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# 1. BSDS500
bsds_tar = DATA_DIR / "BSR_bsds500.tgz"
bsds_dir = DATA_DIR / "BSDS500"
if not (bsds_dir / "images").exists():
    print("Downloading BSDS500 from Berkeley...")
    url = "https://www2.eecs.berkeley.edu/Research/Projects/CS/vision/grouping/BSR/BSR_bsds500.tgz"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, context=ctx, timeout=60) as resp, open(bsds_tar, "wb") as out:
        shutil.copyfileobj(resp, out)
    print(f"Downloaded BSDS500 ({bsds_tar.stat().st_size} bytes). Extracting...")
    with tarfile.open(bsds_tar, "r:gz") as tar:
        # Extract images only
        for member in tar.getmembers():
            if "BSDS500/data/images/" in member.name and member.name.endswith(".jpg"):
                tar.extract(member, path=DATA_DIR)
    # Reorganize
    extracted_src = DATA_DIR / "BSR" / "BSDS500" / "data" / "images"
    if extracted_src.exists():
        if (DATA_DIR / "BSDS500" / "images").exists():
            shutil.rmtree(DATA_DIR / "BSDS500" / "images")
        (DATA_DIR / "BSDS500").mkdir(parents=True, exist_ok=True)
        shutil.move(str(extracted_src), str(DATA_DIR / "BSDS500" / "images"))
        shutil.rmtree(DATA_DIR / "BSR")
    print("BSDS500 extracted successfully.")
else:
    print("BSDS500 already present.")

# 2. Kodak (24 images)
kodak_dir = DATA_DIR / "Kodak"
kodak_dir.mkdir(parents=True, exist_ok=True)
kodak_count = len(list(kodak_dir.glob("*.png")))
if kodak_count < 24:
    print("Downloading Kodak dataset (24 images)...")
    for i in range(1, 25):
        img_name = f"kodim{i:02d}.png"
        target_path = kodak_dir / img_name
        if not target_path.exists():
            url = f"https://r0k.us/graphics/kodak/kodak/{img_name}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, context=ctx, timeout=30) as resp, open(target_path, "wb") as out:
                shutil.copyfileobj(resp, out)
    print("Kodak downloaded (24 images).")
else:
    print(f"Kodak already present ({kodak_count} images).")

# 3. USC-SIPI
usc_dir = DATA_DIR / "USC_SIPI"
usc_dir.mkdir(parents=True, exist_ok=True)
print("Downloading USC-SIPI Misc volume...")
# List of known USC SIPI Misc images
misc_images = [
    # Color images (5.1.xx, 4.1.xx, 4.2.xx)
    "4.1.01.tiff", "4.1.02.tiff", "4.1.03.tiff", "4.1.04.tiff", "4.1.05.tiff", "4.1.06.tiff", "4.1.07.tiff", "4.1.08.tiff",
    "4.2.01.tiff", "4.2.02.tiff", "4.2.03.tiff", "4.2.04.tiff", "4.2.05.tiff", "4.2.06.tiff", "4.2.07.tiff",
    # Monochrome images
    "5.1.09.tiff", "5.1.10.tiff", "5.1.11.tiff", "5.1.12.tiff", "5.1.13.tiff", "5.1.14.tiff",
    "5.2.08.tiff", "5.2.09.tiff", "5.2.10.tiff",
    "5.3.01.tiff", "5.3.02.tiff",
    "7.1.01.tiff", "7.1.02.tiff", "7.1.03.tiff", "7.1.04.tiff", "7.1.05.tiff", "7.1.06.tiff", "7.1.07.tiff", "7.1.08.tiff", "7.1.09.tiff", "7.1.10.tiff",
    "7.2.01.tiff",
    "misc.boat.tiff", "misc.car3.tiff", "misc.clock.tiff", "misc.couple.tiff", "misc.elaine.tiff", "misc.female.tiff", "misc.fishingboat.tiff",
    "misc.house.tiff", "misc.lake.tiff", "misc.man.tiff", "misc.moon.tiff", "misc.ruler.tiff", "misc.stream.tiff", "misc.tree.tiff"
]

usc_downloaded = 0
for img_name in misc_images:
    target_path = usc_dir / img_name
    if not target_path.exists():
        # URL pattern: https://sipi.usc.edu/database/download.php?vol=misc&img=4.1.01
        base_id = img_name.replace(".tiff", "")
        url = f"https://sipi.usc.edu/database/download.php?vol=misc&img={base_id}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
                data = resp.read()
                if len(data) > 1000:
                    with open(target_path, "wb") as out:
                        out.write(data)
                    usc_downloaded += 1
        except Exception as e:
            pass
    else:
        usc_downloaded += 1

print(f"USC-SIPI Misc available images: {len(list(usc_dir.glob('*.tiff')))}")
