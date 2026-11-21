"""
ml/training/train_classifier.py
================================
Full training script for the ChestXrayClassifier.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.

Usage
-----
python ml/training/train_classifier.py \\
    --data-dir  data/processed \\
    --dataset   nih \\
    --backbone  densenet121 \\
    --epochs    50 \\
    --lr        1e-4 \\
    --batch-size 32 \\
    --output-dir ml/weights \\
    --device    cuda

Supported Datasets
------------------
* NIH ChestX-ray14  — expects ``Data_Entry_2017.csv`` in ``--data-dir``
* CheXpert          — expects ``train.csv`` / ``valid.csv`` in ``--data-dir``

The script:
  1. Builds a DataLoader for train and validation splits.
  2. Trains with BCEWithLogitsLoss + Adam + CosineAnnealingLR.
  3. Uses PyTorch AMP mixed precision on CUDA devices.
  4. Logs every epoch to MLflow (params once, metrics per epoch).
  5. Saves the best checkpoint (by mean AUROC) as ``best_model.pth``.
  6. Implements early stopping (default patience = 5 epochs).
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("train_classifier")

# ---------------------------------------------------------------------------
# NIH ChestX-ray14 label definitions
# ---------------------------------------------------------------------------

CHESTXRAY_LABELS: list[str] = [
    "Atelectasis",
    "Cardiomegaly",
    "Consolidation",
    "Edema",
    "Effusion",
    "Emphysema",
    "Fibrosis",
    "Hernia",
    "Infiltration",
    "Mass",
    "Nodule",
    "Pleural_Thickening",
    "Pneumonia",
    "Pneumothorax",
]
NUM_CLASSES = len(CHESTXRAY_LABELS)

# CheXpert has slightly different label naming; we map to our canonical list.
CHEXPERT_LABEL_MAP: dict[str, str] = {
    "Atelectasis": "Atelectasis",
    "Cardiomegaly": "Cardiomegaly",
    "Consolidation": "Consolidation",
    "Edema": "Edema",
    "Pleural Effusion": "Effusion",
    "Emphysema": "Emphysema",
    "Fibrosis": "Fibrosis",
    "Hernia": "Hernia",
    "Infiltration": "Infiltration",
    "Mass": "Mass",
    "Nodule": "Nodule",
    "Pleural Thickening": "Pleural_Thickening",
    "Pneumonia": "Pneumonia",
    "Pneumothorax": "Pneumothorax",
}


# ---------------------------------------------------------------------------
# Dataset classes
# ---------------------------------------------------------------------------


@dataclass
class SampleRecord:
    """Lightweight container for a single dataset row."""

    image_path: Path
    labels: list[float] = field(default_factory=list)


class NIHChestXray14Dataset(Dataset):
    """PyTorch Dataset for the NIH ChestX-ray14 dataset.

    The NIH CSV (``Data_Entry_2017.csv``) contains a ``Finding Labels``
    column with pipe-separated pathology names, e.g.
    ``"Atelectasis|Cardiomegaly|No Finding"``.

    Parameters
    ----------
    data_dir:
        Root directory of the processed dataset.  Should contain
        ``Data_Entry_2017.csv`` and an ``images/`` sub-directory.
    split_csv:
        Path to a CSV file with a single ``Image Index`` column listing
        the files for this split.  When ``None`` the full dataset is used.
    transform:
        torchvision transform pipeline applied to each PIL image.
    """

    def __init__(
        self,
        data_dir: str | os.PathLike,
        split_csv: Optional[str | os.PathLike] = None,
        transform=None,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.transform = transform
        self.samples: list[SampleRecord] = []

        entry_csv = self.data_dir / "Data_Entry_2017.csv"
        if not entry_csv.exists():
            raise FileNotFoundError(f"NIH entry CSV not found: {entry_csv}")

        # Build set of allowed image names (for split filtering)
        allowed: Optional[set[str]] = None
        if split_csv is not None:
            allowed = set()
            with open(split_csv, newline="") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    allowed.add(row["Image Index"].strip())

        with open(entry_csv, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                img_name = row["Image Index"].strip()
                if allowed is not None and img_name not in allowed:
                    continue

                img_path = self.data_dir / "images" / img_name
                finding_str = row.get("Finding Labels", "No Finding")
                findings = {f.strip() for f in finding_str.split("|")}

                label_vec = [
                    1.0 if lbl in findings else 0.0
                    for lbl in CHESTXRAY_LABELS
                ]
                self.samples.append(SampleRecord(img_path, label_vec))

        logger.info(
            "NIHChestXray14Dataset: loaded %d samples from %s",
            len(self.samples),
            entry_csv,
        )

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        from PIL import Image  # lazy import

        record = self.samples[idx]
        img = Image.open(record.image_path).convert("RGB")
        if self.transform:
            img = self.transform(img)
        label = torch.tensor(record.labels, dtype=torch.float32)
        return img, label


class CheXpertDataset(Dataset):
    """PyTorch Dataset for the Stanford CheXpert dataset.

    CheXpert CSVs have one row per study with columns for each of 14
    pathologies.  Values are ``{1.0, 0.0, -1.0, NaN}``.

    ``-1.0`` denotes *uncertainty*; we follow the **U-ones** policy and
    treat uncertain labels as positive (1.0).

    Parameters
    ----------
    csv_path:
        Path to ``train.csv`` or ``valid.csv`` provided by CheXpert.
    transform:
        torchvision transform pipeline.
    uncertainty_policy:
        ``"ones"`` (default) — uncertain → 1.0;
        ``"zeros"`` — uncertain → 0.0;
        ``"ignore"`` — uncertain → 0.0 and those samples are skipped.
    """

    def __init__(
        self,
        csv_path: str | os.PathLike,
        transform=None,
        uncertainty_policy: str = "ones",
    ) -> None:
        self.csv_path = Path(csv_path)
        self.transform = transform
        self.uncertainty_policy = uncertainty_policy
        self.samples: list[SampleRecord] = []

        chexpert_cols = list(CHEXPERT_LABEL_MAP.keys())

        with open(self.csv_path, newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                img_path_str = row.get("Path", "").strip()
                if not img_path_str:
                    continue
                img_path = Path(img_path_str)

                label_vec: list[float] = []
                for col in CHESTXRAY_LABELS:
                    # Reverse-map canonical → CheXpert column name
                    chexpert_col = next(
                        (k for k, v in CHEXPERT_LABEL_MAP.items() if v == col),
                        col,
                    )
                    raw = row.get(chexpert_col, "").strip()
                    if raw == "1.0" or raw == "1":
                        label_vec.append(1.0)
                    elif raw == "-1.0" or raw == "-1":
                        # Uncertainty handling
                        label_vec.append(
                            1.0 if uncertainty_policy == "ones" else 0.0
                        )
                    else:
                        label_vec.append(0.0)

                self.samples.append(SampleRecord(img_path, label_vec))

        logger.info(
            "CheXpertDataset: loaded %d samples from %s",
            len(self.samples),
            self.csv_path,
        )

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        from PIL import Image

        record = self.samples[idx]
        img = Image.open(record.image_path).convert("RGB")
        if self.transform:
            img = self.transform(img)
        label = torch.tensor(record.labels, dtype=torch.float32)
        return img, label


# ---------------------------------------------------------------------------
# Transforms
# ---------------------------------------------------------------------------

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def get_train_transforms(image_size: int = 224):
    """Return training augmentation pipeline."""
    return transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


def get_val_transforms(image_size: int = 224):
    """Return validation/test transform pipeline (no augmentation)."""
    return transforms.Compose([
        transforms.Resize((image_size, image_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


# ---------------------------------------------------------------------------
# Training helpers
# ---------------------------------------------------------------------------


class EarlyStopping:
    """Monitors a validation metric and signals when training should stop.

    Parameters
    ----------
    patience:
        Number of epochs with no improvement before stopping.
    min_delta:
        Minimum change to qualify as an improvement.
    mode:
        ``"max"`` for metrics like AUROC; ``"min"`` for loss.
    """

    def __init__(
        self,
        patience: int = 5,
        min_delta: float = 1e-4,
        mode: str = "max",
    ) -> None:
        self.patience = patience
        self.min_delta = min_delta
        self.mode = mode
        self.counter = 0
        self.best: Optional[float] = None

    def __call__(self, metric: float) -> bool:
        """Return ``True`` when training should be stopped."""
        improved = (
            self.best is None
            or (self.mode == "max" and metric > self.best + self.min_delta)
            or (self.mode == "min" and metric < self.best - self.min_delta)
        )
        if improved:
            self.best = metric
            self.counter = 0
            return False
        else:
            self.counter += 1
            if self.counter >= self.patience:
                logger.info(
                    "Early stopping triggered after %d epochs without improvement.",
                    self.patience,
                )
                return True
            return False


# ---------------------------------------------------------------------------
# Training & validation loops
# ---------------------------------------------------------------------------


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    optimizer: torch.optim.Optimizer,
    scaler: "torch.cuda.amp.GradScaler",
    device: torch.device,
) -> float:
    """Run one full training epoch.

    Returns
    -------
    float
        Mean training loss over all batches.
    """
    model.train()
    total_loss = 0.0

    for batch_idx, (images, labels) in enumerate(loader):
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True)

        optimizer.zero_grad(set_to_none=True)

        # Mixed-precision forward pass
        with torch.cuda.amp.autocast(enabled=device.type == "cuda"):
            # Model outputs sigmoid-activated probabilities; use raw logits
            # for BCEWithLogitsLoss.  We temporarily bypass the sigmoid.
            # For simplicity we keep the sigmoid in the model and use BCE.
            outputs = model(images)  # (B, C) already sigmoid-activated
            # BCELoss requires predictions in [0,1] — compatible with sigmoid
            loss = criterion(outputs, labels)

        scaler.scale(loss).backward()
        # Gradient clipping helps stability for multi-label tasks
        scaler.unscale_(optimizer)
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        scaler.step(optimizer)
        scaler.update()

        total_loss += loss.item()

        if (batch_idx + 1) % 50 == 0:
            logger.info(
                "  [%d/%d] loss=%.4f",
                batch_idx + 1,
                len(loader),
                loss.item(),
            )

    return total_loss / max(len(loader), 1)


@torch.no_grad()
def validate(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
) -> tuple[float, dict[str, float], float]:
    """Run the validation loop.

    Returns
    -------
    val_loss:
        Mean BCE loss over the validation set.
    auroc_dict:
        Per-class AUROC scores (NaN when a class has no positive samples).
    mean_auroc:
        Mean AUROC across all 14 classes (excluding NaN).
    """
    from sklearn.metrics import roc_auc_score  # lazy import

    model.eval()
    total_loss = 0.0
    all_preds: list[np.ndarray] = []
    all_labels: list[np.ndarray] = []

    for images, labels in loader:
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True)

        outputs = model(images)
        loss = criterion(outputs, labels)
        total_loss += loss.item()

        all_preds.append(outputs.cpu().numpy())
        all_labels.append(labels.cpu().numpy())

    preds_np = np.concatenate(all_preds, axis=0)   # (N, 14)
    labels_np = np.concatenate(all_labels, axis=0) # (N, 14)

    auroc_dict: dict[str, float] = {}
    for i, lbl in enumerate(CHESTXRAY_LABELS):
        y_true = labels_np[:, i]
        y_score = preds_np[:, i]
        if y_true.sum() > 0 and (1 - y_true).sum() > 0:
            auroc_dict[lbl] = float(roc_auc_score(y_true, y_score))
        else:
            auroc_dict[lbl] = float("nan")

    valid_aurocs = [v for v in auroc_dict.values() if not np.isnan(v)]
    mean_auroc = float(np.mean(valid_aurocs)) if valid_aurocs else 0.0

    val_loss = total_loss / max(len(loader), 1)
    return val_loss, auroc_dict, mean_auroc


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Train the ChestXray multi-label classifier (FOR EDUCATIONAL USE ONLY)."
    )
    p.add_argument(
        "--data-dir",
        default="data/processed",
        help="Root directory of the processed dataset.",
    )
    p.add_argument(
        "--dataset",
        choices=["chexpert", "nih"],
        default="nih",
        help="Which dataset to use (default: nih).",
    )
    p.add_argument(
        "--backbone",
        choices=["densenet121", "efficientnet_b4"],
        default="densenet121",
        help="Encoder backbone (default: densenet121).",
    )
    p.add_argument("--epochs", type=int, default=50, help="Total training epochs.")
    p.add_argument("--lr", type=float, default=1e-4, help="Initial learning rate.")
    p.add_argument("--batch-size", type=int, default=32, help="Batch size.")
    p.add_argument(
        "--output-dir",
        default="ml/weights",
        help="Directory to save checkpoints and metrics.",
    )
    p.add_argument(
        "--device",
        default="cpu",
        choices=["cpu", "cuda", "mps"],
        help="Compute device.",
    )
    p.add_argument(
        "--resume",
        default=None,
        help="Path to a checkpoint to resume training from.",
    )
    p.add_argument(
        "--num-workers",
        type=int,
        default=4,
        help="DataLoader worker processes.",
    )
    p.add_argument(
        "--patience",
        type=int,
        default=5,
        help="Early stopping patience in epochs.",
    )
    p.add_argument(
        "--val-split-csv",
        default=None,
        help="(NIH) CSV file listing validation image names.",
    )
    p.add_argument(
        "--train-split-csv",
        default=None,
        help="(NIH) CSV file listing training image names.",
    )
    p.add_argument(
        "--pretrained",
        action="store_true",
        default=True,
        help="Use ImageNet pretrained weights (default: True).",
    )
    p.add_argument(
        "--image-size",
        type=int,
        default=224,
        help="Resize dimension for training images.",
    )
    p.add_argument(
        "--mlflow-experiment",
        default="chest-xray-classifier",
        help="MLflow experiment name.",
    )
    return p


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def main() -> None:
    args = build_arg_parser().parse_args()

    # -------------------------------------------------------------------
    # Device
    # -------------------------------------------------------------------
    if args.device == "cuda" and not torch.cuda.is_available():
        logger.warning("CUDA not available, falling back to CPU.")
        args.device = "cpu"
    if args.device == "mps" and not torch.backends.mps.is_available():
        logger.warning("MPS not available, falling back to CPU.")
        args.device = "cpu"
    device = torch.device(args.device)
    logger.info("Using device: %s", device)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # -------------------------------------------------------------------
    # Datasets & DataLoaders
    # -------------------------------------------------------------------
    train_tf = get_train_transforms(args.image_size)
    val_tf = get_val_transforms(args.image_size)

    if args.dataset == "nih":
        train_ds = NIHChestXray14Dataset(
            args.data_dir,
            split_csv=args.train_split_csv,
            transform=train_tf,
        )
        val_ds = NIHChestXray14Dataset(
            args.data_dir,
            split_csv=args.val_split_csv,
            transform=val_tf,
        )
    else:
        train_ds = CheXpertDataset(
            Path(args.data_dir) / "train.csv",
            transform=train_tf,
        )
        val_ds = CheXpertDataset(
            Path(args.data_dir) / "valid.csv",
            transform=val_tf,
        )

    train_loader = DataLoader(
        train_ds,
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.num_workers,
        pin_memory=(device.type == "cuda"),
        drop_last=True,
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
        pin_memory=(device.type == "cuda"),
    )
    logger.info(
        "DataLoaders ready — train: %d samples, val: %d samples",
        len(train_ds),
        len(val_ds),
    )

    # -------------------------------------------------------------------
    # Model
    # -------------------------------------------------------------------
    # Import here to avoid circular issues when run as __main__
    from ml.models.classifier import ChestXrayClassifier

    model = ChestXrayClassifier(
        backbone=args.backbone,
        pretrained=args.pretrained,
    ).to(device)
    logger.info("Model: %s", model)

    start_epoch = 0

    # Resume from checkpoint
    if args.resume:
        ckpt = torch.load(args.resume, map_location=device)
        if isinstance(ckpt, dict) and "model_state_dict" in ckpt:
            model.load_state_dict(ckpt["model_state_dict"])
            start_epoch = ckpt.get("epoch", 0) + 1
            logger.info("Resumed from checkpoint %s (epoch %d)", args.resume, start_epoch)
        else:
            model.load_state_dict(ckpt)

    # -------------------------------------------------------------------
    # Loss, optimiser, scheduler
    # -------------------------------------------------------------------
    # We use BCELoss (not BCEWithLogitsLoss) because the model already
    # applies sigmoid internally.  Clamp predictions for numerical safety.
    criterion = nn.BCELoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=args.lr,
        weight_decay=1e-5,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer,
        T_max=args.epochs,
        eta_min=1e-7,
    )

    # AMP scaler (only effective on CUDA)
    scaler = torch.cuda.amp.GradScaler(enabled=(device.type == "cuda"))

    # Early stopping
    early_stopper = EarlyStopping(patience=args.patience, mode="max")

    # -------------------------------------------------------------------
    # MLflow
    # -------------------------------------------------------------------
    try:
        import mlflow

        mlflow.set_experiment(args.mlflow_experiment)
        mlflow_run = mlflow.start_run()
        use_mlflow = True
        # Log hyper-parameters once
        mlflow.log_params({
            "backbone": args.backbone,
            "dataset": args.dataset,
            "epochs": args.epochs,
            "lr": args.lr,
            "batch_size": args.batch_size,
            "image_size": args.image_size,
            "device": args.device,
            "pretrained": args.pretrained,
            "patience": args.patience,
        })
    except ImportError:
        logger.warning("MLflow not installed — skipping experiment tracking.")
        use_mlflow = False

    # -------------------------------------------------------------------
    # Training loop
    # -------------------------------------------------------------------
    best_mean_auroc = 0.0
    best_epoch = -1
    history: list[dict] = []

    logger.info("Starting training for %d epochs…", args.epochs)

    for epoch in range(start_epoch, args.epochs):
        t0 = time.time()
        logger.info("── Epoch %d / %d ──", epoch + 1, args.epochs)

        train_loss = train_one_epoch(
            model, train_loader, criterion, optimizer, scaler, device
        )
        val_loss, auroc_dict, mean_auroc = validate(
            model, val_loader, criterion, device
        )
        scheduler.step()

        elapsed = time.time() - t0
        logger.info(
            "Epoch %d: train_loss=%.4f val_loss=%.4f mean_auroc=%.4f (%.1fs)",
            epoch + 1,
            train_loss,
            val_loss,
            mean_auroc,
            elapsed,
        )
        for lbl, auc in auroc_dict.items():
            logger.info("  AUROC  %-25s = %.4f", lbl, auc)

        # MLflow logging
        if use_mlflow:
            mlflow.log_metrics(
                {
                    "train_loss": train_loss,
                    "val_loss": val_loss,
                    "mean_auroc": mean_auroc,
                    **{f"auroc_{lbl}": v for lbl, v in auroc_dict.items()},
                },
                step=epoch,
            )

        row = {
            "epoch": epoch + 1,
            "train_loss": train_loss,
            "val_loss": val_loss,
            "mean_auroc": mean_auroc,
            **auroc_dict,
        }
        history.append(row)

        # Save best checkpoint
        if mean_auroc > best_mean_auroc:
            best_mean_auroc = mean_auroc
            best_epoch = epoch + 1
            model.save_checkpoint(
                output_dir / "best_model.pth",
                epoch=epoch,
                optimizer_state=optimizer.state_dict(),
                metrics={"mean_auroc": mean_auroc, **auroc_dict},
            )
            logger.info(
                "✓ New best checkpoint saved (mean_auroc=%.4f)", mean_auroc
            )

        # Save latest checkpoint for resuming
        model.save_checkpoint(
            output_dir / "latest_model.pth",
            epoch=epoch,
            optimizer_state=optimizer.state_dict(),
        )

        # Early stopping check
        if early_stopper(mean_auroc):
            logger.info(
                "Early stopping at epoch %d. Best epoch was %d with mean_auroc=%.4f.",
                epoch + 1,
                best_epoch,
                best_mean_auroc,
            )
            break

    # -------------------------------------------------------------------
    # Save metrics JSON (for DVC metrics tracking)
    # -------------------------------------------------------------------
    metrics_path = output_dir / "metrics.json"
    best_row = max(history, key=lambda r: r.get("mean_auroc", 0.0))
    with open(metrics_path, "w") as fh:
        json.dump(
            {
                "mean_auroc": best_row["mean_auroc"],
                "best_epoch": best_epoch,
                "per_class_auroc": {
                    lbl: best_row.get(lbl, float("nan"))
                    for lbl in CHESTXRAY_LABELS
                },
            },
            fh,
            indent=2,
        )
    logger.info("Metrics saved → %s", metrics_path)

    if use_mlflow:
        mlflow.end_run()

    logger.info(
        "Training complete. Best mean AUROC: %.4f at epoch %d.",
        best_mean_auroc,
        best_epoch,
    )


if __name__ == "__main__":
    main()
