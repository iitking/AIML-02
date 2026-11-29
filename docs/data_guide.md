# Data Guide — Datasets and Pipeline Setup

> **FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.**
> All datasets are subject to their own licence agreements and use restrictions.
> Read each dataset's licence before downloading.

---

## Table of Contents

1. [Supported Datasets](#1-supported-datasets)
2. [NIH ChestX-ray14](#2-nih-chestx-ray14)
3. [CheXpert](#3-chexpert)
4. [RSNA Pneumonia Detection Challenge](#4-rsna-pneumonia-detection-challenge)
5. [MIMIC-CXR](#5-mimic-cxr)
6. [Medical Segmentation Decathlon](#6-medical-segmentation-decathlon)
7. [Expected Directory Structure](#7-expected-directory-structure)
8. [DVC Setup and Pipeline](#8-dvc-setup-and-pipeline)
9. [Running the Full Pipeline](#9-running-the-full-pipeline)
10. [Data Format Reference](#10-data-format-reference)

---

## 1. Supported Datasets

| Dataset | Images | Labels | Format | Licence |
|---|---|---|---|---|
| NIH ChestX-ray14 | 112,120 | 14 pathology classes | PNG | Public domain (US Gov) |
| CheXpert | 224,316 | 14 classes (uncertainty labels) | JPEG | Stanford research use |
| RSNA Pneumonia | 30,227 | Pneumonia / No finding | DICOM | Kaggle competition |
| MIMIC-CXR | 227,827 | Radiologist reports + labels | DICOM / JPEG | PhysioNet credentialed |
| Medical Seg. Decathlon | varies | 10 segmentation tasks | NIfTI | CC BY-SA 4.0 |

> **IMPORTANT**: Medical datasets contain sensitive health information even when de-identified.
> Follow your institution's data governance policies.

---

## 2. NIH ChestX-ray14

### 2.1 About

112,120 frontal chest X-rays from 30,805 unique patients, labelled with 14 thoracic pathologies using NLP extraction from radiology reports. Labels are **not** radiologist-verified ground truth.

**Reference**: Wang et al. (2017) — "ChestX-ray8: Hospital-scale Chest X-ray Database and Benchmarks"

### 2.2 Download Steps

```bash
# Create the target directory
mkdir -p data/raw/nih_chestxray

# Download all 12 image archives (~42 GB total) from NIH Box
cd data/raw/nih_chestxray
for i in $(seq -w 1 12); do
    wget -c "https://nihcc.box.com/shared/static/vfk49d74nhbxq3nqjg0900w5nvkorp5t.gz" \
         -O "images_${i}.tar.gz"
done

# Download metadata CSV
wget "https://nihcc.box.com/shared/static/i28rlmbvmfjbl8p2n3ril0pptcmcu9d1.csv" \
     -O "Data_Entry_2017.csv"

# Extract all archives
for f in images_*.tar.gz; do
    echo "Extracting $f ..."
    tar -xzf "$f"
done

# Verify MD5 checksums (file provided by NIH)
wget "https://nihcc.box.com/shared/static/r7tjljc3kfhxk0jxuqm9iyhy4z92j7n1.txt" \
     -O md5sums.txt
md5sum -c md5sums.txt 2>&1 | grep -v "OK"   # empty output = all good
```

### 2.3 Label Mapping

| Column | Pathologies |
|---|---|
| `Finding Labels` | Atelectasis, Cardiomegaly, Consolidation, Edema, Effusion, Emphysema, Fibrosis, Hernia, Infiltration, Mass, Nodule, Pleural Thickening, Pneumonia, Pneumothorax |

Multi-label: each image may have multiple pipe-separated labels (e.g., `Atelectasis|Effusion`).

---

## 3. CheXpert

### 3.1 About

224,316 chest X-rays (frontal + lateral) from Stanford Hospital. Features **uncertainty labels** (`1 = positive`, `0 = negative`, `-1 = uncertain`) for 14 pathologies.

**Reference**: Irvin et al. (2019) — "CheXpert: A Large Chest Radiograph Dataset with Uncertainty Labels"

### 3.2 Download Steps

1. Register at [stanfordmlgroup.github.io/competitions/chexpert](https://stanfordmlgroup.github.io/competitions/chexpert/) with an institutional email.
2. You will receive a download link by email (downsampled: ~11 GB; full: ~439 GB).

```bash
mkdir -p data/raw/chexpert
cd data/raw/chexpert

# Replace <URL> with the link from your registration email
wget -c "<URL>" -O chexpert-v1.0-small.zip

unzip chexpert-v1.0-small.zip
# Produces: CheXpert-v1.0-small/train.csv, CheXpert-v1.0-small/valid.csv
#           CheXpert-v1.0-small/train/ (images)
```

### 3.3 Uncertainty Handling

For training the classifier we use the **U-Zeros** strategy (treat `-1` as `0`) as a baseline. The dataset class in `ml/data/chexpert_dataset.py` accepts a `uncertainty_policy` argument:

```python
dataset = CheXpertDataset(
    csv_path="data/raw/chexpert/CheXpert-v1.0-small/train.csv",
    uncertainty_policy="zeros"  # or "ones" or "ignore"
)
```

---

## 4. RSNA Pneumonia Detection Challenge

### 4.1 About

30,227 chest X-ray images in DICOM format with bounding-box annotations for pneumonia. Part of the RSNA 2018 Kaggle competition.

### 4.2 Download via Kaggle CLI

```bash
# Install kaggle CLI
pip install kaggle

# Place your API token at ~/.kaggle/kaggle.json (from kaggle.com/settings)
chmod 600 ~/.kaggle/kaggle.json

# Download the competition data (~10 GB)
mkdir -p data/raw/rsna_pneumonia
cd data/raw/rsna_pneumonia
kaggle competitions download -c rsna-pneumonia-detection-challenge

# Unzip
unzip rsna-pneumonia-detection-challenge.zip
```

The download includes:
- `stage_2_train_images/` — DICOM files
- `stage_2_train_labels.csv` — bounding box annotations
- `stage_2_detailed_class_info.csv` — class labels

---

## 5. MIMIC-CXR

### 5.1 About

227,827 chest radiographs with associated radiology reports from Beth Israel Deaconess Medical Center. Requires **credentialed PhysioNet access**.

### 5.2 Access Steps

1. Create a PhysioNet account at [physionet.org](https://physionet.org).
2. Complete the **CITI "Data or Specimens Only Research"** training course.
3. Submit a data use request on the [MIMIC-CXR dataset page](https://physionet.org/content/mimic-cxr/).
4. Once approved:

```bash
# Install wget with credentials
wget -r -N -c -np \
    --user <physionet-username> --ask-password \
    https://physionet.org/files/mimic-cxr/2.0.0/ \
    -P data/raw/mimic_cxr
```

> Access to MIMIC-CXR constitutes agreement to the PhysioNet Credentialed Health Data License.
> Do NOT redistribute this data.

---

## 6. Medical Segmentation Decathlon

### 6.1 About

10 segmentation tasks across different organs and modalities (CT, MRI). Subset relevant to this project: **Task06_Lung** (CT lung tumour segmentation).

### 6.2 Download

```bash
mkdir -p data/raw/decathlon
cd data/raw/decathlon

# Download Task06_Lung (~1 GB)
wget "https://drive.google.com/uc?id=1I1LR7XjyEZ-VBQ-Xruh31V7xExMjlVvi" \
     -O Task06_Lung.tar
tar -xf Task06_Lung.tar
```

Data format: NIfTI (`.nii.gz`). Images in `imagesTr/`, labels in `labelsTr/`.

---

## 7. Expected Directory Structure

After downloading all datasets, your `data/` directory should look like:

```
data/
├── raw/
│   ├── nih_chestxray/
│   │   ├── images/              # 112,120 PNG files
│   │   └── Data_Entry_2017.csv
│   ├── chexpert/
│   │   └── CheXpert-v1.0-small/
│   │       ├── train/
│   │       ├── valid/
│   │       ├── train.csv
│   │       └── valid.csv
│   ├── rsna_pneumonia/
│   │   ├── stage_2_train_images/  # DICOM files
│   │   └── stage_2_train_labels.csv
│   ├── mimic_cxr/
│   │   ├── files/                 # DICOM tree
│   │   └── mimic-cxr-2.0.0-metadata.csv
│   └── decathlon/
│       └── Task06_Lung/
│           ├── imagesTr/          # NIfTI CT scans
│           └── labelsTr/          # NIfTI masks
│
├── processed/                     # Created by DVC preprocess stage
│   ├── nih_train.csv
│   ├── nih_val.csv
│   ├── nih_test.csv
│   └── images_png/                # Resized 224×224 PNGs
│
└── heatmaps/                      # Grad-CAM outputs (runtime)
```

> **Note**: `data/raw/` and `data/processed/` are in `.gitignore`. Use DVC to version them.

---

## 8. DVC Setup and Pipeline

### 8.1 Initialise DVC

```bash
# From the project root
pip install dvc dvc-s3   # or dvc-gs for Google Cloud Storage

dvc init
git add .dvc .dvcignore
git commit -m "chore: initialise DVC"
```

### 8.2 Add a Remote Storage

```bash
# Example: S3 bucket
dvc remote add -d myremote s3://my-bucket/medimg-dvc

# Example: local shared drive
dvc remote add -d myremote /mnt/shared/dvc-store

# Save config
git add .dvc/config
git commit -m "chore: configure DVC remote"
```

### 8.3 Track Data with DVC

```bash
dvc add data/raw/nih_chestxray
git add data/raw/nih_chestxray.dvc data/raw/.gitignore
git commit -m "data: add NIH ChestX-ray14 DVC pointer"

dvc push   # upload to remote
```

### 8.4 DVC Pipeline Stages (dvc.yaml)

The [`dvc.yaml`](../dvc.yaml) file defines the full reproducible pipeline:

| Stage | Script | Input | Output |
|---|---|---|---|
| `download_data` | — | — | `data/raw/` |
| `preprocess` | `ml/data/preprocess.py` | `data/raw/` | `data/processed/` |
| `train_classifier` | `ml/training/train_classifier.py` | `data/processed/` | `ml/weights/` |
| `train_segmenter` | `ml/training/train_segmenter.py` | `data/processed/` | `ml/weights/` |
| `evaluate` | `ml/training/evaluate.py` | `ml/weights/` | `ml/reports/` |

---

## 9. Running the Full Pipeline

```bash
# Pull data artifacts (if remote is configured)
make dvc-pull

# Reproduce the full pipeline (only re-runs changed stages)
make dvc-repro

# Or manually:
dvc repro

# Check what would be re-run (dry-run)
dvc repro --dry

# View pipeline DAG
dvc dag
```

---

## 10. Data Format Reference

### 10.1 CSV Label Files

Both NIH and CheXpert use CSV files with one row per image:

```
Image Index,Finding Labels,Follow-up #,Patient ID,Patient Age,Patient Gender,...
00000001_000.png,Cardiomegaly,0,1,58,M,...
00000001_001.png,Cardiomegaly|Emphysema,1,1,58,M,...
```

The dataset classes in `ml/data/` parse these CSVs into PyTorch-compatible multi-hot label tensors.

### 10.2 DICOM vs PNG

| Property | DICOM | PNG (NIH / CheXpert small) |
|---|---|---|
| Container | `.dcm` | `.png` / `.jpg` |
| Bit depth | 12-16 bit | 8 bit |
| Metadata | Embedded (patient, scanner, acquisition params) | None |
| Windowing | VOI LUT transform needed | Pre-windowed |
| Loader | `ml/data/dicom_loader.py` (pydicom) | torchvision / PIL |

### 10.3 NIfTI (Segmentation Datasets)

NIfTI files (`.nii`, `.nii.gz`) store 3D volumetric data. MONAI's `LoadImage` transform handles loading:

```python
from monai.transforms import LoadImage, EnsureChannelFirst

load = LoadImage(image_only=True)
volume = load("Task06_Lung/imagesTr/lung_001.nii.gz")  # shape: (H, W, D)
```
