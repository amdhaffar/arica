from datetime import datetime

from app.services.orchestrator import orchestrate


def test_orchestrator_filters_quiet_hours():
    twin = {
        "state": {"prompt_tolerance": 0.8},
        "pkg": {"facts": []},
        "care_plan": {"quiet_hours": {"start": "21:00", "end": "06:00"}, "tasks": []},
        "policies": {"max_prompts_per_hour": 1, "max_prompts_per_day": 1},
    }
    now = datetime(2024, 1, 1, 23, 0)
    actions = orchestrate(twin, now, {"hour": 0, "day": 0})
    assert all(action.action_type != "PROMPT_PATIENT" for action in actions)
