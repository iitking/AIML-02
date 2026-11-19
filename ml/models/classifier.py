"""
ml/models/classifier.py
=======================
DenseNet-121 / EfficientNet-B4 multi-label chest X-ray classifier.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.

Architecture
------------
* Default backbone : DenseNet-121 (torchvision, pretrained ImageNet)
  - Classifier head replaced with nn.Linear(1024, 14) + Sigmoid activation
* Alternative       : EfficientNet-B4 (timm library)

Labels follow the NIH ChestX-ray14 convention (14 pathologies).
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Literal, Optional

import torch
import torch.nn as nn
from torchvision import models

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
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

NUM_CLASSES: int = len(CHESTXRAY_LABELS)  # 14

BackboneType = Literal["densenet121", "efficientnet_b4"]


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------


class ChestXrayClassifier(nn.Module):
    """Multi-label chest X-ray classifier.

    Supports two backbone options:
        - ``densenet121`` : torchvision DenseNet-121 pretrained on ImageNet
        - ``efficientnet_b4`` : timm EfficientNet-B4 pretrained on ImageNet

    The final classification head is replaced with a linear layer followed
    by a sigmoid activation that produces independent probabilities for each
    of the 14 NIH ChestX-ray14 pathology classes.

    Parameters
    ----------
    backbone:
        Which encoder to use — ``"densenet121"`` (default) or
        ``"efficientnet_b4"``.
    num_classes:
        Number of output classes (default: 14).
    pretrained:
        Whether to initialise the backbone with ImageNet weights.
    dropout_rate:
        Dropout probability applied before the classification head.
    """

    def __init__(
        self,
        backbone: BackboneType = "densenet121",
        num_classes: int = NUM_CLASSES,
        pretrained: bool = True,
        dropout_rate: float = 0.0,
    ) -> None:
        super().__init__()

        self.backbone_name = backbone
        self.num_classes = num_classes

        if backbone == "densenet121":
            self._build_densenet121(pretrained, num_classes, dropout_rate)
        elif backbone == "efficientnet_b4":
            self._build_efficientnet_b4(pretrained, num_classes, dropout_rate)
        else:
            raise ValueError(
                f"Unknown backbone '{backbone}'. "
                f"Choose from 'densenet121' or 'efficientnet_b4'."
            )

    # ------------------------------------------------------------------
    # Private builders
    # ------------------------------------------------------------------

    def _build_densenet121(
        self, pretrained: bool, num_classes: int, dropout_rate: float
    ) -> None:
        """Construct the DenseNet-121 backbone and replace its head."""
        weights = models.DenseNet121_Weights.IMAGENET1K_V1 if pretrained else None
        base = models.densenet121(weights=weights)

        # DenseNet uses an `AdaptiveAvgPool2d + flatten` before the final
        # `classifier` linear layer.  We keep all features intact.
        self.features = base.features

        # Global average pooling
        self.global_pool = nn.AdaptiveAvgPool2d((1, 1))

        # Optional dropout for regularisation
        self.dropout = nn.Dropout(p=dropout_rate) if dropout_rate > 0 else nn.Identity()

        # Replacement classification head: 1024 → num_classes
        in_features = base.classifier.in_features  # 1024 for DenseNet-121
        self.classifier = nn.Linear(in_features, num_classes)

        # Sigmoid for independent per-class probabilities
        self.sigmoid = nn.Sigmoid()

    def _build_efficientnet_b4(
        self, pretrained: bool, num_classes: int, dropout_rate: float
    ) -> None:
        """Construct the EfficientNet-B4 backbone via *timm* and replace head."""
        try:
            import timm  # type: ignore
        except ImportError as exc:
            raise ImportError(
                "The 'timm' library is required for EfficientNet-B4. "
                "Install it with: pip install timm"
            ) from exc

        self._timm_model = timm.create_model(
            "efficientnet_b4",
            pretrained=pretrained,
            num_classes=0,  # Remove head; we add our own below
            global_pool="avg",
        )
        in_features = self._timm_model.num_features  # 1792 for EB4

        self.dropout = nn.Dropout(p=dropout_rate) if dropout_rate > 0 else nn.Identity()
        self.classifier = nn.Linear(in_features, num_classes)
        self.sigmoid = nn.Sigmoid()

        # Assign dummy attrs so forward() can branch uniformly
        self.features = None  # type: ignore[assignment]
        self.global_pool = None  # type: ignore[assignment]

    # ------------------------------------------------------------------
    # Forward pass
    # ------------------------------------------------------------------

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Run the forward pass.

        Parameters
        ----------
        x:
            Input image tensor of shape ``(B, 3, H, W)``.  For DenseNet-121
            the standard input size is 224×224; for EfficientNet-B4 it is
            380×380 (though 224 also works in practice).

        Returns
        -------
        torch.Tensor
            Sigmoid-activated predictions of shape ``(B, num_classes)``.
            Values lie in ``[0, 1]`` and represent the independent
            probability of each pathology being present.
        """
        if self.backbone_name == "densenet121":
            features = self.features(x)
            features = torch.relu(features, inplace=False)
            pooled = self.global_pool(features)
            pooled = torch.flatten(pooled, 1)
            pooled = self.dropout(pooled)
            logits = self.classifier(pooled)
        else:
            # EfficientNet-B4 (timm)
            features = self._timm_model(x)
            features = self.dropout(features)
            logits = self.classifier(features)

        return self.sigmoid(logits)

    # ------------------------------------------------------------------
    # Utility methods
    # ------------------------------------------------------------------

    def freeze_backbone(self) -> None:
        """Freeze all backbone weights (fine-tune head only)."""
        if self.backbone_name == "densenet121":
            for param in self.features.parameters():
                param.requires_grad = False
        else:
            for param in self._timm_model.parameters():
                param.requires_grad = False
        logger.info("Backbone frozen — only the classification head will be trained.")

    def unfreeze_backbone(self) -> None:
        """Unfreeze all backbone weights (full fine-tuning)."""
        if self.backbone_name == "densenet121":
            for param in self.features.parameters():
                param.requires_grad = True
        else:
            for param in self._timm_model.parameters():
                param.requires_grad = True
        logger.info("Backbone unfrozen — full fine-tuning enabled.")

    def get_trainable_params(self) -> int:
        """Return the count of trainable parameters."""
        return sum(p.numel() for p in self.parameters() if p.requires_grad)

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    @classmethod
    def load_weights(
        cls,
        weights_path: str | os.PathLike,
        backbone: BackboneType = "densenet121",
        num_classes: int = NUM_CLASSES,
        device: str = "cpu",
        strict: bool = True,
    ) -> "ChestXrayClassifier":
        """Load a saved checkpoint and return the ready-to-use model.

        The checkpoint should be a ``dict`` with at least the key
        ``"model_state_dict"``.  Plain ``state_dict`` tensors saved with
        ``torch.save(model.state_dict(), path)`` are also handled.

        Parameters
        ----------
        weights_path:
            Path to the ``.pth`` checkpoint file.
        backbone:
            Backbone architecture that was used when saving the checkpoint.
        num_classes:
            Number of output classes in the saved model.
        device:
            Device to map tensors onto (e.g. ``"cpu"``, ``"cuda"``).
        strict:
            Passed to ``load_state_dict``; set ``False`` to allow partial loading.

        Returns
        -------
        ChestXrayClassifier
            Model loaded with saved weights, in *eval* mode.
        """
        path = Path(weights_path)
        if not path.exists():
            raise FileNotFoundError(f"Checkpoint not found: {path}")

        model = cls(backbone=backbone, num_classes=num_classes, pretrained=False)

        checkpoint = torch.load(path, map_location=device)

        # Support both formats: raw state_dict or wrapped checkpoint dict
        if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
            state_dict = checkpoint["model_state_dict"]
        else:
            state_dict = checkpoint

        model.load_state_dict(state_dict, strict=strict)
        model.to(device)
        model.eval()

        logger.info(
            "Loaded ChestXrayClassifier (%s) from %s onto %s",
            backbone,
            path,
            device,
        )
        return model

    def save_checkpoint(
        self,
        output_path: str | os.PathLike,
        epoch: int = 0,
        optimizer_state: Optional[dict] = None,
        metrics: Optional[dict] = None,
    ) -> None:
        """Save a full training checkpoint.

        Parameters
        ----------
        output_path:
            Destination ``.pth`` file path.
        epoch:
            Current training epoch (stored in checkpoint).
        optimizer_state:
            Optional optimizer ``state_dict`` for resuming training.
        metrics:
            Optional dict of validation metrics to store alongside weights.
        """
        checkpoint: dict = {
            "epoch": epoch,
            "backbone": self.backbone_name,
            "num_classes": self.num_classes,
            "model_state_dict": self.state_dict(),
        }
        if optimizer_state is not None:
            checkpoint["optimizer_state_dict"] = optimizer_state
        if metrics is not None:
            checkpoint["metrics"] = metrics

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(checkpoint, path)
        logger.info("Checkpoint saved → %s (epoch %d)", path, epoch)

    def __repr__(self) -> str:
        return (
            f"ChestXrayClassifier("
            f"backbone={self.backbone_name!r}, "
            f"num_classes={self.num_classes}, "
            f"trainable_params={self.get_trainable_params():,})"
        )
