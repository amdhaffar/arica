from __future__ import annotations

import json
from datetime import datetime
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PKGFact

PROVENANCE_ORDER = ["unknown", "inferred", "documented", "caregiver_confirmed"]


def _provenance_rank(level: str) -> int:
    return PROVENANCE_ORDER.index(level)


def upsert_fact(
    session: Session,
    patient_id: str,
    fact_key: str,
    fact: Dict,
    provenance: str,
    allow_caregiver_confirmed: bool,
) -> PKGFact:
    if provenance == "caregiver_confirmed" and not allow_caregiver_confirmed:
        raise ValueError("caregiver_confirmed provenance requires caregiver confirmation")
    existing = session.execute(
        select(PKGFact).where(PKGFact.patient_id == patient_id, PKGFact.fact_key == fact_key)
    ).scalar_one_or_none()
    payload = json.dumps(fact)
    if existing:
        existing.fact_json = payload
        existing.provenance = provenance
        existing.updated_at = datetime.utcnow()
        return existing
    fact_row = PKGFact(
        patient_id=patient_id,
        fact_key=fact_key,
        fact_json=payload,
        provenance=provenance,
        updated_at=datetime.utcnow(),
    )
    session.add(fact_row)
    return fact_row


def retrieve_facts(session: Session, patient_id: str, min_provenance: str) -> List[Dict]:
    min_rank = _provenance_rank(min_provenance)
    rows = session.execute(select(PKGFact).where(PKGFact.patient_id == patient_id)).scalars().all()
    output = []
    for row in rows:
        if _provenance_rank(row.provenance) >= min_rank:
            output.append({
                "fact_key": row.fact_key,
                "fact": json.loads(row.fact_json),
                "provenance": row.provenance,
                "updated_at": row.updated_at,
            })
    return output


def redact_sensitive_fields(facts: List[Dict], role: str) -> List[Dict]:
    redacted = []
    for fact in facts:
        fact_copy = dict(fact)
        if role == "patient":
            content = dict(fact_copy["fact"])
            for key in ["contact", "phone", "email"]:
                if key in content:
                    content[key] = "[redacted]"
            fact_copy["fact"] = content
        redacted.append(fact_copy)
    return redacted
