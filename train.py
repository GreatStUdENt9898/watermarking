"""
CLI Command: Train pixel-level tamper localization model.
Usage:
    python train.py --help
    python train.py --config config/model_config.yaml
    python train.py --epochs 5 --batch-size 2
"""
import argparse
from pathlib import Path
import sys

import torch
from torch.optim import AdamW
from torch.optim.lr_scheduler import ReduceLROnPlateau
from torch.utils.data import DataLoader
import yaml

from src.data.dataset import ForensicTamperDataset
from src.models.unet import UNet
from src.training.losses import get_loss_function
from src.training.trainer import ForensicModelTrainer, set_seed
from src.utils.logger import get_logger

logger = get_logger("train_cli")


def load_config(path: Path) -> dict:
    if not path.exists():
        logger.error(f"Configuration file not found: {path}")
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Train Forensic U-Net Localization Model")
    parser.add_argument("--config", type=str, default="config/model_config.yaml", help="Path to YAML configuration")
    parser.add_argument("--epochs", type=int, default=None, help="Override number of training epochs")
    parser.add_argument("--batch-size", type=int, default=None, help="Override training batch size")
    parser.add_argument("--lr", type=float, default=None, help="Override learning rate")
    parser.add_argument("--image-size", type=int, nargs=2, default=None, help="Override image dimensions: H W")
    parser.add_argument("--device", type=str, default=None, help="Override compute device (cpu, cuda)")
    parser.add_argument("--manifest", type=str, default=None, help="Override manifest CSV path")

    args = parser.parse_args()
    config = load_config(Path(args.config))

    # Apply command-line overrides
    if args.epochs is not None:
        config.setdefault("training", {})["epochs"] = args.epochs
    if args.batch_size is not None:
        config.setdefault("training", {})["batch_size"] = args.batch_size
    if args.lr is not None:
        config.setdefault("training", {})["learning_rate"] = args.lr
    if args.image_size is not None:
        config.setdefault("training", {})["target_size"] = args.image_size
    if args.manifest is not None:
        config.setdefault("paths", {})["manifest_path"] = args.manifest

    # Set deterministic random seed
    seed = config.get("training", {}).get("random_seed", 42)
    set_seed(seed)

    # Resolve device
    if args.device:
        device = torch.device(args.device)
    else:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    logger.info(f"Target compute device: {device}")

    # Load datasets
    manifest_path = Path(config.get("paths", {}).get("manifest_path", "data/processed/dataset_manifest.csv"))
    if not manifest_path.exists():
        logger.error(
            f"Manifest not found at {manifest_path}. Please execute `python run_data_pipeline.py` first."
        )
        sys.exit(1)

    target_size = tuple(config.get("training", {}).get("target_size", [128, 128]))
    batch_size = config.get("training", {}).get("batch_size", 2)
    num_workers = config.get("training", {}).get("num_workers", 0)

    train_dataset = ForensicTamperDataset(
        manifest=manifest_path,
        split="train",
        target_size=target_size,
        is_training=True,
    )
    val_dataset = ForensicTamperDataset(
        manifest=manifest_path,
        split="val",
        target_size=target_size,
        is_training=False,
    )

    if len(train_dataset) == 0:
        logger.error("Train dataset split contains 0 valid samples! Check manifest.")
        sys.exit(1)

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=(device.type == "cuda"),
        drop_last=(len(train_dataset) > batch_size),
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=(device.type == "cuda"),
    )

    # Initialize model
    model_cfg = config.get("model", {})
    model = UNet(
        in_channels=model_cfg.get("in_channels", 3),
        out_channels=model_cfg.get("out_channels", 1),
        init_features=model_cfg.get("init_features", 32),
        dropout_prob=model_cfg.get("dropout_prob", 0.1),
    )
    total_p, trainable_p = model.get_num_parameters()
    logger.info(f"Initialized U-Net architecture ({trainable_p:,} trainable / {total_p:,} total parameters).")

    # Loss, Optimizer, and LR Scheduler
    criterion = get_loss_function(config)
    lr = config.get("training", {}).get("learning_rate", 0.001)
    weight_decay = config.get("training", {}).get("weight_decay", 1e-4)
    optimizer = AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)

    scheduler = ReduceLROnPlateau(
        optimizer,
        mode="min",
        factor=config.get("training", {}).get("lr_factor", 0.5),
        patience=config.get("training", {}).get("lr_patience", 2),
        min_lr=config.get("training", {}).get("min_lr", 1e-5),
    )

    # Run training
    trainer = ForensicModelTrainer(
        model=model,
        train_loader=train_loader,
        val_loader=val_loader,
        criterion=criterion,
        optimizer=optimizer,
        config=config,
        device=device,
        scheduler=scheduler,
    )

    history = trainer.fit()
    logger.info("Training pipeline finished successfully.")


if __name__ == "__main__":
    main()
