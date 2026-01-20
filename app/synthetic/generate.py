from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from typing import Dict

from app.db import SessionLocal, init_db
from app.models import Event
from app.services.careplan import upsert_careplan
from app.services.pkg import retrieve_facts, upsert_fact
from app.services.twin import replay_and_update

MOODS = ["calm", "anxious", "agitated"]
ACTIVITIES = ["pacing", "walking", "sleep", "meal"]
SAFETY_KINDS = ["door_open", "stove_on", "fall_risk_proxy"]


def fake_patient_id(index: int) -> str:
    return f"patient_demo_{index:03d}"


def seed_pkg(session, patient_id: str) -> None:
    facts = [
        ("preferred_name", {"label": "Alex Testperson"}, "documented"),
        (
            "caregiver_contact",
            {"label": "Anna Demo", "role": "Daughter", "phone": "555-0101"},
            "caregiver_confirmed",
        ),
        ("favorite_music", {"label": "Classic jazz"}, "inferred"),
    ]
    for key, fact, provenance in facts:
        upsert_fact(session, patient_id, key, fact, provenance, allow_caregiver_confirmed=True)


def seed_careplan(session, patient_id: str) -> Dict:
    care_plan = {
        "tasks": [
            {"id": "meds_am", "title": "Morning medication", "reminder_hours": [8, 9], "max_prompts": 2},
            {"id": "stretch", "title": "Gentle stretching", "reminder_hours": [10, 11], "max_prompts": 1},
        ],
        "quiet_hours": {"start": "21:00", "end": "06:00"},
        "escalation_contacts": [{"name": "Anna Demo", "method": "sms", "value": "555-0101"}],
    }
    policies = {
        "max_prompts_per_hour": 4,
        "max_prompts_per_day": 12,
        "escalation_thresholds": {"wandering_risk_proxy": 0.7},
        "hallucination_guard": True,
    }
    upsert_careplan(session, patient_id, care_plan, policies)
    return {"care_plan": care_plan, "policies": policies}


def add_event(session, patient_id: str, ts: datetime, event_type: str, payload: Dict) -> None:
    session.add(
        Event(
            patient_id=patient_id,
            timestamp=ts,
            event_type=event_type,
            source="synthetic",
            payload_json=json.dumps(payload),
        )
    )


def generate(patients: int, days: int, seed: int) -> None:
    random.seed(seed)
    init_db()
    start = datetime.utcnow() - timedelta(days=days)
    with SessionLocal() as session:
        for i in range(patients):
            patient_id = fake_patient_id(i + 1)
            seed_pkg(session, patient_id)
            plan = seed_careplan(session, patient_id)
            for day in range(days):
                for _ in range(random.randint(5, 12)):
                    ts = start + timedelta(days=day, hours=random.randint(0, 23), minutes=random.randint(0, 59))
                    event_type = random.choice(["ACTIVITY", "SAFETY", "CHECKIN", "REMINDER_RESPONSE"])
                    if event_type == "ACTIVITY":
                        payload = {
                            "kind": random.choice(ACTIVITIES),
                            "intensity": round(random.random(), 2),
                            "duration_min": random.randint(5, 60),
                        }
                    elif event_type == "SAFETY":
                        payload = {"kind": random.choice(SAFETY_KINDS), "level": round(random.random(), 2)}
                    elif event_type == "CHECKIN":
                        payload = {"mood": random.choice(MOODS), "self_report_confidence": round(random.random(), 2)}
                    else:
                        payload = {"task_id": "meds_am", "response": random.choice(["accepted", "ignored", "rejected"])}
                    add_event(session, patient_id, ts, event_type, payload)
            facts = retrieve_facts(session, patient_id, "documented")
            replay_and_update(
                session,
                patient_id,
                {"facts": facts},
                plan["care_plan"],
                plan["policies"],
                datetime.utcnow(),
            )
        session.commit()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--patients", type=int, default=50)
    parser.add_argument("--days", type=int, default=14)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate(args.patients, args.days, args.seed)
