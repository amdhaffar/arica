from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class EventType(str, Enum):
    REMINDER_RESPONSE = "REMINDER_RESPONSE"
    ACTIVITY = "ACTIVITY"
    SAFETY = "SAFETY"
    CAREGIVER_NOTE = "CAREGIVER_NOTE"
    CHECKIN = "CHECKIN"


class ReminderResponse(str, Enum):
    accepted = "accepted"
    ignored = "ignored"
    rejected = "rejected"


class EventPayload(BaseModel):
    data: Dict[str, Any]


class EventCreate(BaseModel):
    patient_id: str
    timestamp: datetime
    event_type: EventType
    source: str
    payload: Dict[str, Any]


class EventOut(BaseModel):
    id: int
    patient_id: str
    timestamp: datetime
    event_type: EventType
    source: str
    payload: Dict[str, Any]
    created_at: datetime


class TwinState(BaseModel):
    orientation_confidence: float = 0.5
    agitation_risk: float = 0.3
    routine_reliability: float = 0.5
    prompt_tolerance: float = 0.6
    wandering_risk_proxy: float = 0.2


class PKGFactIn(BaseModel):
    fact_key: str
    fact: Dict[str, Any]
    provenance: str = Field(..., description="caregiver_confirmed|documented|inferred|unknown")


class PKGFactOut(PKGFactIn):
    updated_at: datetime


class CarePlanIn(BaseModel):
    tasks: List[Dict[str, Any]]
    quiet_hours: Dict[str, str]
    escalation_contacts: List[Dict[str, Any]]


class PoliciesIn(BaseModel):
    max_prompts_per_hour: int
    max_prompts_per_day: int
    escalation_thresholds: Dict[str, float]
    hallucination_guard: bool = True


class CarePlanPayload(BaseModel):
    care_plan: CarePlanIn
    policies: PoliciesIn


class ActionProposal(BaseModel):
    action_type: str
    content: str
    rationale: str
    urgency: str
    risk: float
    required_provenance: str
    cooldown_key: str


class ActionOut(BaseModel):
    id: int
    patient_id: str
    timestamp: datetime
    action_type: str
    content: str
    status: str
    decided_by: str
    metadata: Dict[str, Any]


class ActionOutcome(BaseModel):
    status: str
    caregiver_ack: Optional[bool] = None
    resolved: Optional[bool] = None


class DashboardOut(BaseModel):
    twin_state: TwinState
    last_24h_alerts: List[Dict[str, Any]]
    daily_summary: str
    trend_metrics: Dict[str, float]


class OrchestrateResult(BaseModel):
    actions: List[ActionOut]
