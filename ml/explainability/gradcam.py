"""
ml/explainability/gradcam.py
============================
Grad-CAM (Gradient-weighted Class Activation Mapping) for model explainability.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.
"""

from __future__ import annotations

import base64
import io
import logging
from typing import Optional

try:
    import cv2
except ImportError:
    cv2 = None  # type: ignore[assignment]
import numpy as np
import torch
import torch.nn as nn
from PIL import Image

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# GradCAM Implementation
# ---------------------------------------------------------------------------


class GradCAM:
    """Computes Grad-CAM heatmaps for PyTorch classification models.

    Uses `pytorch_grad_cam` under the hood if available, with a graceful
    native PyTorch fallback hook implementation.

    Parameters
    ----------
    model:
        PyTorch classification model in evaluation mode.
    target_layer_name:
        Dot-separated path to the target layer, e.g. ``"features.denseblock4"``.
    """

    def __init__(self, model: nn.Module, target_layer_name: str = "features.denseblock4") -> None:
        self.model = model
        self.target_layer_name = target_layer_name
        self.target_layer = self._get_target_layer(target_layer_name)

        self._use_external_cam = False
        try:
            from pytorch_grad_cam import GradCAM as _GradCAM
            from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

            self._GradCAM = _GradCAM
            self._ClassifierOutputTarget = ClassifierOutputTarget
            self._cam_backend = _GradCAM(model=self.model, target_layers=[self.target_layer])
            self._use_external_cam = True
        except ImportError:
            logger.info("pytorch_grad_cam not installed; using built-in GradCAM hook fallback.")
            self._use_external_cam = False
            self._activations: Optional[torch.Tensor] = None
            self._gradients: Optional[torch.Tensor] = None
            self._register_hooks()

    def _get_target_layer(self, layer_path: str) -> nn.Module:
        """Resolve a dot-separated layer string to the actual PyTorch submodule."""
        module = self.model
        for part in layer_path.split("."):
            if hasattr(module, part):
                module = getattr(module, part)
            elif isinstance(module, (nn.Sequential, nn.ModuleList)) and part.isdigit():
                module = module[int(part)]
            else:
                logger.warning("Target layer %s not directly found in %s; defaulting to last submodule", part, module)
                break
        return module

    def _register_hooks(self) -> None:
        def forward_hook(module, input, output):
            self._activations = output.detach()

        def backward_hook(module, grad_in, grad_out):
            self._gradients = grad_out[0].detach()

        self.target_layer.register_forward_hook(forward_hook)
        self.target_layer.register_full_backward_hook(backward_hook)

    def generate(
        self,
        input_tensor: torch.Tensor,
        class_idx: int | None = None,
    ) -> np.ndarray:
        """Generate a 2D heatmap normalized to [0, 1].

        Parameters
        ----------
        input_tensor:
            Tensor of shape (1, 3, H, W) or (B, 3, H, W).
        class_idx:
            Index of the target class. If None, the top predicted class is used.

        Returns
        -------
        np.ndarray
            2D heatmap array of shape (H, W) with float values in [0.0, 1.0].
        """
        self.model.eval()

        if self._use_external_cam:
            targets = [self._ClassifierOutputTarget(class_idx)] if class_idx is not None else None
            # pytorch_grad_cam produces (B, H, W)
            grayscale_cam = self._cam_backend(input_tensor=input_tensor, targets=targets)
            heatmap = grayscale_cam[0, :]
            return np.clip(heatmap, 0.0, 1.0)

        # Fallback pure-PyTorch implementation
        input_tensor = input_tensor.clone().requires_grad_(True)
        logits = self.model(input_tensor)

        if class_idx is None:
            class_idx = int(torch.argmax(logits, dim=1).item())

        score = logits[0, class_idx]
        self.model.zero_grad()
        score.backward(retain_graph=True)

        if self._gradients is None or self._activations is None:
            h, w = input_tensor.shape[2], input_tensor.shape[3]
            return np.zeros((h, w), dtype=np.float32)

        # Global average pool the gradients
        weights = torch.mean(self._gradients, dim=(2, 3), keepdim=True)  # (1, C, 1, 1)
        cam = torch.sum(weights * self._activations, dim=1, keepdim=True)  # (1, 1, H', W')
        cam = torch.relu(cam)  # Apply ReLU

        # Upsample to input tensor resolution
        cam = torch.nn.functional.interpolate(
            cam,
            size=(input_tensor.shape[2], input_tensor.shape[3]),
            mode="bilinear",
            align_corners=False,
        )
        cam_np = cam.squeeze().cpu().numpy()

        # Normalize to [0, 1]
        c_min, c_max = cam_np.min(), cam_np.max()
        if c_max - c_min > 1e-8:
            cam_np = (cam_np - c_min) / (c_max - c_min)
        else:
            cam_np = np.zeros_like(cam_np)

        return np.clip(cam_np, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Visualization & Serialization Helpers
# ---------------------------------------------------------------------------


def overlay_heatmap(
    image_np: np.ndarray,
    heatmap: np.ndarray,
    alpha: float = 0.4,
) -> Image.Image:
    """Overlays a jet colormap heatmap onto an RGB image.

    Parameters
    ----------
    image_np:
        Input RGB or grayscale image as uint8 (0-255) or float (0-1).
    heatmap:
        2D array of values in [0, 1].
    alpha:
        Blending factor for the heatmap overlay (0.0 to 1.0).

    Returns
    -------
    Image.Image
        Blended PIL image.
    """
    if image_np.dtype != np.uint8:
        if image_np.max() <= 1.0:
            image_np = (image_np * 255).astype(np.uint8)
        else:
            image_np = image_np.astype(np.uint8)

    if cv2 is not None:
        # Convert grayscale to RGB if 2D
        if image_np.ndim == 2:
            image_np = cv2.cvtColor(image_np, cv2.COLOR_GRAY2RGB)
        elif image_np.ndim == 3 and image_np.shape[2] == 1:
            image_np = cv2.cvtColor(image_np, cv2.COLOR_GRAY2RGB)

        h, w = image_np.shape[:2]
        # Resize heatmap to match image dimensions
        heatmap_resized = cv2.resize(heatmap, (w, h), interpolation=cv2.INTER_LINEAR)
        heatmap_uint8 = np.uint8(255 * np.clip(heatmap_resized, 0, 1))

        # Apply JET colormap (returns BGR)
        colored_heatmap_bgr = cv2.applyColorMap(heatmap_uint8, cv2.COLORMAP_JET)
        colored_heatmap_rgb = cv2.cvtColor(colored_heatmap_bgr, cv2.COLOR_BGR2RGB)

        # Blend using cv2.addWeighted
        overlay = cv2.addWeighted(colored_heatmap_rgb, alpha, image_np, 1.0 - alpha, 0)
        return Image.fromarray(overlay)

    # Pure NumPy + PIL fallback (when OpenCV is not installed)
    if image_np.ndim == 2:
        image_rgb = np.stack([image_np, image_np, image_np], axis=-1)
    elif image_np.ndim == 3 and image_np.shape[2] == 1:
        image_rgb = np.repeat(image_np, 3, axis=-1)
    else:
        image_rgb = image_np

    h, w = image_rgb.shape[:2]
    heat_pil = Image.fromarray((np.clip(heatmap, 0, 1) * 255).astype(np.uint8)).resize(
        (w, h), Image.Resampling.BILINEAR
    )
    heat_norm = np.array(heat_pil, dtype=np.float32) / 255.0

    # Jet colormap formula in numpy
    r = np.clip(1.5 - np.abs(4 * heat_norm - 3), 0, 1)
    g = np.clip(1.5 - np.abs(4 * heat_norm - 2), 0, 1)
    b = np.clip(1.5 - np.abs(4 * heat_norm - 1), 0, 1)
    jet_rgb = np.stack([r, g, b], axis=-1) * 255.0

    blended = (1.0 - alpha) * image_rgb.astype(np.float32) + alpha * jet_rgb
    blended = np.clip(blended, 0, 255).astype(np.uint8)
    return Image.fromarray(blended)


def encode_to_base64(img: Image.Image) -> str:
    """Converts a PIL Image to a PNG base64-encoded string."""
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    img_bytes = buffered.getvalue()
    return base64.b64encode(img_bytes).decode("utf-8")
