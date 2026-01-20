from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal, init_db
from app.logging_conf import configure_logging
from app.models import Action, Event
from app.schemas import (
    ActionOutcome,
    ActionOut,
    CarePlanPayload,
    DashboardOut,
    EventCreate,
    EventOut,
    OrchestrateResult,
    PKGFactIn,
    PKGFactOut,
    TwinState,
)
from app.services.actions import create_actions, list_actions, update_action_outcome, update_preference
from app.services.careplan import get_careplan, upsert_careplan
from app.services.estimators import summarize_trends
from app.services.orchestrator import orchestrate
from app.services.pkg import redact_sensitive_fields, retrieve_facts, upsert_fact
from app.services.twin import get_snapshot_history, latest_snapshot, replay_and_update
from app.scheduler.runner import start_scheduler

configure_logging(settings.log_level)

app = FastAPI(title="Patient Digital Twin")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def startup() -> None:
    init_db()
    start_scheduler()


@app.post("/events", response_model=EventOut)
def post_event(payload: EventCreate, db: Session = Depends(get_db)) -> EventOut:
    if payload.event_type.value == "REMINDER_RESPONSE":
        if payload.payload.get("response") not in {"accepted", "ignored", "rejected"}:
            raise HTTPException(status_code=400, detail="Invalid reminder response")
    if payload.event_type.value == "ACTIVITY":
        if payload.payload.get("kind") not in {"pacing", "walking", "sleep", "meal"}:
            raise HTTPException(status_code=400, detail="Invalid activity kind")
    if payload.event_type.value == "SAFETY":
        if payload.payload.get("kind") not in {"door_open", "stove_on", "fall_risk_proxy"}:
            raise HTTPException(status_code=400, detail="Invalid safety kind")
    if payload.event_type.value == "CHECKIN":
        if payload.payload.get("mood") not in {"calm", "anxious", "agitated"}:
            raise HTTPException(status_code=400, detail="Invalid mood")
    event = Event(
        patient_id=payload.patient_id,
        timestamp=payload.timestamp,
        event_type=payload.event_type.value,
        source=payload.source,
        payload_json=json.dumps(payload.payload),
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return EventOut(
        id=event.id,
        patient_id=event.patient_id,
        timestamp=event.timestamp,
        event_type=payload.event_type,
        source=event.source,
        payload=payload.payload,
        created_at=event.created_at,
    )


@app.get("/events", response_model=List[EventOut])
def get_events(
    patient_id: str,
    since: Optional[datetime] = None,
    until: Optional[datetime] = None,
    limit: int = Query(100, le=500),
    cursor: Optional[int] = None,
    db: Session = Depends(get_db),
) -> List[EventOut]:
    query = select(Event).where(Event.patient_id == patient_id)
    if since:
        query = query.where(Event.timestamp >= since)
    if until:
        query = query.where(Event.timestamp <= until)
    if cursor:
        query = query.where(Event.id < cursor)
    rows = (
        db.execute(query.order_by(Event.timestamp.desc()).limit(limit))
        .scalars()
        .all()
    )
    return [
        EventOut(
            id=row.id,
            patient_id=row.patient_id,
            timestamp=row.timestamp,
            event_type=row.event_type,
            source=row.source,
            payload=json.loads(row.payload_json),
            created_at=row.created_at,
        )
        for row in rows
    ]


@app.get("/twin/{patient_id}")
def get_twin(patient_id: str, db: Session = Depends(get_db)) -> dict:
    snapshot = latest_snapshot(db, patient_id)
    if not snapshot:
        raise HTTPException(status_code=404, detail="No snapshot")
    return {
        "patient_id": patient_id,
        "snapshot_time": snapshot.snapshot_time,
        "state": json.loads(snapshot.state_json),
        "pkg": json.loads(snapshot.pkg_json),
        "care_plan": json.loads(snapshot.care_plan_json),
        "policies": json.loads(snapshot.policies_json),
        "version": snapshot.version,
    }


@app.get("/twin/{patient_id}/history")
def get_twin_history(patient_id: str, limit: int = 10, db: Session = Depends(get_db)) -> list:
    snapshots = get_snapshot_history(db, patient_id, limit)
    return [
        {
            "snapshot_time": snap.snapshot_time,
            "state": json.loads(snap.state_json),
            "version": snap.version,
        }
        for snap in snapshots
    ]


@app.post("/pkg/{patient_id}/facts", response_model=PKGFactOut)
def add_fact(patient_id: str, fact: PKGFactIn, db: Session = Depends(get_db)) -> PKGFactOut:
    row = upsert_fact(
        db,
        patient_id=patient_id,
        fact_key=fact.fact_key,
        fact=fact.fact,
        provenance=fact.provenance,
        allow_caregiver_confirmed=True,
    )
    db.commit()
    return PKGFactOut(
        fact_key=row.fact_key,
        fact=json.loads(row.fact_json),
        provenance=row.provenance,
        updated_at=row.updated_at,
    )


@app.get("/pkg/{patient_id}/facts")
def list_facts(
    patient_id: str,
    min_provenance: str = "documented",
    role: str = "caregiver",
    db: Session = Depends(get_db),
) -> dict:
    facts = retrieve_facts(db, patient_id, min_provenance)
    return {"facts": redact_sensitive_fields(facts, role)}


@app.post("/careplan/{patient_id}")
def upsert_plan(patient_id: str, payload: CarePlanPayload, db: Session = Depends(get_db)) -> dict:
    row = upsert_careplan(db, patient_id, payload.care_plan.model_dump(), payload.policies.model_dump())
    db.commit()
    return {"patient_id": row.patient_id, "updated_at": row.updated_at}


@app.post("/orchestrate/{patient_id}", response_model=OrchestrateResult)
def orchestrate_patient(
    patient_id: str,
    now: Optional[datetime] = None,
    db: Session = Depends(get_db),
) -> OrchestrateResult:
    now = now or datetime.utcnow()
    plan_payload = get_careplan(db, patient_id)
    facts = retrieve_facts(db, patient_id, "documented")
    twin = {
        "state": {},
        "pkg": {"facts": facts},
        "care_plan": plan_payload.get("care_plan", {}),
        "policies": plan_payload.get("policies", {}),
    }
    snapshot = replay_and_update(db, patient_id, twin["pkg"], twin["care_plan"], twin["policies"], now)
    twin["state"] = json.loads(snapshot.state_json)

    hour_ago = now - timedelta(hours=1)
    day_ago = now - timedelta(days=1)
    prompt_counts = {
        "hour": db.execute(
            select(func.count())
            .select_from(Action)
            .where(
                Action.patient_id == patient_id,
                Action.action_type == "PROMPT_PATIENT",
                Action.timestamp >= hour_ago,
            )
        ).scalar_one(),
        "day": db.execute(
            select(func.count())
            .select_from(Action)
            .where(
                Action.patient_id == patient_id,
                Action.action_type == "PROMPT_PATIENT",
                Action.timestamp >= day_ago,
            )
        ).scalar_one(),
    }
    proposals = orchestrate(twin, now, prompt_counts)
    action_rows = create_actions(db, patient_id, [p.__dict__ for p in proposals], "orchestrator")
    db.commit()
    return OrchestrateResult(
        actions=[
            ActionOut(
                id=row.id,
                patient_id=row.patient_id,
                timestamp=row.timestamp,
                action_type=row.action_type,
                content=row.content,
                status=row.status,
                decided_by=row.decided_by,
                metadata=json.loads(row.metadata_json),
            )
            for row in action_rows
        ]
    )


@app.get("/actions", response_model=List[ActionOut])
def get_actions(patient_id: str, limit: int = 20, db: Session = Depends(get_db)) -> List[ActionOut]:
    rows = list_actions(db, patient_id, limit)
    return [
        ActionOut(
            id=row.id,
            patient_id=row.patient_id,
            timestamp=row.timestamp,
            action_type=row.action_type,
            content=row.content,
            status=row.status,
            decided_by=row.decided_by,
            metadata=json.loads(row.metadata_json),
        )
        for row in rows
    ]


@app.post("/actions/{action_id}/outcome")
def post_action_outcome(action_id: int, payload: ActionOutcome, db: Session = Depends(get_db)) -> dict:
    row = update_action_outcome(db, action_id, payload.status, payload.model_dump(exclude_none=True))
    if not row:
        raise HTTPException(status_code=404, detail="Action not found")
    delta = 1 if payload.status == "accepted" else -1
    update_preference(db, row.patient_id, row.action_type, delta)
    db.commit()
    return {"id": row.id, "status": row.status}


@app.get("/dashboard/{patient_id}", response_model=DashboardOut)
def get_dashboard(patient_id: str, db: Session = Depends(get_db)) -> DashboardOut:
    snapshot = latest_snapshot(db, patient_id)
    if not snapshot:
        raise HTTPException(status_code=404, detail="No snapshot")
    state = TwinState(**json.loads(snapshot.state_json))
    since = datetime.utcnow() - timedelta(hours=24)
    alerts = (
        db.execute(
            select(Action)
            .where(Action.patient_id == patient_id, Action.timestamp >= since)
            .order_by(Action.timestamp.desc())
        )
        .scalars()
        .all()
    )
    daily_summary = "No summary generated yet."
    for action in alerts:
        if action.action_type == "LOG_NOTE":
            daily_summary = action.content
            break
    return DashboardOut(
        twin_state=state,
        last_24h_alerts=[{"content": action.content, "type": action.action_type} for action in alerts[:10]],
        daily_summary=daily_summary,
        trend_metrics=summarize_trends(state),
    )


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/metrics")
def metrics(db: Session = Depends(get_db)) -> dict:
    event_count = db.execute(select(func.count()).select_from(Event)).scalar_one()
    action_count = db.execute(select(func.count()).select_from(Action)).scalar_one()
    return {"events": event_count, "actions": action_count}
