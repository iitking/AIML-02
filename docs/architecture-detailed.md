# AIML-02: Architecture & Technical Documentation
## AI-Assisted Medical Imaging & Diagnosis System

> ⚠️ **FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL DIAGNOSIS**

---

## 1. System Architecture

```
┌───────────────────────────────────────────────────────────────────────┐
│                        Nginx Reverse Proxy (:80)                      │
│   /         → React Frontend (:3000)                                  │
│   /api/     → FastAPI Backend (:8000)    [300s timeout for inference]  │
│   /pacs/    → Orthanc PACS (:8042)                                    │
│   /flower/  → Flower Dashboard (:5555)                                │
└──────┬────────────────┬──────────────────┬───────────────┬────────────┘
       │                │                  │               │
       ▼                ▼                  ▼               ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌────────────┐
│   React 18   │ │   FastAPI    │ │   Orthanc    │ │   Flower   │
│  TypeScript  │ │   Backend    │ │   PACS       │ │  Celery UI │
│  Vite + TW   │ │  REST API    │ │ DICOM Store  │ │            │
│  Zustand     │ │  SQLAlchemy  │ │ AET: MEDIMGAI│ │            │
└──────────────┘ └──────┬───────┘ └──────────────┘ └────────────┘
                        │
            ┌───────────┼───────────┐
            ▼           ▼           ▼
     ┌──────────────┐ ┌───────┐ ┌──────────────┐
     │ PostgreSQL   │ │ Redis │ │ Celery       │
     │ 16           │ │ 7     │ │ Worker       │
     │ 5 tables     │ │ Broker│ │              │
     │ UUID PKs     │ │ Cache │ │              │
     └──────────────┘ └───────┘ └──────┬───────┘
                                       │
                                       ▼
                                ┌──────────────┐
                                │  ML Pipeline │
                                ├──────────────┤
                                │ DenseNet-121 │
                                │ (Classifier) │
                                ├──────────────┤
                                │ MONAI U-Net  │
                                │ (Segmenter)  │
                                ├──────────────┤
                                │  Grad-CAM    │
                                │ (Explainer)  │
                                └──────────────┘
```

---

## 2. ML Pipeline Details

### 2.1 Chest X-ray Classifier — `ml/models/classifier.py`
- **Architecture**: DenseNet-121 (ImageNet pretrained, torchvision)
- **Input**: `(B, 3, 224, 224)` RGB tensors (ImageNet normalized)
- **Output**: `(B, 14)` sigmoid probabilities
- **Head**: `Linear(1024 → 14) + Sigmoid`
- **Alternative**: EfficientNet-B4 via timm library (`Linear(1792 → 14)`)
- **Training**: BCELoss + Adam (lr=0.0001) + CosineAnnealingLR + mixed-precision AMP
- **Dataset**: NIH ChestX-ray14 (112,120 images, 14 labels)
- **Early Stopping**: Patience-based, best checkpoint by mean AUROC

#### 14 Pathology Labels (Wang et al. 2017 Reference)

| # | Label | Ref. AUROC | # | Label | Ref. AUROC |
|---|-------|-----------|---|-------|-----------|
| 1 | Atelectasis | 0.700 | 8 | Pneumothorax | 0.799 |
| 2 | Cardiomegaly | 0.810 | 9 | Consolidation | 0.703 |
| 3 | Effusion | 0.759 | 10 | Edema | 0.805 |
| 4 | Infiltration | 0.661 | 11 | Emphysema | 0.833 |
| 5 | Mass | 0.693 | 12 | Fibrosis | 0.786 |
| 6 | Nodule | 0.669 | 13 | Pleural Thickening | 0.684 |
| 7 | Pneumonia | 0.658 | 14 | Hernia | 0.916 |

**Mean AUROC (Wang et al. 2017): 0.7453**

### 2.2 Lung Segmenter — `ml/models/segmenter.py`
- **Architecture**: MONAI 2D U-Net
- **Input**: `(B, 1, 512, 512)` grayscale
- **Output**: `(B, 2, 512, 512)` logits → argmax → binary lung mask
- **Encoder Channels**: (16, 32, 64, 128, 256), strides: (2, 2, 2, 2)
- **Loss**: CombinedDiceBCELoss (50% DiceLoss + 50% BCEWithLogitsLoss)
- **Init**: Kaiming uniform, PReLU activation, Instance normalization

### 2.3 Grad-CAM Explainability — `ml/explainability/gradcam.py`
- **Target Layer**: `features.denseblock4`
- **Method**: Register forward/backward hooks → compute gradient-weighted activation maps
- **Output**: 2D heatmap [0,1] → JET colormap overlay → PNG → base64
- **Fallback**: Pure PyTorch implementation if `pytorch_grad_cam` library unavailable

### 2.4 Inference Pipeline — `ml/inference/pipeline.py`

```
DICOM Input → pydicom decode → VOI LUT → normalize [0,1]
    │
    ├─→ preprocess_for_classifier (224×224, RGB, ImageNet norm)
    │       → DenseNet-121 → 14 probabilities
    │       → Grad-CAM → heatmap PNG (base64)
    │
    └─→ preprocess_for_segmenter (512×512, grayscale, z-score)
            → U-Net → binary lung mask PNG (base64)
    │
    └─→ InferenceResult(predictions, heatmap_b64, mask_b64, latency_ms)
```

---

## 3. Database Schema

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│      users       │     │     studies      │     │ inference_results│
├──────────────────┤     ├──────────────────┤     ├──────────────────┤
│ id (UUID PK)     │◄────│ uploaded_by_id   │     │ id (UUID PK)     │
│ email (unique)   │     │ id (UUID PK)     │◄────│ study_id (FK,UQ) │
│ hashed_password  │     │ orthanc_study_id │     │ predictions JSON │
│ full_name        │     │ patient_id       │     │ heatmap_path     │
│ role (ENUM)      │     │ modality         │     │ mask_path         │
│ is_active        │     │ study_date       │     │ inference_time_ms│
│ created_at       │     │ description      │     │ model_version    │
└──────┬───────────┘     │ status (ENUM)    │     │ created_at       │
       │                 │ created_at       │     └──────────────────┘
       │                 └────────┬─────────┘
       │                         │
       │     ┌──────────────────┐│    ┌──────────────────┐
       │     │     reviews      ││    │   audit_logs     │
       │     ├──────────────────┤│    ├──────────────────┤
       └─────│ reviewer_id(FK) ││    │ id (UUID PK)     │
             │ id (UUID PK)    ││    │ user_id (FK)     │◄── users
             │ study_id(FK,UQ) │◄────│ action (indexed) │
             │ decision (ENUM) │     │ resource_type    │
             │ notes           │     │ resource_id      │
             │ created_at      │     │ details JSON     │
             │ updated_at      │     │ ip_address       │
             └─────────────────┘     │ created_at (idx) │
                                     └──────────────────┘
```

**ENUM Types:**
- `role`: admin | radiologist | viewer
- `status`: pending | processing | reviewed | failed
- `decision`: approved | rejected | needs_review

**PostgreSQL Extensions:** uuid-ossp, pg_trgm
**Schema Management:** Alembic migrations

---

## 4. REST API Reference

### Authentication

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/auth/register` | Admin* | Register user (*first user auto-becomes admin) |
| `POST` | `/api/v1/auth/login` | — | Email + password → JWT bearer token |
| `GET` | `/api/v1/auth/me` | Bearer | Current user profile |

### Studies

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/studies/` | Bearer | Upload DICOM → Orthanc → enqueue inference |
| `GET` | `/api/v1/studies/` | Bearer | Paginated list (optional status filter) |
| `GET` | `/api/v1/studies/{id}` | Bearer | Study metadata |
| `DELETE` | `/api/v1/studies/{id}` | Admin | Hard delete |
| `GET` | `/api/v1/studies/{id}/dicom` | Bearer | Stream raw DICOM bytes from Orthanc |
| `GET` | `/api/v1/studies/{id}/preview` | Bearer | PNG preview image |

### ML Inference

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/inference/{id}/run` | Bearer | Trigger async ML inference (Celery task) |
| `GET` | `/api/v1/inference/{id}/result` | Bearer | Get predictions (label + confidence array) |
| `GET` | `/api/v1/inference/{id}/heatmap` | Bearer | Stream Grad-CAM heatmap PNG |

### Reviews

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/v1/reviews/` | Bearer | Create radiologist review + audit log |
| `GET` | `/api/v1/reviews/{study_id}` | Bearer | Get review by study |
| `PUT` | `/api/v1/reviews/{review_id}` | Bearer | Update decision/notes + audit log |
| `GET` | `/api/v1/reviews/` | Bearer | List reviews (filter by decision/reviewer) |

### Admin — Users

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/api/v1/users/` | Admin | List all users |
| `GET` | `/api/v1/users/{id}` | Bearer | Get user profile |
| `PUT` | `/api/v1/users/{id}` | Admin | Update role/active/name |
| `DELETE` | `/api/v1/users/{id}` | Admin | Delete user |

### Health

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `GET` | `/health` | — | Service health check |

---

## 5. Frontend Architecture

### Pages

| Route | Component | Access |
|-------|-----------|--------|
| `/login` | LoginPage | Public |
| `/` | Dashboard | Authenticated |
| `/studies` | StudiesListPage | Authenticated |
| `/studies/:id` | StudyDetailPage | Authenticated |
| `/upload` | UploadPage | Authenticated |
| `/audit` | AuditLogPage | Admin only |
| `/admin/users` | UsersAdminPage | Admin only |

### Key Components
- **DicomViewer** — Canvas-based DICOM image renderer
- **HeatmapOverlay** — Toggleable Grad-CAM heatmap with opacity slider
- **PredictionPanel** — 14-pathology confidence bars
- **ReviewForm** — Approve/reject/needs-review with notes
- **StatusBadge** — Color-coded study status indicator
- **Dashboard** — Stats cards, recent studies table, auto-refresh every 10s

### Tech Stack
- **Framework**: React 18 + TypeScript 5
- **Build**: Vite 5
- **Styling**: TailwindCSS 3
- **State**: Zustand 4 (persisted auth store with localStorage)
- **Data Fetching**: TanStack React Query 5 + Axios
- **Charts**: Recharts 2
- **Icons**: Lucide React
- **File Upload**: react-dropzone

---

## 6. DVC ML Pipeline

```
preprocess → train_classifier → train_segmenter → evaluate
    │               │                  │              │
    ▼               ▼                  ▼              ▼
  data/processed  best_model.pth   segmenter.pth  eval_results.json
                  metrics.json
```

**Parameters** (`params.yaml`):
- Classifier: DenseNet-121, 224px, batch 32, lr 0.0001, 50 epochs, patience 5
- Segmenter: 512px, batch 4, 30 epochs
- Grad-CAM target: `features.denseblock4`
- Data: NIH ChestX-ray14 with 10% val/test splits

---

## 7. Security Architecture

| Layer | Technology | Details |
|-------|-----------|---------|
| Authentication | JWT (HS256) | Configurable expiry, python-jose |
| Password Hashing | bcrypt | passlib CryptContext |
| Authorization | OAuth2 Bearer | FastAPI dependency injection |
| RBAC | Role ENUM | admin (full), radiologist (read/write), viewer (read-only) |
| Audit | audit_logs table | Immutable entries with IP tracking |
| CORS | FastAPI middleware | Configurable allowed origins |
| Secrets | .env file | Never committed (in .gitignore) |

**First-user bootstrap**: The first registered user automatically receives the `admin` role. Subsequent registrations require admin authentication.

---

## 8. Docker Compose Services

| Service | Image | Port | Purpose |
|---------|-------|------|---------|
| `postgres` | PostgreSQL 16 | 5432 | Primary database |
| `redis` | Redis 7 Alpine | 6379 | Celery broker + cache |
| `orthanc` | Orthanc + plugins | 8042 / 4242 | DICOM PACS server |
| `backend` | FastAPI (custom) | 8000 | REST API |
| `celery-worker` | FastAPI (custom) | — | Async ML inference |
| `flower` | Flower | 5555 | Celery monitoring dashboard |
| `frontend` | React (custom) | 3000 | Web SPA |
| `nginx` | Nginx 1.25-alpine | 80 | Reverse proxy |

**Network**: `medimg_network` (bridge)
**Volumes**: PostgreSQL data, Redis data, Orthanc storage, ML weights
**Health Checks**: All services have configured health check endpoints

---

## 9. DICOM Workflow

```
1. User uploads DICOM file via React frontend (react-dropzone)
2. Frontend POSTs to /api/v1/studies/ with multipart form data
3. Backend forwards DICOM to Orthanc PACS via REST API
4. Backend creates Study row in PostgreSQL (status: pending)
5. Backend enqueues Celery task for ML inference
6. Celery worker downloads DICOM from Orthanc
7. Worker runs InferencePipeline (classifier + segmenter + Grad-CAM)
8. Worker saves InferenceResult to PostgreSQL
9. Worker updates Study status to 'reviewed'
10. Frontend polls for results and displays predictions + heatmap
11. Radiologist reviews and submits decision (audit logged)
```

---

## 10. Development Setup

```bash
# Clone and configure
cp .env.example .env
# Edit .env with your database credentials and secrets

# Option A: Docker (recommended)
docker compose up -d
docker compose exec backend alembic upgrade head
python scripts/seed_demo_data.py

# Option B: Local development
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
pip install -r ml/requirements.txt
cd frontend && npm install && npm run dev

# Run tests
pytest backend/tests/ -v

# Default credentials
# Admin: admin@hospital.org / AdminSecurePass123!
# Radiologist: radiologist@hospital.org / RadiologistPass123!
```
