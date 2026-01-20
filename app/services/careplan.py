from __future__ import annotations

import json
from datetime import datetime
from typing import Dict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import CarePlan


def upsert_careplan(session: Session, patient_id: str, care_plan: Dict, policies: Dict) -> CarePlan:
    existing = session.execute(select(CarePlan).where(CarePlan.patient_id == patient_id)).scalar_one_or_none()
    if existing:
        existing.care_plan_json = json.dumps(care_plan)
        existing.policies_json = json.dumps(policies)
        existing.updated_at = datetime.utcnow()
        return existing
    row = CarePlan(
        patient_id=patient_id,
        care_plan_json=json.dumps(care_plan),
        policies_json=json.dumps(policies),
        updated_at=datetime.utcnow(),
    )
    session.add(row)
    return row


def get_careplan(session: Session, patient_id: str) -> Dict:
    row = session.execute(select(CarePlan).where(CarePlan.patient_id == patient_id)).scalar_one_or_none()
    if not row:
        return {}
    return {
        "care_plan": json.loads(row.care_plan_json),
        "policies": json.loads(row.policies_json),
    }
