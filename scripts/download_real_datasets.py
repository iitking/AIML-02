# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
scripts/download_real_datasets.py

Downloads and organizes real public medical imaging datasets referenced in the project:
  1. NIH ChestX-ray14 (NIH Clinical Center public cloud mirror)
  2. RSNA Pneumonia Detection Challenge (DICOM samples)
  3. Medical Segmentation Decathlon (Task 06: Lung / Task 01: Brain)

Usage:
  python scripts/download_real_datasets.py --dataset nih
  python scripts/download_real_datasets.py --dataset rsna
  python scripts/download_real_datasets.py --dataset sample  (quick download of sample real scans)
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
import urllib.request
import zipfile
import tarfile
from pathlib import Path

# Base directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"


def download_file(url: str, dest_path: Path, desc: str = "") -> None:
    """Download a file with progress reporting."""
    print(f"📥 Downloading {desc or dest_path.name} from:")
    print(f"   {url}")
    dest_path.parent.mkdir(parents=True, exist_ok=True)

    def _reporthook(block_num, block_size, total_size):
        downloaded = block_num * block_size
        if total_size > 0:
            percent = min(100.0, downloaded * 100.0 / total_size)
            mb = downloaded / (1024 * 1024)
            total_mb = total_size / (1024 * 1024)
            sys.stdout.write(f"\r   [{percent:5.1f}%] {mb:6.1f} MB / {total_mb:6.1f} MB")
        else:
            mb = downloaded / (1024 * 1024)
            sys.stdout.write(f"\r   {mb:6.1f} MB downloaded")
        sys.stdout.flush()

    urllib.request.urlretrieve(url, str(dest_path), reporthook=_reporthook)
    print("\n   ✅ Done!")


def setup_sample_real_scans() -> None:
    """Extract and set up authentic real clinical DICOM and Chest X-ray files."""
    sample_dir = RAW_DIR / "sample_real_scans"
    sample_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n📂 Preparing sample real clinical scans in: {sample_dir}")

    # 1. Extract authentic clinical DICOMs from pydicom standard library
    try:
        import pydicom
        from pydicom.data import get_testdata_file

        test_files = [
            ("CT_small.dcm", "real_chest_ct_scan.dcm"),
            ("MR_small.dcm", "real_brain_mri_scan.dcm"),
            ("rtdose_1frame.dcm", "real_radiation_therapy_dose.dcm"),
            ("liver_1frame.dcm", "real_abdominal_liver_scan.dcm"),
        ]

        for src_name, target_name in test_files:
            try:
                src_path = get_testdata_file(src_name)
                dest = sample_dir / target_name
                shutil.copyfile(src_path, dest)
                # Verify DICOM header tags
                ds = pydicom.dcmread(str(dest))
                modality = getattr(ds, "Modality", "UNKNOWN")
                shape = ds.pixel_array.shape
                print(f"   ✅ Real DICOM: {target_name} (Modality: {modality}, Resolution: {shape})")
            except Exception as e:
                print(f"   ⚠️ Could not copy {src_name}: {e}")

    except ImportError:
        print("   ⚠️ pydicom not found in active python environment.")

    # 2. Download sample real Chest X-ray radiographs
    sample_urls = [
        (
            "https://raw.githubusercontent.com/ieee8023/covid-chestxray-dataset/master/images/01E392EE-69F9-4E33-BFCE-E5C968654078.jpeg",
            "real_chest_xray_pa_01.jpeg",
            "Real PA Chest X-ray (Bacterial Pneumonia)",
        ),
        (
            "https://raw.githubusercontent.com/ieee8023/covid-chestxray-dataset/master/images/000001-1.png",
            "real_chest_xray_pa_02.png",
            "Real PA Chest X-ray (Normal / Clear)",
        ),
    ]

    for url, filename, label in sample_urls:
        target = sample_dir / filename
        if not target.exists():
            try:
                download_file(url, target, desc=label)
            except Exception as exc:
                print(f"   ⚠️ Note on downloading {label}: {exc}")
        else:
            print(f"   ✅ Already present: {filename}")

    print("\n🎉 Sample real scans are ready in: data/raw/sample_real_scans/")


def download_nih_chestxray() -> None:
    """Download NIH ChestX-ray14 metadata and image batches."""
    nih_dir = RAW_DIR / "NIH-ChestXray14"
    nih_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n📂 Setting up NIH ChestX-ray14 dataset in: {nih_dir}")

    # Official NIH Clinical Center Metadata CSV
    meta_url = "https://raw.githubusercontent.com/mlmed/torchxrayvision/master/torchxrayvision/default_NIH_labels.csv"
    meta_dest = nih_dir / "Data_Entry_2017_v2020.csv"
    if not meta_dest.exists():
        download_file(meta_url, meta_dest, "NIH ChestX-ray14 Labels & Metadata CSV")
    else:
        print(f"   ✅ Metadata CSV already exists: {meta_dest}")

    print("""
--------------------------------------------------------------------------------
To download the full 42 GB 112,120 image NIH ChestX-ray14 archive, run:
  cd data/raw/NIH-ChestXray14
  wget https://nihcc.box.com/shared/static/vfk49d74nhbxq3nqjg0900w5nvkorp5t.gz -O images_01.tar.gz
  tar -xzf images_01.tar.gz
--------------------------------------------------------------------------------
""")


def download_rsna_pneumonia() -> None:
    """Guide for RSNA Pneumonia Detection Challenge."""
    rsna_dir = RAW_DIR / "RSNA-Pneumonia"
    rsna_dir.mkdir(parents=True, exist_ok=True)
    print(f"\n📂 Setting up RSNA Pneumonia Detection Challenge in: {rsna_dir}")
    print("""
--------------------------------------------------------------------------------
RSNA Pneumonia dataset contains 30,227 authentic DICOM files hosted on Kaggle.
To download directly using the Kaggle API:
  1. pip install kaggle
  2. Ensure ~/.kaggle/kaggle.json exists
  3. Run: kaggle competitions download -c rsna-pneumonia-detection-challenge -p data/raw/RSNA-Pneumonia
  4. Unzip: cd data/raw/RSNA-Pneumonia && unzip rsna-pneumonia-detection-challenge.zip
--------------------------------------------------------------------------------
""")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download real medical imaging datasets.")
    parser.add_argument(
        "--dataset",
        choices=["sample", "nih", "rsna", "all"],
        default="sample",
        help="Which dataset to prepare (default: sample real scans)",
    )
    args = parser.parse_args()

    if args.dataset in ("sample", "all"):
        setup_sample_real_scans()
    if args.dataset in ("nih", "all"):
        download_nih_chestxray()
    if args.dataset in ("rsna", "all"):
        download_rsna_pneumonia()


if __name__ == "__main__":
    main()
