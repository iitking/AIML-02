"""
ml/inference/pipeline.py
========================
End-to-end inference pipeline for chest X-ray classification, Grad-CAM,
and lung segmentation.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import torch
from PIL import Image

from ml.explainability.gradcam import GradCAM, encode_to_base64, overlay_heatmap
from ml.models.classifier import CHESTXRAY_LABELS, ChestXrayClassifier
from ml.models.segmenter import LungSegmenter
from ml.utils.preprocessing import (
    preprocess_for_classifier,
    preprocess_for_segmenter,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data Transfer Object
# ---------------------------------------------------------------------------


@dataclass
class InferenceResult:
    """Encapsulates the multimodal output of the diagnosis pipeline."""

    predictions: dict[str, float]
    heatmap_png_b64: str
    mask_png_b64: str
    inference_time_ms: float
    model_version: str = "densenet121-unet-v1.0"


# ---------------------------------------------------------------------------
# Inference Pipeline
# ---------------------------------------------------------------------------


class InferencePipeline:
    """Unified inference engine integrating classification, CAM explanation,
    and semantic lung segmentation.

    Parameters
    ----------
    classifier_weights:
        Path to trained `.pth` checkpoint for ChestXrayClassifier.
    segmenter_weights:
        Path to trained `.pth` checkpoint for LungSegmenter.
    device:
        Desired execution device ('cpu', 'cuda', 'mps').
    gradcam_layer:
        Submodule name in classifier backbone to compute activations from.
    """

    def __init__(
        self,
        classifier_weights: Optional[str] = None,
        segmenter_weights: Optional[str] = None,
        device: str = "cpu",
        gradcam_layer: str = "features.denseblock4",
    ) -> None:
        self.device = self._resolve_device(device)
        self.classifier_weights = classifier_weights
        self.segmenter_weights = segmenter_weights
        self.gradcam_layer = gradcam_layer

        self.classifier: Optional[ChestXrayClassifier] = None
        self.segmenter: Optional[LungSegmenter] = None
        self.cam_engine: Optional[GradCAM] = None

        self._load_models()

    def _resolve_device(self, requested_device: str) -> torch.device:
        if requested_device == "cuda" and torch.cuda.is_available():
            return torch.device("cuda")
        elif requested_device == "mps" and torch.backends.mps.is_available():
            return torch.device("mps")
        return torch.device("cpu")

    def _load_models(self) -> None:
        """Instantiate and load weights for classifier and segmenter."""
        logger.info("Initializing models on device: %s", self.device)

        # 1. Classifier
        if self.classifier_weights and Path(self.classifier_weights).exists():
            logger.info("Loading classifier weights from %s", self.classifier_weights)
            self.classifier = ChestXrayClassifier.load_weights(
                self.classifier_weights,
                device=str(self.device),
            )
        else:
            logger.warning(
                "Classifier weights path '%s' not found. Instantiating initialized DenseNet-121.",
                self.classifier_weights,
            )
            self.classifier = ChestXrayClassifier(pretrained=True).to(self.device)
            self.classifier.eval()

        # 2. GradCAM
        self.cam_engine = GradCAM(self.classifier, target_layer_name=self.gradcam_layer)

        # 3. Segmenter
        if self.segmenter_weights and Path(self.segmenter_weights).exists():
            logger.info("Loading segmenter weights from %s", self.segmenter_weights)
            self.segmenter = LungSegmenter.load_weights(
                self.segmenter_weights,
                device=str(self.device),
            )
        else:
            logger.warning(
                "Segmenter weights path '%s' not found. Instantiating initialized UNet.",
                self.segmenter_weights,
            )
            self.segmenter = LungSegmenter().to(self.device)
            self.segmenter.eval()

    def preprocess(self, image_np: np.ndarray) -> torch.Tensor:
        """Preprocess input array into classifier tensor."""
        tensor = preprocess_for_classifier(image_np, target_size=224)
        return tensor.to(self.device)

    def _predictions_to_dict(self, probs: torch.Tensor) -> dict[str, float]:
        """Convert probability tensor (1, 14) to dictionary with label names."""
        probs_np = probs.detach().cpu().squeeze().numpy()
        return {
            label: float(probs_np[idx])
            for idx, label in enumerate(CHESTXRAY_LABELS)
        }

    def run(self, image_np: np.ndarray) -> InferenceResult:
        """Executes full diagnostic analysis pipeline on a raw 2D image.

        Parameters
        ----------
        image_np:
            Input grayscale or RGB image array.

        Returns
        -------
        InferenceResult
            Object holding label scores, base64 overlays, and latency.
        """
        start_time = time.perf_counter()

        # Step 1: Classification & Probabilities
        input_cls = self.preprocess(image_np)
        with torch.no_grad():
            probs = self.classifier(input_cls)
        predictions = self._predictions_to_dict(probs)

        # Step 2: Grad-CAM for highest-confidence pathology
        top_class_idx = int(torch.argmax(probs, dim=1).item())
        heatmap = self.cam_engine.generate(input_cls, class_idx=top_class_idx)
        overlay_pil = overlay_heatmap(image_np, heatmap, alpha=0.4)
        heatmap_b64 = encode_to_base64(overlay_pil)

        # Step 3: Lung Segmentation
        input_seg = preprocess_for_segmenter(image_np, target_size=512).to(self.device)
        with torch.no_grad():
            seg_logits = self.segmenter(input_seg)
            seg_probs = torch.softmax(seg_logits, dim=1)
            lung_mask_np = (seg_probs[0, 1].cpu().numpy() > 0.5).astype(np.uint8) * 255

        mask_pil = Image.fromarray(lung_mask_np, mode="L")
        mask_b64 = encode_to_base64(mask_pil)

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0

        return InferenceResult(
            predictions=predictions,
            heatmap_png_b64=heatmap_b64,
            mask_png_b64=mask_b64,
            inference_time_ms=round(elapsed_ms, 2),
            model_version="densenet121-unet-v1.0",
        )
