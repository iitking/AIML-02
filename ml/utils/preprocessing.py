"""
ml/utils/preprocessing.py
=========================
Image preprocessing utilities for classification and segmentation models.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image

logger = logging.getLogger(__name__)

# Standard ImageNet statistics used by torchvision backbones
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def numpy_to_pil(arr: np.ndarray) -> Image.Image:
    """Convert a numpy array to a PIL Image, handling grayscale and float inputs.

    Parameters
    ----------
    arr:
        Numpy array (H, W), (H, W, 1), or (H, W, 3).
    """
    if arr.dtype != np.uint8:
        if arr.max() <= 1.0:
            arr = (arr * 255.0).clip(0, 255).astype(np.uint8)
        else:
            arr = arr.clip(0, 255).astype(np.uint8)

    if arr.ndim == 3 and arr.shape[2] == 1:
        arr = arr.squeeze(-1)

    return Image.fromarray(arr)


def resize_image(arr: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    """Resize an image numpy array using OpenCV bilinear interpolation.

    Parameters
    ----------
    arr:
        Image array of shape (H, W) or (H, W, C).
    size:
        Target (width, height) tuple.
    """
    return cv2.resize(arr, size, interpolation=cv2.INTER_LINEAR)


def preprocess_for_classifier(
    image_np: np.ndarray,
    target_size: int = 224,
) -> torch.Tensor:
    """Preprocess a raw image array for the ChestXrayClassifier.

    Steps:
      1. Cast to uint8 / convert grayscale to 3-channel RGB.
      2. Resize to (target_size, target_size).
      3. Scale to [0.0, 1.0] and convert to PyTorch Tensor of shape (1, 3, H, W).
      4. Normalize using ImageNet mean and std.

    Parameters
    ----------
    image_np:
        Numpy array representing a 2D chest X-ray.
    target_size:
        Spatial dimension (default 224).

    Returns
    -------
    torch.Tensor
        Batch tensor of shape (1, 3, target_size, target_size).
    """
    if image_np.dtype != np.uint8:
        if image_np.max() <= 1.0:
            image_np = (image_np * 255.0).clip(0, 255).astype(np.uint8)
        else:
            image_np = image_np.clip(0, 255).astype(np.uint8)

    if image_np.ndim == 2:
        img_rgb = cv2.cvtColor(image_np, cv2.COLOR_GRAY2RGB)
    elif image_np.ndim == 3 and image_np.shape[2] == 1:
        img_rgb = cv2.cvtColor(image_np, cv2.COLOR_GRAY2RGB)
    elif image_np.ndim == 3 and image_np.shape[2] == 3:
        img_rgb = image_np
    else:
        raise ValueError(f"Unsupported image shape for classifier: {image_np.shape}")

    resized = resize_image(img_rgb, (target_size, target_size))
    arr_float = resized.astype(np.float32) / 255.0

    # Normalize (H, W, C)
    mean = np.array(IMAGENET_MEAN, dtype=np.float32)
    std = np.array(IMAGENET_STD, dtype=np.float32)
    norm = (arr_float - mean) / std

    # Convert to (1, C, H, W) tensor
    tensor = torch.from_numpy(norm).permute(2, 0, 1).unsqueeze(0).float()
    return tensor


def preprocess_for_segmenter(
    image_np: np.ndarray,
    target_size: int = 512,
) -> torch.Tensor:
    """Preprocess a raw image array for the LungSegmenter (MONAI UNet).

    Steps:
      1. Convert to 2D grayscale float32.
      2. Resize to (target_size, target_size).
      3. Normalize per-image (mean=0, std=1, or min-max).
      4. Convert to PyTorch Tensor of shape (1, 1, H, W).

    Parameters
    ----------
    image_np:
        Numpy array representing chest X-ray.
    target_size:
        Spatial dimension (default 512).

    Returns
    -------
    torch.Tensor
        Batch tensor of shape (1, 1, target_size, target_size).
    """
    if image_np.ndim == 3 and image_np.shape[2] == 3:
        img_gray = cv2.cvtColor(image_np, cv2.COLOR_RGB2GRAY)
    elif image_np.ndim == 3 and image_np.shape[2] == 1:
        img_gray = image_np.squeeze(-1)
    else:
        img_gray = image_np

    resized = resize_image(img_gray, (target_size, target_size)).astype(np.float32)

    # Intensity normalization (per-image z-score or min-max)
    mean = np.mean(resized)
    std = np.std(resized)
    if std > 1e-6:
        normalized = (resized - mean) / std
    else:
        normalized = resized - mean

    tensor = torch.from_numpy(normalized).unsqueeze(0).unsqueeze(0).float()
    return tensor


# ---------------------------------------------------------------------------
# CLI Pipeline entry point (DVC preprocess stage)
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocess raw datasets for ML pipeline.")
    parser.add_argument("--input", default="data/raw", help="Input raw directory.")
    parser.add_argument("--output", default="data/processed", help="Output processed directory.")
    args = parser.parse_args()

    input_dir = Path(args.input)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "images").mkdir(parents=True, exist_ok=True)

    logger.info("Preprocessing data from %s -> %s", input_dir, output_dir)
    # Check if raw files exist to convert
    files = list(input_dir.glob("*.*"))
    logger.info("Found %d raw files to process.", len(files))

    for f in files:
        if f.suffix.lower() in [".png", ".jpg", ".jpeg"]:
            img = cv2.imread(str(f))
            if img is not None:
                resized = cv2.resize(img, (1024, 1024))
                cv2.imwrite(str(output_dir / "images" / f.name), resized)

    logger.info("Data preprocessing completed.")


if __name__ == "__main__":
    main()
