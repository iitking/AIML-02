"""
ml/models/segmenter.py
======================
2D U-Net lung segmenter built on the MONAI deep-learning framework.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.
This software is intended solely for research and educational purposes.
It has NOT been validated, cleared, or approved for clinical diagnosis,
treatment decisions, or any other clinical application.

Architecture
------------
* Base network  : ``monai.networks.nets.UNet``
* Input         : (B, 1, H, W) — single-channel (grayscale) chest X-ray patch
* Output        : (B, 2, H, W) — two-class logits (background + lung)
  Softmax along dim=1 gives per-pixel class probabilities.

Usage
-----
>>> model = LungSegmenter()
>>> logits = model(x)           # x: (B, 1, 512, 512)
>>> probs  = torch.softmax(logits, dim=1)   # (B, 2, 512, 512)
>>> mask   = probs.argmax(dim=1)            # (B, 512, 512)  binary lung mask
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

import torch
import torch.nn as nn

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _require_monai() -> None:
    """Raise an informative error when MONAI is not installed."""
    try:
        import monai  # noqa: F401
    except ImportError as exc:
        raise ImportError(
            "The 'monai' library is required for LungSegmenter. "
            "Install it with: pip install monai"
        ) from exc


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------


class LungSegmenter(nn.Module):
    """2D U-Net for binary lung segmentation.

    Uses ``monai.networks.nets.UNet`` as the backbone.  The architecture is
    a symmetric encoder-decoder with skip connections.  The default
    configuration mirrors the original U-Net paper but adapted for 2D data.

    Parameters
    ----------
    spatial_dims:
        Dimensionality of the input (2 for 2-D images).
    in_channels:
        Number of input channels (1 for grayscale X-rays).
    out_channels:
        Number of output classes (2: background and lung).
    channels:
        Feature-map sizes at each level of the encoder.  The decoder
        mirrors this list in reverse.
    strides:
        Downsampling stride at each encoder level.  ``len(strides)``
        must be ``len(channels) - 1``.
    num_res_units:
        Number of residual units in each encoder/decoder block.
    act:
        Activation function identifier (MONAI string aliases are accepted).
    norm:
        Normalisation layer identifier.
    dropout:
        Dropout probability applied inside residual units.

    Notes
    -----
    The model outputs *raw logits*.  Apply ``torch.softmax(..., dim=1)``
    before thresholding, or use ``nn.CrossEntropyLoss`` directly with logits.
    """

    def __init__(
        self,
        spatial_dims: int = 2,
        in_channels: int = 1,
        out_channels: int = 2,
        channels: tuple[int, ...] = (16, 32, 64, 128, 256),
        strides: tuple[int, ...] = (2, 2, 2, 2),
        num_res_units: int = 2,
        act: str = "PRELU",
        norm: str = "INSTANCE",
        dropout: float = 0.0,
    ) -> None:
        super().__init__()

        _require_monai()
        from monai.networks.nets import UNet  # type: ignore

        self.spatial_dims = spatial_dims
        self.in_channels = in_channels
        self.out_channels = out_channels

        self.unet = UNet(
            spatial_dims=spatial_dims,
            in_channels=in_channels,
            out_channels=out_channels,
            channels=channels,
            strides=strides,
            num_res_units=num_res_units,
            act=act,
            norm=norm,
            dropout=dropout,
        )

        # Weight initialisation: Kaiming uniform for conv layers
        self._init_weights()

    # ------------------------------------------------------------------
    # Weight initialisation
    # ------------------------------------------------------------------

    def _init_weights(self) -> None:
        """Apply Kaiming uniform init to all Conv layers."""
        for m in self.unet.modules():
            if isinstance(m, (nn.Conv2d, nn.ConvTranspose2d)):
                nn.init.kaiming_uniform_(m.weight, nonlinearity="leaky_relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    # ------------------------------------------------------------------
    # Forward pass
    # ------------------------------------------------------------------

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Compute segmentation logits.

        Parameters
        ----------
        x:
            Input tensor of shape ``(B, 1, H, W)``.  Typical size is
            512×512 (or 256×256 for faster experimentation).

        Returns
        -------
        torch.Tensor
            Logit tensor of shape ``(B, 2, H, W)``.
            * Channel 0 → background probability (after softmax)
            * Channel 1 → lung mask probability (after softmax)
        """
        return self.unet(x)

    # ------------------------------------------------------------------
    # Convenience inference helper
    # ------------------------------------------------------------------

    @torch.no_grad()
    def predict_mask(self, x: torch.Tensor) -> torch.Tensor:
        """Run inference and return a binary mask tensor.

        Parameters
        ----------
        x:
            Input tensor of shape ``(B, 1, H, W)``.

        Returns
        -------
        torch.Tensor
            Long tensor of shape ``(B, H, W)`` with values in ``{0, 1}``.
        """
        self.eval()
        logits = self.forward(x)
        probs = torch.softmax(logits, dim=1)
        mask = probs.argmax(dim=1)
        return mask

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    @classmethod
    def load_weights(
        cls,
        weights_path: str | os.PathLike,
        device: str = "cpu",
        strict: bool = True,
        **model_kwargs,
    ) -> "LungSegmenter":
        """Instantiate the model and load a saved checkpoint.

        Parameters
        ----------
        weights_path:
            Path to the ``.pth`` checkpoint file created by
            ``save_checkpoint()``.
        device:
            Target device (e.g. ``"cpu"``, ``"cuda"``).
        strict:
            Passed to ``load_state_dict``.  Set ``False`` for partial loading.
        **model_kwargs:
            Any keyword arguments forwarded to ``LungSegmenter.__init__``
            (e.g. ``channels``, ``strides``).  Defaults match the standard
            configuration saved during training.

        Returns
        -------
        LungSegmenter
            Model with loaded weights in *eval* mode.
        """
        path = Path(weights_path)
        if not path.exists():
            raise FileNotFoundError(f"Checkpoint not found: {path}")

        checkpoint = torch.load(path, map_location=device)

        # Reconstruct model kwargs from checkpoint when possible
        if isinstance(checkpoint, dict):
            arch_cfg = checkpoint.get("arch_cfg", {})
            arch_cfg.update(model_kwargs)  # caller overrides stored config
            state_dict = checkpoint.get("model_state_dict", checkpoint)
        else:
            arch_cfg = model_kwargs
            state_dict = checkpoint

        model = cls(**arch_cfg)
        model.load_state_dict(state_dict, strict=strict)
        model.to(device)
        model.eval()

        logger.info("Loaded LungSegmenter from %s onto %s", path, device)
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
            Destination ``.pth`` file.
        epoch:
            Current training epoch.
        optimizer_state:
            Optional optimizer state dict.
        metrics:
            Optional metrics dict (e.g. ``{"dice": 0.92}``).
        """
        # Store architecture config so ``load_weights`` can reconstruct
        arch_cfg = {
            "spatial_dims": self.spatial_dims,
            "in_channels": self.in_channels,
            "out_channels": self.out_channels,
        }

        checkpoint: dict = {
            "epoch": epoch,
            "arch_cfg": arch_cfg,
            "model_state_dict": self.state_dict(),
        }
        if optimizer_state is not None:
            checkpoint["optimizer_state_dict"] = optimizer_state
        if metrics is not None:
            checkpoint["metrics"] = metrics

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(checkpoint, path)
        logger.info("LungSegmenter checkpoint saved → %s (epoch %d)", path, epoch)

    def num_parameters(self) -> int:
        """Return total number of model parameters."""
        return sum(p.numel() for p in self.parameters())

    def __repr__(self) -> str:
        return (
            f"LungSegmenter("
            f"in={self.in_channels}, out={self.out_channels}, "
            f"params={self.num_parameters():,})"
        )
