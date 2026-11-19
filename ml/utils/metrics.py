"""
ml/utils/metrics.py
===================
Evaluation metrics for classification and segmentation models.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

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


def compute_auroc_per_class(
    y_true: np.ndarray,
    y_scores: np.ndarray,
    labels: list[str] = CHESTXRAY_LABELS,
) -> dict[str, float]:
    """Compute Area Under the Receiver Operating Characteristic (AUROC) per class.

    Parameters
    ----------
    y_true:
        Ground truth binary indicator matrix of shape (N, C).
    y_scores:
        Predicted probability scores in [0, 1] of shape (N, C).
    labels:
        Names corresponding to each of the C classes.

    Returns
    -------
    dict[str, float]
        Dictionary mapping class label to AUROC score. If a class has only
        one unique ground truth value in the sample, float('nan') is returned.
    """
    from sklearn.metrics import roc_auc_score

    auroc_dict: dict[str, float] = {}
    num_classes = len(labels)

    for i in range(num_classes):
        label_name = labels[i]
        true_col = y_true[:, i]
        score_col = y_scores[:, i]

        # Check if both positive and negative samples exist
        if len(np.unique(true_col)) > 1:
            try:
                auc = float(roc_auc_score(true_col, score_col))
            except Exception as e:
                logger.warning("Failed computing AUROC for %s: %s", label_name, e)
                auc = float("nan")
        else:
            auc = float("nan")

        auroc_dict[label_name] = auc

    return auroc_dict


def compute_mean_auroc(auroc_dict: dict[str, float]) -> float:
    """Compute average AUROC across valid (non-NaN) class scores.

    Parameters
    ----------
    auroc_dict:
        Mapping of class label to AUROC score.

    Returns
    -------
    float
        Mean AUROC score or 0.0 if no valid scores exist.
    """
    valid = [v for v in auroc_dict.values() if not np.isnan(v)]
    if not valid:
        return 0.0
    return float(np.mean(valid))


def compute_dice_coefficient(
    pred_mask: np.ndarray,
    gt_mask: np.ndarray,
    smooth: float = 1e-6,
) -> float:
    """Compute the Dice Similarity Coefficient (DSC) between two binary masks.

    DSC = (2 * |X ∩ Y| + smooth) / (|X| + |Y| + smooth)

    Parameters
    ----------
    pred_mask:
        Binary predicted mask (0 or 1).
    gt_mask:
        Binary ground truth mask (0 or 1).
    smooth:
        Smoothing factor to prevent division by zero.

    Returns
    -------
    float
        Dice score in [0.0, 1.0].
    """
    pred_flat = pred_mask.astype(bool).flatten()
    gt_flat = gt_mask.astype(bool).flatten()

    intersection = np.logical_and(pred_flat, gt_flat).sum()
    total_elements = pred_flat.sum() + gt_flat.sum()

    if total_elements == 0:
        return 1.0  # Both masks are completely empty

    dice = (2.0 * intersection + smooth) / (total_elements + smooth)
    return float(dice)


def classification_summary(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    labels: list[str] = CHESTXRAY_LABELS,
) -> dict[str, Any]:
    """Generate a classification metrics summary dict using sklearn.

    Parameters
    ----------
    y_true:
        Ground truth binary array of shape (N, C).
    y_pred:
        Binarized predictions array of shape (N, C).
    labels:
        List of target class names.

    Returns
    -------
    dict
        Structured classification report containing precision, recall, f1-score.
    """
    from sklearn.metrics import classification_report

    try:
        report = classification_report(
            y_true,
            y_pred,
            target_names=labels,
            output_dict=True,
            zero_division=0,
        )
        return report
    except Exception as exc:
        logger.error("Failed to generate classification report: %s", exc)
        return {"error": str(exc)}
