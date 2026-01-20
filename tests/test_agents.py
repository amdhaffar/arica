from datetime import datetime

from app.agents.routine_agent import RoutineAgent


def test_routine_agent_proposes_task():
    agent = RoutineAgent()
    twin = {
        "care_plan": {"tasks": [{"id": "stretch", "title": "Stretch", "reminder_hours": [9]}]},
        "state": {"routine_reliability": 0.4},
    }
    proposals = agent.propose(twin, datetime(2024, 1, 1, 9, 0))
    assert proposals
