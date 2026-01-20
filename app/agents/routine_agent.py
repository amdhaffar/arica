from __future__ import annotations

from datetime import datetime
from typing import List

from app.agents.base import ActionProposal, Agent


class RoutineAgent(Agent):
    name = "routine"

    def propose(self, twin: dict, now: datetime) -> List[ActionProposal]:
        care_plan = twin.get("care_plan", {})
        state = twin.get("state", {})
        tasks = care_plan.get("tasks", [])
        proposals: List[ActionProposal] = []
        reliability = state.get("routine_reliability", 0.5)
        for task in tasks:
            if now.hour in task.get("reminder_hours", []):
                content = f"Reminder: {task.get('title')}"
                if reliability < 0.5:
                    content += ". Small step: start with one minute."
                proposals.append(
                    ActionProposal(
                        action_type="PROMPT_PATIENT",
                        content=content,
                        rationale="Routine adherence support",
                        urgency="low",
                        risk=0.2,
                        required_provenance="documented",
                        cooldown_key=f"task:{task.get('id')}",
                    )
                )
        return proposals
