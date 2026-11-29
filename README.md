# 🏥 AI-Assisted Medical Imaging and Diagnosis System

> **⚠️ DISCLAIMER: FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE**
> This system is an academic internship project. It is **NOT** a certified medical device and must **NEVER** be used for actual clinical diagnosis, treatment decisions, or patient care. All outputs are for research and educational purposes only.

---

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.2-EE4C2C?style=flat-square&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://www.docker.com/)
[![DVC](https://img.shields.io/badge/DVC-3.x-945DD6?style=flat-square&logo=dvc&logoColor=white)](https://dvc.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/your-org/medical-imaging/ci.yml?style=flat-square&label=CI)](https://github.com/your-org/medical-imaging/actions)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Development Setup](#development-setup)
- [ML Pipeline](#ml-pipeline)
- [API Documentation](#api-documentation)
- [Project Structure](#project-structure)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

An end-to-end AI-assisted medical imaging platform built as an internship/research project. It enables:

- **DICOM ingestion** via an Orthanc PACS server
- **Multi-label chest X-ray classification** (14 pathologies) using DenseNet-121
- **Lung/lesion segmentation** using U-Net
- **Explainability** via Grad-CAM heatmap overlays
- **Radiologist review workflow** with annotation tools
- **Full audit trail** for every prediction

---

## Architecture

```
┌────────────────────────────────────────────────────────────────────────┐
│                        AI Medical Imaging System                        │
│                                                                          │
│  ┌──────────┐    DICOM     ┌───────────┐   REST    ┌─────────────────┐  │
│  │  DICOM   │─────────────▶│  Orthanc  │──────────▶│  FastAPI        │  │
│  │  Viewer  │             │  PACS     │           │  Backend        │  │
│  │  (Web)   │◀────────────│  :8042    │           │  :8000          │  │
│  └──────────┘   Images    └───────────┘           └────────┬────────┘  │
│                                                            │            │
│  ┌──────────────────────────────┐             ┌───────────▼────────┐   │
│  │  React Frontend  :3000       │             │  ML Inference      │   │
│  │  - Upload portal             │◀────────────│  - Classifier      │   │
│  │  - Heatmap overlay viewer    │  JSON+PNG   │  - Segmenter       │   │
│  │  - Radiologist review UI     │             │  - Grad-CAM        │   │
│  └──────────────────────────────┘             └───────────┬────────┘   │
│                                                            │            │
│  ┌──────────────┐    ┌──────────────┐    ┌───────────────▼────────┐   │
│  │  PostgreSQL  │◀───│  Redis       │◀───│  Celery Workers        │   │
│  │  :5432       │    │  :6379       │    │  (async inference)     │   │
│  │  - studies   │    │  - task queue│    └────────────────────────┘   │
│  │  - preds     │    │  - cache     │                                   │
│  │  - audit_log │    └──────────────┘                                   │
│  └──────────────┘                                                        │
│                                                                          │
│  ┌──────────────────────────────────────────────────────────────────┐  │
│  │  Nginx Reverse Proxy  :80/:443                                    │  │
│  │  /api  → backend:8000    /  → frontend:3000    /pacs → orthanc   │  │
│  └──────────────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────┘

Data Pipeline (DVC):
  raw_data/ → preprocess/ → train_classifier → train_segmenter → evaluate
```

---

## Tech Stack

| Layer | Technology | Version | Purpose |
|-------|-----------|---------|---------|
| **ML Framework** | PyTorch | 2.2+ | Model training & inference |
| **Model Architecture** | DenseNet-121 | torchvision | Chest X-ray classification |
| **Segmentation** | U-Net (custom) | — | Lung/lesion segmentation |
| **Explainability** | Grad-CAM (torchcam) | 0.4 | Heatmap overlays |
| **Backend API** | FastAPI | 0.111 | REST endpoints |
| **Task Queue** | Celery + Redis | 5.3 | Async inference jobs |
| **Database** | PostgreSQL | 16 | Persistent storage |
| **PACS Server** | Orthanc | 24.x | DICOM storage & routing |
| **Frontend** | React + TypeScript | 18 | Radiologist UI |
| **Data Versioning** | DVC | 3.x | ML pipeline management |
| **Containerization** | Docker Compose | 3.9 | Service orchestration |
| **Reverse Proxy** | Nginx | 1.25-alpine | Traffic routing |
| **Linting** | Ruff | 0.4 | Python code quality |
| **Type Checking** | MyPy | 1.10 | Python type safety |
| **Testing** | Pytest | 8.x | Unit & integration tests |
| **CI/CD** | GitHub Actions | — | Automated pipeline |

---

## Prerequisites

- **Docker** ≥ 24.0 and **Docker Compose** ≥ 2.24
- **Python** ≥ 3.11 (for local development)
- **Node.js** ≥ 20 and **npm** ≥ 10 (for frontend development)
- **CUDA** ≥ 12.1 (optional, for GPU-accelerated training)
- **DVC** ≥ 3.0 (`pip install dvc`)
- **Make** (usually pre-installed on macOS/Linux)
- Minimum 16 GB RAM, 50 GB disk space for datasets

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/your-org/medical-imaging.git
cd medical-imaging

# 2. Copy and edit environment variables
cp .env.example .env
# Edit .env with your credentials

# 3. Launch all services
make docker-up

# 4. Access the application
#   Frontend:  http://localhost:3000
#   API Docs:  http://localhost:8000/docs
#   Orthanc:   http://localhost:8042
```

---

## Development Setup

### Python Backend & ML

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install all Python dependencies
make setup

# Run linting
make lint

# Run tests
make test

# Start backend only (dev mode with hot-reload)
make serve
```

### Frontend

```bash
cd frontend
npm install
npm run dev    # Starts on http://localhost:5173
```

### Database Migrations

```bash
cd backend
alembic upgrade head
```

---

## ML Pipeline

The pipeline is managed with DVC. All stages are defined in `dvc.yaml`.

```bash
# Pull data (requires DVC remote configured in .env)
dvc pull

# Run the full pipeline
dvc repro

# Or run individual stages
dvc repro download_data
dvc repro preprocess
dvc repro train_classifier
dvc repro train_segmenter
dvc repro evaluate

# Check pipeline status
dvc status

# View metrics
dvc metrics show

# Train models directly
make train
```

### Supported Datasets

| Dataset | Classes | Size | Notes |
|---------|---------|------|-------|
| CheXpert | 14 | ~224 GB | Stanford — requires agreement |
| NIH ChestX-ray14 | 14 | ~45 GB | Public domain |
| RSNA Pneumonia | 3 | ~10 GB | Kaggle competition |

See [`docs/data_guide.md`](docs/data_guide.md) for download and setup instructions.

---

## API Documentation

The FastAPI backend auto-generates interactive docs at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

See [`docs/api_reference.md`](docs/api_reference.md) for the full endpoint reference.

---

## Project Structure

```
.
├── README.md
├── docker-compose.yml        # Service orchestration
├── .env.example              # Environment variable template
├── .gitignore
├── Makefile                  # Developer workflow shortcuts
├── dvc.yaml                  # ML pipeline definition
├── pyproject.toml            # Python project config (ruff, pytest, mypy)
│
├── backend/                  # FastAPI application
│   ├── app/
│   │   ├── api/              # Route handlers
│   │   ├── core/             # Config, security, database
│   │   ├── models/           # SQLAlchemy ORM models
│   │   ├── schemas/          # Pydantic schemas
│   │   ├── services/         # Business logic
│   │   └── workers/          # Celery tasks
│   ├── tests/
│   ├── alembic/              # DB migrations
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/                 # React + TypeScript app
│   ├── src/
│   │   ├── components/       # UI components
│   │   ├── pages/            # Page views
│   │   ├── hooks/            # Custom React hooks
│   │   ├── api/              # API client
│   │   └── store/            # State management (Zustand)
│   ├── public/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
│
├── ml/                       # ML models and training
│   ├── models/               # Model definitions (DenseNet, U-Net)
│   ├── training/             # Training scripts
│   ├── inference/            # Inference pipeline
│   ├── explainability/       # Grad-CAM implementation
│   ├── evaluation/           # Metrics and evaluation
│   └── requirements.txt
│
├── infra/                    # Infrastructure config
│   ├── orthanc/              # DICOM PACS server
│   ├── nginx/                # Reverse proxy
│   ├── postgres/             # Database init scripts
│   └── redis/                # Redis placeholder
│
├── data/                     # Data directories (DVC-tracked)
│   ├── raw/                  # Raw DICOM / image files
│   ├── processed/            # Preprocessed tensors
│   └── splits/               # Train/val/test splits
│
└── docs/                     # Documentation
    ├── architecture.md
    ├── data_guide.md
    ├── model_card.md
    └── api_reference.md
```

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Make your changes (ensure `make lint` and `make test` pass)
4. Commit: `git commit -m "feat: your feature description"`
5. Push and open a Pull Request

Please follow [Conventional Commits](https://www.conventionalcommits.org/) for commit messages.

---

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.

---

> **⚠️ CLINICAL DISCLAIMER**: This software is an educational prototype. It has **not** been validated on real patient data, has **not** received regulatory approval (FDA 510(k), CE mark, etc.), and must **never** be used to inform real medical decisions. The developers assume **no liability** for any clinical use of this software.
