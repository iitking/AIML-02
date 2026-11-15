# ===========================================================
# AI-Assisted Medical Imaging and Diagnosis System — Makefile
# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
# ===========================================================
.PHONY: help up down logs build migrate train test lint clean env \
        shell-backend shell-db shell-redis dvc-pull dvc-repro

## Default target
help: ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ------------------------------------------------------------------
# Docker Compose shortcuts
# ------------------------------------------------------------------
up: ## Start all services in detached mode
	docker-compose up -d

down: ## Stop and remove containers (data volumes preserved)
	docker-compose down

logs: ## Tail logs from all services (Ctrl-C to stop)
	docker-compose logs -f

build: ## Build / rebuild all Docker images
	docker-compose build

# ------------------------------------------------------------------
# Database
# ------------------------------------------------------------------
migrate: ## Run Alembic DB migrations (apply head)
	docker-compose exec backend alembic upgrade head

# ------------------------------------------------------------------
# Machine Learning
# ------------------------------------------------------------------
train: ## Train classifier inside ml/ (runs outside Docker)
	cd ml && python training/train_classifier.py \
		--data-dir ../data/processed \
		--output-dir weights

# ------------------------------------------------------------------
# Testing & Quality
# ------------------------------------------------------------------
test: ## Run all backend tests with pytest
	cd backend && python -m pytest tests/ -v

lint: ## Run ruff (linter) and mypy (type checking)
	python -m ruff check . && python -m mypy backend/app

# ------------------------------------------------------------------
# Housekeeping
# ------------------------------------------------------------------
clean: ## Remove containers, volumes, and orphaned images
	docker-compose down -v --remove-orphans

env: ## Copy .env.example → .env (skips if .env already exists)
	cp -n .env.example .env

# ------------------------------------------------------------------
# Interactive shells
# ------------------------------------------------------------------
shell-backend: ## Open a bash shell in the running backend container
	docker-compose exec backend bash

shell-db: ## Open a psql session in the postgres container
	docker-compose exec postgres psql -U medimg -d medimg

shell-redis: ## Open a redis-cli session in the redis container
	docker-compose exec redis redis-cli

# ------------------------------------------------------------------
# DVC (Data Version Control)
# ------------------------------------------------------------------
dvc-pull: ## Pull data artifacts tracked by DVC
	dvc pull

dvc-repro: ## Reproduce the full DVC ML pipeline
	dvc repro
