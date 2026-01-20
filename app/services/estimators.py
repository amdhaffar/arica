from __future__ import annotations

from datetime import datetime, time
from typing import Dict, Iterable

from app.schemas import EventType, TwinState


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def is_night(ts: datetime) -> bool:
    return ts.time() < time(6, 0) or ts.time() > time(21, 0)


def update_state(current: TwinState, events: Iterable[dict]) -> TwinState:
    state = TwinState(**current.model_dump())
    for event in events:
        etype = event["event_type"]
        payload = event["payload"]
        ts = event["timestamp"]
        if etype == EventType.ACTIVITY.value:
            kind = payload.get("kind")
            intensity = float(payload.get("intensity", 0.0))
            if kind == "pacing":
                state.agitation_risk += 0.1 * intensity
                state.wandering_risk_proxy += 0.05 * intensity
            if kind == "sleep":
                state.agitation_risk -= 0.1 * intensity
                state.prompt_tolerance += 0.05
                state.orientation_confidence += 0.05
            if kind == "walking":
                state.routine_reliability += 0.05
        elif etype == EventType.REMINDER_RESPONSE.value:
            response = payload.get("response")
            if response == "rejected":
                state.agitation_risk += 0.1
                state.prompt_tolerance -= 0.15
            elif response == "ignored":
                state.prompt_tolerance -= 0.08
            elif response == "accepted":
                state.routine_reliability += 0.05
                state.prompt_tolerance += 0.05
        elif etype == EventType.CHECKIN.value:
            mood = payload.get("mood")
            if mood == "calm":
                state.agitation_risk -= 0.1
                state.orientation_confidence += 0.05
            elif mood == "agitated":
                state.agitation_risk += 0.12
        elif etype == EventType.SAFETY.value:
            kind = payload.get("kind")
            level = float(payload.get("level", 0.0))
            if kind == "door_open":
                state.wandering_risk_proxy += 0.15 * level
            if kind == "fall_risk_proxy":
                state.agitation_risk += 0.05 * level
        if is_night(ts):
            state.agitation_risk += 0.03
            if etype == EventType.ACTIVITY.value and payload.get("kind") == "pacing":
                state.wandering_risk_proxy += 0.07

        state.orientation_confidence = clamp(state.orientation_confidence * 0.98)
        state.agitation_risk = clamp(state.agitation_risk)
        state.routine_reliability = clamp(state.routine_reliability)
        state.prompt_tolerance = clamp(state.prompt_tolerance)
        state.wandering_risk_proxy = clamp(state.wandering_risk_proxy * 0.99)
    return state


def summarize_trends(state: TwinState) -> Dict[str, float]:
    return {
        "agitation_risk": state.agitation_risk,
        "routine_reliability": state.routine_reliability,
        "prompt_tolerance": state.prompt_tolerance,
        "wandering_risk_proxy": state.wandering_risk_proxy,
    }
