# FOR EDUCATIONAL USE ONLY — NOT FOR CLINICAL USE
"""
scripts/seed_demo_data.py

Seeds initial demo users and a sample study for local testing in VS Code.
"""

import asyncio
import os
import sys
import uuid
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.core.database import AsyncSessionLocal, create_tables
from app.core.security import hash_password
from app.models.db_models import (
    InferenceResult,
    Review,
    ReviewDecision,
    Study,
    StudyStatus,
    User,
    UserRole,
)
from sqlalchemy import select


async def seed() -> None:
    print("🌱 Initializing local database tables...")
    await create_tables()

    async with AsyncSessionLocal() as session:
        # 1. Create Admin user
        admin_email = "admin@hospital.org"
        res = await session.execute(select(User).where(User.email == admin_email))
        admin = res.scalars().first()
        if not admin:
            admin = User(
                email=admin_email,
                hashed_password=hash_password("AdminSecurePass123!"),
                full_name="Dr. Eleanor Vance (Chief Radiologist)",
                role=UserRole.admin,
                is_active=True,
            )
            session.add(admin)
            print(f"✅ Created Admin: {admin_email}")

        # 2. Create Radiologist user
        rad_email = "radiologist@hospital.org"
        res = await session.execute(select(User).where(User.email == rad_email))
        radiologist = res.scalars().first()
        if not radiologist:
            radiologist = User(
                email=rad_email,
                hashed_password=hash_password("RadiologistPass123!"),
                full_name="Dr. Marcus Brody (Attending Radiologist)",
                role=UserRole.radiologist,
                is_active=True,
            )
            session.add(radiologist)
            print(f"✅ Created Radiologist: {rad_email}")

        await session.flush()

        # 3. Create Sample Studies
        sample_study_id = uuid.UUID("11111111-2222-3333-4444-555555555555")
        res = await session.execute(select(Study).where(Study.id == sample_study_id))
        study = res.scalars().first()
        if not study:
            study = Study(
                id=sample_study_id,
                orthanc_study_id="sample-chest-xr-001",
                patient_id="ANON-PT-84920",
                modality="DX",
                description="PA Chest X-ray - Routine Cough Evaluation",
                status=StudyStatus.reviewed,
                uploaded_by_id=radiologist.id,
            )
            session.add(study)

            # Sample Inference Result with 14 pathologies
            predictions = [
                {"label": "Pneumonia", "confidence": 0.842},
                {"label": "Infiltration", "confidence": 0.725},
                {"label": "Consolidation", "confidence": 0.518},
                {"label": "Atelectasis", "confidence": 0.312},
                {"label": "Effusion", "confidence": 0.289},
                {"label": "Cardiomegaly", "confidence": 0.145},
                {"label": "Nodule", "confidence": 0.110},
                {"label": "Mass", "confidence": 0.082},
                {"label": "Pleural_Thickening", "confidence": 0.075},
                {"label": "Edema", "confidence": 0.054},
                {"label": "Emphysema", "confidence": 0.038},
                {"label": "Fibrosis", "confidence": 0.021},
                {"label": "Pneumothorax", "confidence": 0.015},
                {"label": "Hernia", "confidence": 0.004},
            ]

            inf = InferenceResult(
                study_id=sample_study_id,
                predictions={"items": predictions},
                inference_time_ms=142.5,
                model_version="DenseNet121-CheXpert-v1.0",
            )
            session.add(inf)

            # Sample Review
            review = Review(
                study_id=sample_study_id,
                reviewer_id=radiologist.id,
                decision=ReviewDecision.approved,
                notes="Confirmed right lower-lobe airspace opacity consistent with bacterial pneumonia. AI heatmap localized right mid/lower field correctly.",
            )
            session.add(review)
            print("✅ Created Sample Study with Predictions & Radiologist Sign-Off")

        await session.commit()
        print("\n🎉 Seed complete! You can now log into the web UI with the demo accounts.")


if __name__ == "__main__":
    asyncio.run(seed())
