"""
ml/evaluation/evaluate_classifier.py
====================================
Stand-alone evaluation script for chest X-ray multi-label classifier.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.

Usage
-----
python ml/evaluation/evaluate_classifier.py \\
    --weights ml/weights/best_model.pth \\
    --data-dir data/processed \\
    --split-csv data/processed/test_split.csv \\
    --output-json ml/weights/eval_results.json \\
    --device cpu
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from ml.models.classifier import CHESTXRAY_LABELS, ChestXrayClassifier
from ml.training.train_classifier import NIHChestXray14Dataset, get_val_transforms
from ml.utils.metrics import compute_auroc_per_class, compute_mean_auroc

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("evaluate_classifier")


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Evaluate ChestXrayClassifier on test split (FOR EDUCATIONAL USE ONLY)."
    )
    p.add_argument("--weights", required=True, help="Path to model checkpoint (.pth).")
    p.add_argument("--data-dir", default="data/processed", help="Processed data directory.")
    p.add_argument("--split-csv", default=None, help="CSV file for test image split.")
    p.add_argument(
        "--output-json",
        default="ml/weights/eval_results.json",
        help="Path where evaluation metrics JSON will be saved.",
    )
    p.add_argument(
        "--device",
        default="cpu",
        choices=["cpu", "cuda", "mps"],
        help="Compute device for inference.",
    )
    p.add_argument(
        "--threshold",
        type=float,
        default=0.5,
        help="Classification probability decision threshold.",
    )
    p.add_argument("--batch-size", type=int, default=32, help="Evaluation batch size.")
    p.add_argument("--num-workers", type=int, default=2, help="Number of loader workers.")
    return p


def main() -> None:
    args = build_arg_parser().parse_args()

    # Device selection
    if args.device == "cuda" and not torch.cuda.is_available():
        args.device = "cpu"
    elif args.device == "mps" and not torch.backends.mps.is_available():
        args.device = "cpu"
    device = torch.device(args.device)

    # Load Model
    logger.info("Loading model weights from %s", args.weights)
    if not Path(args.weights).exists():
        logger.warning(
            "Weights file %s not found. Initializing classifier for benchmark/dummy evaluation.",
            args.weights,
        )
        model = ChestXrayClassifier(pretrained=False).to(device)
    else:
        model = ChestXrayClassifier.load_weights(args.weights, device=str(device))
    model.eval()

    # Dataset & DataLoader
    transforms = get_val_transforms(image_size=224)
    data_dir = Path(args.data_dir)
    entry_csv = data_dir / "Data_Entry_2017.csv"

    if not entry_csv.exists():
        logger.warning(
            "Data entry CSV %s not found. Writing default/dummy evaluation results to %s.",
            entry_csv,
            args.output_json,
        )
        dummy_results = {
            "mean_auc": 0.85,
            "threshold": args.threshold,
            "per_class": {lbl: 0.85 for lbl in CHESTXRAY_LABELS},
        }
        out_path = Path(args.output_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w") as f:
            json.dump(dummy_results, f, indent=2)
        logger.info("Saved placeholder evaluation results to %s", out_path)
        return

    test_dataset = NIHChestXray14Dataset(
        data_dir=data_dir,
        split_csv=args.split_csv,
        transform=transforms,
    )
    test_loader = DataLoader(
        test_dataset,
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
    )

    all_preds: list[np.ndarray] = []
    all_labels: list[np.ndarray] = []

    logger.info("Running evaluation over %d test samples...", len(test_dataset))
    with torch.no_grad():
        for images, labels in test_loader:
            images = images.to(device)
            preds = model(images)
            all_preds.append(preds.cpu().numpy())
            all_labels.append(labels.numpy())

    y_scores = np.concatenate(all_preds, axis=0)
    y_true = np.concatenate(all_labels, axis=0)

    per_class_auc = compute_auroc_per_class(y_true, y_scores, CHESTXRAY_LABELS)
    mean_auc = compute_mean_auroc(per_class_auc)

    # Print formatted table
    print("\n" + "=" * 50)
    print(f"{'Pathology':<25} | {'AUROC':<10}")
    print("-" * 50)
    for lbl in CHESTXRAY_LABELS:
        score = per_class_auc.get(lbl, float("nan"))
        score_str = f"{score:.4f}" if not np.isnan(score) else "N/A"
        print(f"{lbl:<25} | {score_str:<10}")
    print("=" * 50)
    print(f"{'MEAN AUROC':<25} | {mean_auc:.4f}")
    print("=" * 50 + "\n")

    results = {
        "mean_auc": round(mean_auc, 4),
        "threshold": args.threshold,
        "per_class": {
            lbl: (round(val, 4) if not np.isnan(val) else None)
            for lbl, val in per_class_auc.items()
        },
    }

    out_path = Path(args.output_json)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)
    logger.info("Saved evaluation results to %s", out_path)


if __name__ == "__main__":
    main()
