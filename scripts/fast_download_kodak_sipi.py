import concurrent.futures
import ssl
import urllib.request
from pathlib import Path

DATA_DIR = Path("data/standard_datasets")
kodak_dir = DATA_DIR / "Kodak"
usc_dir = DATA_DIR / "USC_SIPI"
kodak_dir.mkdir(parents=True, exist_ok=True)
usc_dir.mkdir(parents=True, exist_ok=True)

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def download_file(url, target_path):
    if target_path.exists() and target_path.stat().st_size > 1000:
        return f"Exists: {target_path.name}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=20) as resp:
            data = resp.read()
            if len(data) > 1000:
                with open(target_path, "wb") as f:
                    f.write(data)
                return f"Downloaded: {target_path.name} ({len(data)} bytes)"
            return f"Too small: {target_path.name}"
    except Exception as e:
        return f"Failed {target_path.name}: {e}"

tasks = []

# Kodak 1-24
for i in range(1, 25):
    img_name = f"kodim{i:02d}.png"
    target = kodak_dir / img_name
    url = f"https://r0k.us/graphics/kodak/kodak/{img_name}"
    tasks.append((url, target))

# USC SIPI Misc
misc_images = [
    # Color
    "4.1.01", "4.1.02", "4.1.03", "4.1.04", "4.1.05", "4.1.06", "4.1.07", "4.1.08",
    "4.2.01", "4.2.02", "4.2.03", "4.2.04", "4.2.05", "4.2.06", "4.2.07",
    # Monochrome
    "5.1.09", "5.1.10", "5.1.11", "5.1.12", "5.1.13", "5.1.14",
    "5.2.08", "5.2.09", "5.2.10",
    "5.3.01", "5.3.02",
    "7.1.01", "7.1.02", "7.1.03", "7.1.04", "7.1.05", "7.1.06", "7.1.07", "7.1.08", "7.1.09", "7.1.10",
    "7.2.01"
]
for base_id in misc_images:
    target = usc_dir / f"{base_id}.tiff"
    url = f"https://sipi.usc.edu/database/download.php?vol=misc&img={base_id}"
    tasks.append((url, target))

print(f"Starting parallel download of {len(tasks)} files with 8 threads...")
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
    futures = [executor.submit(download_file, url, tgt) for url, tgt in tasks]
    for future in concurrent.futures.as_completed(futures):
        res = future.result()
        if "Downloaded" in res or "Failed" in res:
            print(res)

print("Kodak files:", len(list(kodak_dir.glob("*.png"))))
print("USC-SIPI files:", len(list(usc_dir.glob("*.tiff"))))
