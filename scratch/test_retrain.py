import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import torch
from torch.utils.data import DataLoader
from torch.optim import AdamW
from src.data.dataset import ForensicTamperDataset
from src.models.registry import ModelRegistry
from src.training.losses import FocalTverskyLoss
from src.evaluation.metrics import compute_pixel_metrics, MetricTracker

train_ds = ForensicTamperDataset(manifest="data/processed/dataset_manifest.csv", split="train", target_size=(128, 128), is_training=True)
val_ds = ForensicTamperDataset(manifest="data/processed/dataset_manifest.csv", split="val", target_size=(128, 128), is_training=False)

train_loader = DataLoader(train_ds, batch_size=2, shuffle=True)
val_loader = DataLoader(val_ds, batch_size=1, shuffle=False)

model = ModelRegistry.create("unet")
criterion = FocalTverskyLoss(alpha=0.3, beta=0.7, gamma=0.75)
optimizer = AdamW(model.parameters(), lr=0.001)

print("Testing 5 epochs of UNet with Focal Tversky Loss...")
for epoch in range(1, 6):
    model.train()
    t_loss = 0.0
    for imgs, masks, _ in train_loader:
        optimizer.zero_grad()
        logits = model(imgs)
        loss = criterion(logits, masks)
        loss.backward()
        optimizer.step()
        t_loss += loss.item() * imgs.size(0)
    t_loss /= len(train_ds)

    model.eval()
    tracker = MetricTracker()
    with torch.no_grad():
        for imgs, masks, _ in val_loader:
            probs = torch.sigmoid(model(imgs))
            pred = (probs >= 0.5).float()
            metrics = compute_pixel_metrics(pred[0], masks[0])
            tracker.update(metrics)
    avg = tracker.get_averages()
    print(f"Epoch {epoch}: train_loss={t_loss:.4f}, val_dice={avg['dice']:.4f}, val_recall={avg['recall']:.4f}, val_spec={avg['specificity']:.4f}")
