from __future__ import annotations

import json
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import select, func

from app.config import settings
from app.db import SessionLocal
from app.models import Action, CarePlan
from app.services.actions import create_actions
from app.services.careplan import get_careplan
from app.services.orchestrator import orchestrate
from app.services.pkg import retrieve_facts
from app.services.twin import replay_and_update


def run_cycle() -> None:
    with SessionLocal() as session:
        patient_ids = session.execute(select(CarePlan.patient_id)).scalars().all()
        for patient_id in patient_ids:
            now = datetime.utcnow()
            plan = get_careplan(session, patient_id)
            facts = retrieve_facts(session, patient_id, "documented")
            twin = {
                "state": {},
                "pkg": {"facts": facts},
                "care_plan": plan.get("care_plan", {}),
                "policies": plan.get("policies", {}),
            }
            snapshot = replay_and_update(
                session,
                patient_id,
                pkg=twin["pkg"],
                care_plan=twin["care_plan"],
                policies=twin["policies"],
                now=now,
            )
            twin["state"] = snapshot.state_json and json.loads(snapshot.state_json)
            hour_ago = now - timedelta(hours=1)
            day_ago = now - timedelta(days=1)
            prompt_counts = {
                "hour": session.execute(
                    select(func.count())
                    .select_from(Action)
                    .where(
                        Action.patient_id == patient_id,
                        Action.action_type == "PROMPT_PATIENT",
                        Action.timestamp >= hour_ago,
                    )
                ).scalar_one(),
                "day": session.execute(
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
            if proposals:
                create_actions(session, patient_id, [p.__dict__ for p in proposals], "scheduler")
        session.commit()


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    scheduler.add_job(run_cycle, "interval", seconds=settings.scheduler_interval_seconds)
    scheduler.start()
    return scheduler
