-- ============================================================
-- AI-Assisted Medical Imaging and Diagnosis System
-- PostgreSQL Initialization Script
-- FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
-- ============================================================
-- NOTE: Table schema is managed by Alembic migrations.
-- This script only installs PostgreSQL extensions that must
-- exist before Alembic runs.
-- ============================================================

-- UUID generation (used as primary keys throughout the app)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Trigram indexes for fast full-text search on patient/study names
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Alembic manages all schema migrations via backend/alembic/
-- Run:  docker-compose exec backend alembic upgrade head
