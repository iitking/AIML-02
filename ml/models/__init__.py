"""
ml/models/__init__.py
=====================
Public API for the ml.models package.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.

Exports
-------
ChestXrayClassifier : DenseNet-121 / EfficientNet-B4 multi-label classifier
LungSegmenter       : MONAI 2-D U-Net lung segmenter
CHESTXRAY_LABELS    : Ordered list of 14 NIH ChestX-ray14 pathology names
"""

from ml.models.classifier import CHESTXRAY_LABELS, ChestXrayClassifier
from ml.models.segmenter import LungSegmenter

__all__ = [
    "ChestXrayClassifier",
    "LungSegmenter",
    "CHESTXRAY_LABELS",
]
