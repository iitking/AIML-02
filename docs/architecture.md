# System Architecture

> **FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE.**

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [High-Level Architecture Diagram](#2-high-level-architecture-diagram)
3. [Component Descriptions](#3-component-descriptions)
4. [Data Flow Walkthrough](#4-data-flow-walkthrough)
5. [Security Architecture](#5-security-architecture)
6. [Deployment Architecture](#6-deployment-architecture)
7. [Future Improvements](#7-future-improvements)

---

## 1. System Overview

The AI-Assisted Medical Imaging and Diagnosis System is a full-stack prototype demonstrating how modern AI and cloud-native patterns can be applied to radiology workflows. It integrates:

- A **DICOM-compliant PACS** (Orthanc) for storing and serving medical images.
- A **FastAPI** backend providing REST endpoints for study management, ML inference, and radiologist reviews.
- A **React** single-page application giving users a DICOM viewer, heatmap overlay, and review dashboard.
- An **asynchronous task queue** (Celery + Redis) for long-running ML inference jobs.
- Two **ML models**: a DenseNet-121 chest X-ray classifier (14 pathologies) and a MONAI U-Net lung segmenter.
- **Grad-CAM** post-hoc explainability maps rendered as heatmap overlays.

---

## 2. High-Level Architecture Diagram

```
                        ┌──────────────────────────────────────────────────────┐
                        │                   User Browser                       │
                        │  (React SPA — DICOM viewer, heatmap overlay, review) │
                        └───────────────────────┬──────────────────────────────┘
                                                │  HTTPS (port 80/443)
                                                ▼
                        ┌──────────────────────────────────────────────────────┐
                        │                     Nginx                            │
                        │        Reverse Proxy / TLS Termination               │
                        └───────┬──────────────────┬──────────────┬────────────┘
                                │ /                 │ /api/        │ /pacs/
                                ▼                   ▼              ▼
                    ┌───────────────┐  ┌────────────────────┐  ┌──────────────────┐
                    │   Frontend    │  │   Backend (FastAPI) │  │  Orthanc (PACS)  │
                    │  (React/Nginx)│  │   Python 3.11       │  │  DICOM Port 4242 │
                    │  Port 80      │  │   Port 8000         │  │  HTTP Port 8042  │
                    └───────────────┘  └──────┬──────────────┘  └──────────────────┘
                                              │
                       ┌──────────────────────┼──────────────────────┐
                       │                      │                       │
                       ▼                      ▼                       ▼
            ┌──────────────────┐  ┌────────────────────┐  ┌──────────────────────┐
            │   PostgreSQL     │  │       Redis         │  │   Celery Workers     │
            │   (primary DB)   │  │  (broker + cache)   │  │  (async task queue)  │
            │   Port 5432      │  │   Port 6379         │  │                      │
            └──────────────────┘  └────────────────────┘  └──────────┬───────────┘
                                                                      │
                                                        ┌─────────────┴───────────────┐
                                                        │                             │
                                                        ▼                             ▼
                                           ┌────────────────────┐       ┌─────────────────────┐
                                           │  ML Classifier      │       │  ML Segmenter        │
                                           │  DenseNet-121       │       │  MONAI 3D U-Net      │
                                           │  14-class sigmoid   │       │  Lung/lesion masks   │
                                           └────────┬───────────┘       └─────────────────────┘
                                                    │
                                                    ▼
                                           ┌────────────────────┐
                                           │    Grad-CAM         │
                                           │  Explainability map │
                                           │  (heatmap overlay)  │
                                           └────────────────────┘
```

---

## 3. Component Descriptions

### 3.1 Nginx (Reverse Proxy)

- **Role**: Single ingress point for all HTTP traffic.
- **Responsibilities**: TLS termination, routing (`/` → frontend, `/api/` → backend, `/pacs/` → Orthanc, `/flower/` → Celery monitor), gzip compression, security headers, `client_max_body_size 500m` for large DICOM uploads.
- **Config**: [`infra/nginx/nginx.conf`](../infra/nginx/nginx.conf)

### 3.2 Frontend (React SPA)

- **Role**: User interface for radiologists and researchers.
- **Features**: DICOM viewer (Cornerstone.js), pathology probability bar charts, Grad-CAM heatmap overlay toggle, radiologist review form, study list dashboard, authentication screens.
- **Build**: Vite + TypeScript, served by a lightweight Nginx container.

### 3.3 Backend (FastAPI)

- **Role**: REST API orchestrating the entire application.
- **Responsibilities**: JWT-based authentication, study upload/retrieval, dispatching Celery inference tasks, persisting results to PostgreSQL, exposing heatmap images, radiologist review CRUD.
- **Key libraries**: FastAPI, SQLAlchemy (async), Alembic, Pydantic v2, python-jose (JWT), aiofiles.

### 3.4 Orthanc (PACS)

- **Role**: DICOM-compliant Picture Archiving and Communication System.
- **Responsibilities**: Store DICOM studies pushed from the backend, expose WADO-URI / DICOMweb endpoints for the frontend viewer, handle DICOM associations (C-STORE, C-FIND, C-MOVE).
- **Config**: [`infra/orthanc/orthanc.json`](../infra/orthanc/orthanc.json)

### 3.5 PostgreSQL (Primary Database)

- **Role**: Relational store for all application data.
- **Tables (managed by Alembic)**: `users`, `studies`, `predictions`, `heatmaps`, `reviews`, `audit_log`.
- **Extensions**: `uuid-ossp` (UUID PKs), `pg_trgm` (fast text search).

### 3.6 Redis (Message Broker + Cache)

- **Role**: Celery message broker and result backend; optional response cache.
- **Usage**: Celery tasks are enqueued here; results are stored here until the backend polls them.

### 3.7 Celery Workers (Async Task Queue)

- **Role**: Run compute-heavy ML inference outside the FastAPI request/response cycle.
- **Tasks**: `run_classifier_task`, `run_segmenter_task`, `generate_gradcam_task`.
- **Concurrency**: Configurable; GPU workers can be added for production-grade throughput.

### 3.8 ML Models

| Model | Architecture | Task | Framework |
|---|---|---|---|
| ChestXray-DenseNet121-Classifier | DenseNet-121 (ImageNet pretrained) | 14-class multilabel classification | PyTorch + timm |
| LungSegmenter-UNet | MONAI 3D U-Net | Lung / lesion segmentation | PyTorch + MONAI |

### 3.9 Grad-CAM

- **Role**: Post-hoc explainability — highlights image regions most influential to a prediction.
- **Library**: `pytorch-grad-cam`
- **Output**: PNG heatmap stored in `data/heatmaps/`; URL returned by API.

### 3.10 Flower (Celery Monitor)

- **Role**: Web UI for monitoring Celery task queues, workers, and task history.
- **Access**: `/flower/` route (basic-auth protected via Nginx).

---

## 4. Data Flow Walkthrough

### Step-by-step: Upload → Inference → Review

```
 Step 1 — Authentication
   User logs in via POST /api/v1/auth/login
   Backend returns a signed JWT (HS256, 30-min expiry)

 Step 2 — DICOM Upload
   Frontend sends DICOM file to POST /api/v1/studies
   Backend validates the file (pydicom), extracts metadata
   Backend C-STORE forwards the DICOM to Orthanc
   Backend creates a Study record in PostgreSQL

 Step 3 — Inference Dispatch
   Frontend (or user) triggers POST /api/v1/inference/{study_id}/run
   Backend enqueues a Celery task: run_classifier_task(study_id)
   Response: { "task_id": "...", "status": "queued" }

 Step 4 — ML Inference (async, in Celery worker)
   Worker loads DICOM from Orthanc (via REST)
   Runs preprocessing (resize 224×224, normalise ImageNet stats)
   Feeds through DenseNet-121 → 14 sigmoid probabilities
   Generates Grad-CAM heatmap for top-1 prediction
   Saves results to PostgreSQL (predictions table)
   Saves heatmap PNG to data/heatmaps/

 Step 5 — Result Polling / Retrieval
   Frontend polls GET /api/v1/inference/{study_id}/result
   When status = "completed", response includes probabilities per pathology
   Frontend fetches GET /api/v1/inference/{study_id}/heatmap → PNG URL
   DICOM image + heatmap displayed side-by-side in viewer

 Step 6 — Radiologist Review
   Radiologist submits review via POST /api/v1/reviews
   Body: { agreed: bool, notes: str, diagnosis: str, severity: "low|med|high" }
   Review stored in PostgreSQL; audit_log entry created

 Step 7 — Audit
   Every write operation appended to audit_log table with:
   user_id, action, resource_type, resource_id, timestamp, ip_address
```

---

## 5. Security Architecture

### 5.1 Authentication & Authorisation

- **JWT (HS256)**: All API endpoints (except `/auth/login` and `/auth/register`) require a `Bearer <token>` header.
- **Token expiry**: Access tokens expire in 30 minutes; refresh tokens in 7 days.
- **Role-based access**: Three roles — `admin`, `radiologist`, `researcher`. Delete endpoints require `admin`.

### 5.2 Transport Security

- **HTTPS**: Nginx terminates TLS; HTTP traffic should be redirected to HTTPS in production.
- **Security headers** (set by Nginx):
  - `X-Content-Type-Options: nosniff`
  - `X-XSS-Protection: 1; mode=block`
  - `Referrer-Policy: strict-origin-when-cross-origin`

### 5.3 CORS

FastAPI CORS middleware allows only the frontend origin (`FRONTEND_URL` env var). Credentials are allowed for the same origin; wildcard origins are disallowed.

### 5.4 Secrets Management

- All secrets (database passwords, JWT secret key, Orthanc credentials) are injected via environment variables (`.env` file, never committed to git).
- `.env` is listed in `.gitignore`.

### 5.5 Audit Logging

Every authenticated write action (upload, delete, review submission) is recorded in the `audit_log` table with: `user_id`, `action`, `resource_type`, `resource_id`, `ip_address`, `timestamp`. The Orthanc config also sets `"DeidentifyLogs": true`.

### 5.6 Data De-identification

- DICOM files are assumed de-identified before upload (PHI is the responsibility of the data custodian).
- Orthanc's `DeidentifyLogs: true` prevents patient names from appearing in server logs.

---

## 6. Deployment Architecture

The system is fully containerised and orchestrated with **Docker Compose** (single-host development/staging). All services are defined in [`docker-compose.yml`](../docker-compose.yml).

| Container | Image | Ports (internal) | Volumes |
|---|---|---|---|
| `nginx` | `infra/nginx/Dockerfile` | 80, 443 | — |
| `frontend` | `frontend/Dockerfile` | 80 | — |
| `backend` | `backend/Dockerfile` | 8000 | `./data` |
| `orthanc` | `infra/orthanc/Dockerfile` | 8042, 4242 | `orthanc_data` |
| `postgres` | `postgres:15-alpine` | 5432 | `postgres_data` |
| `redis` | `redis:7-alpine` | 6379 | — |
| `celery` | (same as backend) | — | `./data` |
| `flower` | (same as backend) | 5555 | — |

**Start everything:**

```bash
make env     # copy .env.example → .env and fill in secrets
make build   # docker-compose build
make up      # docker-compose up -d
make migrate # alembic upgrade head
```

---

## 7. Future Improvements

| Area | Improvement |
|---|---|
| **Scalability** | Move to Kubernetes (Helm charts); autoscale Celery GPU workers with KEDA |
| **Storage** | Replace local disk for DICOMs with object storage (S3 / GCS) |
| **ML Quality** | Add uncertainty quantification (MC Dropout, deep ensembles) |
| **Explainability** | Extend Grad-CAM to Grad-CAM++, SHAP, and attention maps |
| **Multi-modality** | Add CT scan and MRI support (3D convolution pipeline) |
| **Federated Learning** | Train across hospital sites without sharing raw data |
| **Monitoring** | Prometheus + Grafana dashboards; Sentry error tracking |
| **FHIR Integration** | HL7 FHIR R4 endpoints for EHR interoperability |
| **Deployment** | HIPAA-compliant cloud deployment guide (AWS HealthLake, GCP Healthcare API) |
| **Model Registry** | MLflow or Weights & Biases model registry with A/B shadow testing |
