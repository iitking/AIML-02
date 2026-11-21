"""
ml/training/train_segmenter.py
==============================
Training script for the MONAI 2D U-Net lung segmenter.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.

Usage
-----
python ml/training/train_segmenter.py \\
    --data-dir data/processed \\
    --output-dir ml/weights \\
    --epochs 30 \\
    --batch-size 4 \\
    --lr 1e-4 \\
    --device cuda
"""

from __future__ import annotations

import argparse
import glob
import json
import logging
import os
import time
from pathlib import Path
from typing import Optional

import torch
import torch.nn as nn
from torch.utils.data import DataLoader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("train_segmenter")


# ---------------------------------------------------------------------------
# Combined Loss: DiceLoss + BCEWithLogitsLoss (0.5 each)
# ---------------------------------------------------------------------------


class CombinedDiceBCELoss(nn.Module):
    """Combined Dice and BCE with logits loss (50/50 weighting)."""

    def __init__(self, dice_loss_fn: nn.Module) -> None:
        super().__init__()
        self.dice_loss = dice_loss_fn
        self.bce_loss = nn.BCEWithLogitsLoss()

    def forward(self, logits: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
        """
        logits: (B, 2, H, W)
        target: (B, 1, H, W) or (B, H, W) binary mask
        """
        # Ensure target is float for BCE and one-hot / appropriate shape
        if target.ndim == 3:
            target_expanded = target.unsqueeze(1)
        else:
            target_expanded = target

        # target_expanded has values 0 or 1.
        # Dice loss from MONAI can accept to_onehot_y=True if target is class index
        d_loss = self.dice_loss(logits, target_expanded)

        # For BCE, one-hot encode target to (B, 2, H, W)
        b, c, h, w = logits.shape
        target_onehot = torch.zeros_like(logits)
        target_indices = target_expanded.long().clamp(0, c - 1)
        target_onehot.scatter_(1, target_indices, 1.0)

        b_loss = self.bce_loss(logits, target_onehot)
        return 0.5 * d_loss + 0.5 * b_loss


# ---------------------------------------------------------------------------
# Transforms & Dataset Setup
# ---------------------------------------------------------------------------


def get_transforms(image_size: int = 512):
    """Return training and validation MONAI transforms."""
    from monai import transforms

    # Handle AddChanneld vs EnsureChannelFirstd for MONAI version compatibility
    channel_transform = (
        transforms.EnsureChannelFirstd(keys=["image", "mask"])
        if hasattr(transforms, "EnsureChannelFirstd")
        else transforms.AddChanneld(keys=["image", "mask"])
    )

    train_transforms = transforms.Compose([
        transforms.LoadImaged(keys=["image", "mask"]),
        channel_transform,
        transforms.Resized(keys=["image", "mask"], spatial_size=(image_size, image_size), mode=("bilinear", "nearest")),
        transforms.NormalizeIntensityd(keys=["image"]),
        transforms.RandFlipd(keys=["image", "mask"], prob=0.5, spatial_axis=1),
        transforms.RandRotate90d(keys=["image", "mask"], prob=0.5, max_k=3),
        transforms.EnsureTyped(keys=["image", "mask"]),
    ])

    val_transforms = transforms.Compose([
        transforms.LoadImaged(keys=["image", "mask"]),
        channel_transform,
        transforms.Resized(keys=["image", "mask"], spatial_size=(image_size, image_size), mode=("bilinear", "nearest")),
        transforms.NormalizeIntensityd(keys=["image"]),
        transforms.EnsureTyped(keys=["image", "mask"]),
    ])

    return train_transforms, val_transforms


def build_data_dicts(data_dir: Path) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Scan directory for paired images and masks, returning train/val dicts."""
    images_dir = data_dir / "images"
    masks_dir = data_dir / "masks"

    if not images_dir.exists() or not masks_dir.exists():
        logger.warning(
            "Images or masks directory not found under %s. Using dummy pairing logic.",
            data_dir,
        )
        return [], []

    image_files = sorted(glob.glob(str(images_dir / "*.png")) + glob.glob(str(images_dir / "*.jpg")))
    data_list = []
    for img_path in image_files:
        name = Path(img_path).name
        mask_path = masks_dir / name
        if mask_path.exists():
            data_list.append({"image": str(img_path), "mask": str(mask_path)})

    if not data_list:
        logger.warning("No paired (image, mask) files found in %s and %s", images_dir, masks_dir)
        return [], []

    # 80/20 train/val split
    split_idx = int(0.8 * len(data_list))
    return data_list[:split_idx], data_list[split_idx:]


# ---------------------------------------------------------------------------
# Training Logic
# ---------------------------------------------------------------------------


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Train MONAI 2D U-Net Lung Segmenter (FOR EDUCATIONAL USE ONLY)."
    )
    p.add_argument("--data-dir", default="data/processed", help="Path to processed data.")
    p.add_argument("--output-dir", default="ml/weights", help="Directory to save model weights.")
    p.add_argument("--epochs", type=int, default=30, help="Number of training epochs.")
    p.add_argument("--batch-size", type=int, default=4, help="Batch size.")
    p.add_argument("--lr", type=float, default=1e-4, help="Learning rate.")
    p.add_argument("--image-size", type=int, default=512, help="Spatial resolution.")
    p.add_argument("--device", default="cpu", choices=["cpu", "cuda", "mps"], help="Device.")
    p.add_argument("--cache-rate", type=float, default=1.0, help="Cache rate for CacheDataset.")
    p.add_argument("--num-workers", type=int, default=2, help="Dataloader workers.")
    p.add_argument("--mlflow-experiment", default="lung-segmenter", help="MLflow experiment name.")
    return p


def main() -> None:
    args = build_arg_parser().parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        logger.warning("CUDA not available, falling back to CPU.")
        args.device = "cpu"
    elif args.device == "mps" and not torch.backends.mps.is_available():
        logger.warning("MPS not available, falling back to CPU.")
        args.device = "cpu"
    device = torch.device(args.device)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    from monai.data import CacheDataset, DataLoader as MonaiDataLoader
    from monai.losses import DiceLoss
    from monai.metrics import DiceMetric
    from ml.models.segmenter import LungSegmenter

    train_files, val_files = build_data_dicts(Path(args.data_dir))
    train_tf, val_tf = get_transforms(args.image_size)

    # If no data exists, log and gracefully exit or create minimal synthetic setup for verification
    if len(train_files) == 0:
        logger.warning(
            "No data files found in %s. To train, place paired images in %s/images and masks in %s/masks.",
            args.data_dir,
            args.data_dir,
            args.data_dir,
        )
        # Create an initialized model and save initial weights so pipeline stages have a weight artifact
        model = LungSegmenter().to(device)
        model.save_checkpoint(
            output_dir / "segmenter.pth",
            epoch=0,
            metrics={"dice": 0.0},
        )
        logger.info("Saved initialized checkpoint to %s", output_dir / "segmenter.pth")
        return

    train_ds = CacheDataset(data=train_files, transform=train_tf, cache_rate=args.cache_rate, num_workers=args.num_workers)
    val_ds = CacheDataset(data=val_files, transform=val_tf, cache_rate=args.cache_rate, num_workers=args.num_workers)

    train_loader = MonaiDataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=args.num_workers)
    val_loader = MonaiDataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=args.num_workers)

    model = LungSegmenter().to(device)
    dice_loss_fn = DiceLoss(to_onehot_y=True, softmax=True)
    criterion = CombinedDiceBCELoss(dice_loss_fn=dice_loss_fn)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    dice_metric = DiceMetric(include_background=False, reduction="mean")

    try:
        import mlflow
        mlflow.set_experiment(args.mlflow_experiment)
        mlflow.start_run()
        use_mlflow = True
        mlflow.log_params({
            "epochs": args.epochs,
            "lr": args.lr,
            "batch_size": args.batch_size,
            "image_size": args.image_size,
            "device": args.device,
        })
    except ImportError:
        use_mlflow = False

    best_dice = -1.0
    best_epoch = -1

    for epoch in range(args.epochs):
        t0 = time.time()
        model.train()
        epoch_loss = 0.0
        step = 0
        for batch_data in train_loader:
            step += 1
            inputs, masks = batch_data["image"].to(device), batch_data["mask"].to(device)
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, masks)
            loss.backward()
            optimizer.step()
            epoch_loss += loss.item()

        epoch_loss /= max(step, 1)

        # Validation
        model.eval()
        dice_metric.reset()
        with torch.no_grad():
            for val_data in val_loader:
                val_inputs, val_masks = val_data["image"].to(device), val_data["mask"].to(device)
                val_outputs = model(val_inputs)
                val_outputs_prob = torch.softmax(val_outputs, dim=1)
                val_preds = val_outputs_prob.argmax(dim=1, keepdim=True)
                dice_metric(y_pred=val_preds, y=val_masks)

            metric_val = dice_metric.aggregate().item()

        elapsed = time.time() - t0
        logger.info(
            "Epoch [%d/%d] - Loss: %.4f - Dice: %.4f (%.1fs)",
            epoch + 1,
            args.epochs,
            epoch_loss,
            metric_val,
            elapsed,
        )

        if use_mlflow:
            mlflow.log_metric("train_loss", epoch_loss, step=epoch)
            mlflow.log_metric("val_dice", metric_val, step=epoch)

        if metric_val > best_dice:
            best_dice = metric_val
            best_epoch = epoch + 1
            model.save_checkpoint(
                output_dir / "segmenter.pth",
                epoch=epoch,
                optimizer_state=optimizer.state_dict(),
                metrics={"dice": best_dice},
            )
            logger.info("✓ New best segmenter saved with Dice=%.4f", best_dice)

    if use_mlflow:
        mlflow.end_run()

    logger.info("Segmentation training complete. Best Dice: %.4f at epoch %d", best_dice, best_epoch)


if __name__ == "__main__":
    main()
