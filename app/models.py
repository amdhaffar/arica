from __future__ import annotations

from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text, Index

from app.db import Base


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String, index=True, nullable=False)
    timestamp = Column(DateTime, index=True, nullable=False)
    event_type = Column(String, nullable=False)
    source = Column(String, nullable=False)
    payload_json = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


Index("ix_events_patient_time", Event.patient_id, Event.timestamp)


class TwinSnapshot(Base):
    __tablename__ = "twin_snapshots"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String, index=True, nullable=False)
    snapshot_time = Column(DateTime, nullable=False)
    state_json = Column(Text, nullable=False)
    pkg_json = Column(Text, nullable=False)
    care_plan_json = Column(Text, nullable=False)
    policies_json = Column(Text, nullable=False)
    version = Column(Integer, nullable=False)


Index("ix_twin_patient_time", TwinSnapshot.patient_id, TwinSnapshot.snapshot_time)


class Action(Base):
    __tablename__ = "actions"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String, index=True, nullable=False)
    timestamp = Column(DateTime, nullable=False)
    action_type = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    status = Column(String, nullable=False)
    decided_by = Column(String, nullable=False)
    metadata_json = Column(Text, nullable=False)


Index("ix_actions_patient_time", Action.patient_id, Action.timestamp)


class PKGFact(Base):
    __tablename__ = "pkg_facts"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String, index=True, nullable=False)
    fact_key = Column(String, nullable=False)
    fact_json = Column(Text, nullable=False)
    provenance = Column(String, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


Index("ix_pkg_patient_key", PKGFact.patient_id, PKGFact.fact_key)


class CarePlan(Base):
    __tablename__ = "care_plans"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String, index=True, nullable=False, unique=True)
    care_plan_json = Column(Text, nullable=False)
    policies_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class PreferenceScore(Base):
    __tablename__ = "preference_scores"

    id = Column(Integer, primary_key=True)
    patient_id = Column(String, index=True, nullable=False)
    action_key = Column(String, nullable=False)
    score = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


Index("ix_pref_patient_action", PreferenceScore.patient_id, PreferenceScore.action_key)
