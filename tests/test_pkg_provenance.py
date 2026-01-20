import pytest

from app.db import SessionLocal, init_db
from app.services.pkg import upsert_fact


def test_caregiver_confirmed_requires_flag():
    init_db()
    with SessionLocal() as session:
        with pytest.raises(ValueError):
            upsert_fact(
                session,
                "patient_demo",
                "contact",
                {"label": "Anna Demo"},
                "caregiver_confirmed",
                allow_caregiver_confirmed=False,
            )
