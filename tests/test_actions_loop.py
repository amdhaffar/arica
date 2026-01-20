from app.services.actions import update_preference
from app.db import SessionLocal, init_db


def test_preference_updates():
    init_db()
    with SessionLocal() as session:
        update_preference(session, "patient_demo", "PROMPT_PATIENT", 1)
        session.commit()
