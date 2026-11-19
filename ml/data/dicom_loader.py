"""
ml/data/dicom_loader.py
=======================
Utilities for loading DICOM files with pydicom.

Features
--------
* Applies VOI LUT (window/level look-up table) when present.
* Handles both single-frame and multi-frame (enhanced) DICOMs.
* Normalises pixel values to [0, 1] float32.
* Returns the pixel array **and** a metadata dictionary.

FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL DIAGNOSIS.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pydicom
from pydicom.pixel_data_handlers.util import apply_voi_lut

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def load_dicom(
    path: str | Path,
    normalise: bool = True,
    force: bool = False,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Load a DICOM file and return pixel data plus metadata.

    Parameters
    ----------
    path:
        Filesystem path to the ``.dcm`` file.
    normalise:
        If *True* (default), pixel values are linearly scaled to [0, 1] as
        ``float32``.  If *False*, the raw rescaled integers are returned.
    force:
        Passed directly to :func:`pydicom.dcmread`; set *True* to read files
        that lack the DICOM preamble.

    Returns
    -------
    pixels : np.ndarray
        Shape ``(H, W)`` for single-frame or ``(F, H, W)`` for multi-frame.
    metadata : dict[str, Any]
        Flat dictionary of human-readable DICOM tag values (strings, ints,
        floats).  Pixel-data tags are excluded.

    Raises
    ------
    FileNotFoundError
        If *path* does not exist.
    pydicom.errors.InvalidDicomError
        If the file cannot be parsed as DICOM.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"DICOM file not found: {path}")

    logger.debug("Reading DICOM: %s", path)
    ds = pydicom.dcmread(str(path), force=force)

    pixels = _extract_pixels(ds)
    if normalise:
        pixels = _normalise(pixels)

    metadata = _extract_metadata(ds)
    metadata["source_path"] = str(path)
    return pixels, metadata


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _extract_pixels(ds: pydicom.Dataset) -> np.ndarray:
    """Return a float32 pixel array with VOI LUT applied (if available)."""
    # get_pixel_array() handles compressed transfer syntaxes automatically.
    arr: np.ndarray = ds.pixel_array.astype(np.float32)

    # Apply VOI LUT (window/level) if present — improves soft-tissue contrast.
    if hasattr(ds, "WindowCenter") or hasattr(ds, "VOILUTSequence"):
        try:
            arr = apply_voi_lut(arr, ds).astype(np.float32)
        except Exception as exc:  # pragma: no cover
            logger.warning("apply_voi_lut failed (%s); using raw pixels.", exc)

    # Photometric interpretation: invert MONOCHROME1 so bright = high intensity.
    photometric = getattr(ds, "PhotometricInterpretation", "MONOCHROME2")
    if photometric == "MONOCHROME1":
        arr = arr.max() - arr

    # Handle multi-frame: shape (F, H, W) or (F, H, W, C)
    if arr.ndim == 4:
        # e.g. colour multi-frame — convert to greyscale.
        arr = arr.mean(axis=-1)  # (F, H, W)

    return arr


def _normalise(arr: np.ndarray) -> np.ndarray:
    """Linearly map pixel values to [0, 1] float32, per-frame safe."""
    lo, hi = float(arr.min()), float(arr.max())
    if hi - lo < 1e-6:
        logger.warning("Pixel range is essentially zero; returning zeros.")
        return np.zeros_like(arr, dtype=np.float32)
    return ((arr - lo) / (hi - lo)).astype(np.float32)


# Tags to skip when building the metadata dict (binary / pixel data).
_SKIP_TAGS: frozenset[str] = frozenset(
    {
        "PixelData",
        "FloatPixelData",
        "DoubleFloatPixelData",
        "OverlayData",
        "SpectroscopyData",
    }
)


def _extract_metadata(ds: pydicom.Dataset) -> dict[str, Any]:
    """Return a flat dict of readable DICOM tag values."""
    meta: dict[str, Any] = {}
    for elem in ds:
        keyword = elem.keyword
        if not keyword or keyword in _SKIP_TAGS:
            continue
        try:
            value = elem.value
            # Convert pydicom types to plain Python types for JSON-serializability.
            if hasattr(value, "__iter__") and not isinstance(value, (str, bytes)):
                value = list(value)
            elif isinstance(value, bytes):
                value = value.hex()
            meta[keyword] = value
        except Exception:  # pragma: no cover
            pass
    return meta


# ---------------------------------------------------------------------------
# Convenience: load a folder of DICOMs as a 3-D volume (sorted by z-position)
# ---------------------------------------------------------------------------

def load_dicom_series(
    folder: str | Path,
    normalise: bool = True,
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Load a directory of DICOM slices and stack them into a volume.

    Slices are sorted by ``ImagePositionPatient[2]`` (z-position).  Falls
    back to filename-order sorting when that tag is absent.

    Parameters
    ----------
    folder : str | Path
        Directory containing ``.dcm`` files.
    normalise : bool
        Whether to normalise the final 3-D volume to [0, 1].

    Returns
    -------
    volume : np.ndarray
        Shape ``(D, H, W)`` float32 volume.
    metadatas : list[dict[str, Any]]
        One metadata dict per slice, in z-order.
    """
    folder = Path(folder)
    dcm_paths = sorted(folder.glob("*.dcm"))
    if not dcm_paths:
        raise FileNotFoundError(f"No .dcm files found in: {folder}")

    slices_meta: list[tuple[float, np.ndarray, dict[str, Any]]] = []
    for p in dcm_paths:
        pixels, meta = load_dicom(p, normalise=False)
        z_pos = _get_z_position(meta, p)
        slices_meta.append((z_pos, pixels, meta))

    slices_meta.sort(key=lambda t: t[0])

    volume = np.stack([s[1] for s in slices_meta], axis=0)  # (D, H, W)
    metadatas = [s[2] for s in slices_meta]

    if normalise:
        volume = _normalise(volume)
    return volume, metadatas


def _get_z_position(meta: dict[str, Any], path: Path) -> float:
    """Extract z-position from metadata or fall back to filename order."""
    pos = meta.get("ImagePositionPatient")
    if pos and len(pos) >= 3:
        try:
            return float(pos[2])
        except (TypeError, ValueError):
            pass
    # Fallback: use the numeric stem of the filename.
    try:
        return float("".join(filter(str.isdigit, path.stem)) or "0")
    except ValueError:
        return 0.0
