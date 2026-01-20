from __future__ import annotations

from datetime import datetime
from typing import List

from app.agents.base import ActionProposal, Agent


class CaregiverOpsAgent(Agent):
    name = "caregiver_ops"

    def propose(self, twin: dict, now: datetime) -> List[ActionProposal]:
        state = twin.get("state", {})
        summary = (
            "Daily summary: agitation risk at {agitation:.2f}, wandering risk at {wandering:.2f}."
        ).format(agitation=state.get("agitation_risk", 0.0), wandering=state.get("wandering_risk_proxy", 0.0))
        return [
            ActionProposal(
                action_type="LOG_NOTE",
                content=summary,
                rationale="Daily caregiver summary",
                urgency="low",
                risk=0.1,
                required_provenance="documented",
                cooldown_key="caregiver_ops:summary",
            )
        ]
