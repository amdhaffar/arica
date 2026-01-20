from __future__ import annotations

import json
from datetime import datetime
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Action, PreferenceScore


def create_actions(
    session: Session,
    patient_id: str,
    proposals: List[Dict],
    decided_by: str,
) -> List[Action]:
    rows = []
    now = datetime.utcnow()
    for proposal in proposals:
        row = Action(
            patient_id=patient_id,
            timestamp=now,
            action_type=proposal["action_type"],
            content=proposal["content"],
            status="pending",
            decided_by=decided_by,
            metadata_json=json.dumps({"rationale": proposal["rationale"], "urgency": proposal["urgency"], "risk": proposal["risk"]}),
        )
        session.add(row)
        rows.append(row)
    return rows


def list_actions(session: Session, patient_id: str, limit: int) -> List[Action]:
    return (
        session.execute(
            select(Action)
            .where(Action.patient_id == patient_id)
            .order_by(Action.timestamp.desc())
            .limit(limit)
        )
        .scalars()
        .all()
    )


def update_action_outcome(session: Session, action_id: int, status: str, metadata: Dict) -> Action | None:
    row = session.execute(select(Action).where(Action.id == action_id)).scalar_one_or_none()
    if not row:
        return None
    row.status = status
    payload = json.loads(row.metadata_json)
    payload.update(metadata)
    row.metadata_json = json.dumps(payload)
    return row


def update_preference(session: Session, patient_id: str, action_key: str, delta: int) -> None:
    existing = session.execute(
        select(PreferenceScore).where(
            PreferenceScore.patient_id == patient_id,
            PreferenceScore.action_key == action_key,
        )
    ).scalar_one_or_none()
    if existing:
        existing.score += delta
        existing.updated_at = datetime.utcnow()
    else:
        session.add(
            PreferenceScore(
                patient_id=patient_id,
                action_key=action_key,
                score=delta,
                updated_at=datetime.utcnow(),
            )
        )


def get_preference_boosts(session: Session, patient_id: str) -> Dict[str, int]:
    rows = session.execute(select(PreferenceScore).where(PreferenceScore.patient_id == patient_id)).scalars().all()
    return {row.action_key: row.score for row in rows}
