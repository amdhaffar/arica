from datetime import datetime

from app.schemas import TwinState
from app.services.estimators import update_state


def test_state_clamping():
    state = TwinState(orientation_confidence=1.2, agitation_risk=1.5, routine_reliability=-0.2, prompt_tolerance=2.0, wandering_risk_proxy=-1.0)
    events = [
        {"event_type": "ACTIVITY", "payload": {"kind": "pacing", "intensity": 1.0}, "timestamp": datetime.utcnow()},
    ]
    updated = update_state(state, events)
    assert 0.0 <= updated.orientation_confidence <= 1.0
    assert 0.0 <= updated.agitation_risk <= 1.0
    assert 0.0 <= updated.routine_reliability <= 1.0
    assert 0.0 <= updated.prompt_tolerance <= 1.0
    assert 0.0 <= updated.wandering_risk_proxy <= 1.0
