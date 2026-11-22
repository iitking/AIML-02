# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
backend/app/workers/__init__.py
Workers package initialiser.
"""
from app.workers.celery_app import app as celery_app

__all__ = ["celery_app"]
