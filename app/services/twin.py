from __future__ import annotations

import json
from datetime import datetime
from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Event, TwinSnapshot
from app.schemas import TwinState
from app.services.estimators import update_state


def load_events(
    session: Session,
    patient_id: str,
    since: datetime | None = None,
    until: datetime | None = None,
    limit: int = 500,
) -> List[Dict]:
    query = select(Event).where(Event.patient_id == patient_id)
    if since:
        query = query.where(Event.timestamp >= since)
    if until:
        query = query.where(Event.timestamp <= until)
    query = query.order_by(Event.timestamp.asc()).limit(limit)
    rows = session.execute(query).scalars().all()
    return [
        {
            "event_type": row.event_type,
            "payload": json.loads(row.payload_json),
            "timestamp": row.timestamp,
        }
        for row in rows
    ]


def latest_snapshot(session: Session, patient_id: str) -> TwinSnapshot | None:
    return (
        session.execute(
            select(TwinSnapshot)
            .where(TwinSnapshot.patient_id == patient_id)
            .order_by(TwinSnapshot.snapshot_time.desc())
        )
        .scalars()
        .first()
    )


def build_snapshot(
    session: Session,
    patient_id: str,
    state: TwinState,
    pkg: Dict,
    care_plan: Dict,
    policies: Dict,
    now: datetime,
) -> TwinSnapshot:
    previous = latest_snapshot(session, patient_id)
    version = previous.version + 1 if previous else 1
    snapshot = TwinSnapshot(
        patient_id=patient_id,
        snapshot_time=now,
        state_json=json.dumps(state.model_dump()),
        pkg_json=json.dumps(pkg),
        care_plan_json=json.dumps(care_plan),
        policies_json=json.dumps(policies),
        version=version,
    )
    session.add(snapshot)
    return snapshot


def replay_and_update(
    session: Session,
    patient_id: str,
    pkg: Dict,
    care_plan: Dict,
    policies: Dict,
    now: datetime,
) -> TwinSnapshot:
    previous = latest_snapshot(session, patient_id)
    base_state = TwinState()
    since = None
    if previous:
        base_state = TwinState(**json.loads(previous.state_json))
        since = previous.snapshot_time
    events = load_events(session, patient_id, since=since, until=now, limit=1000)
    updated = update_state(base_state, events)
    return build_snapshot(session, patient_id, updated, pkg, care_plan, policies, now)


def get_snapshot_history(session: Session, patient_id: str, limit: int) -> List[TwinSnapshot]:
    return (
        session.execute(
            select(TwinSnapshot)
            .where(TwinSnapshot.patient_id == patient_id)
            .order_by(TwinSnapshot.snapshot_time.desc())
            .limit(limit)
        )
        .scalars()
        .all()
    )
