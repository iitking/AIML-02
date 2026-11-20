"""
ml.explainability
=================
Explainability tools including Grad-CAM and heatmap overlay utilities.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
"""

from ml.explainability.gradcam import GradCAM, encode_to_base64, overlay_heatmap

__all__ = ["GradCAM", "overlay_heatmap", "encode_to_base64"]
