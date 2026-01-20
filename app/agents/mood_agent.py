from __future__ import annotations

from datetime import datetime
from typing import List

from app.agents.base import ActionProposal, Agent


class MoodAgent(Agent):
    name = "mood"

    def propose(self, twin: dict, now: datetime) -> List[ActionProposal]:
        state = twin.get("state", {})
        proposals: List[ActionProposal] = []
        if state.get("agitation_risk", 0.0) > 0.6:
            content = (
                "I'm here with you. Would you like to sit together or have a warm drink?"
            )
            proposals.append(
                ActionProposal(
                    action_type="PROMPT_PATIENT",
                    content=content,
                    rationale="De-escalation when agitation risk is high",
                    urgency="med",
                    risk=0.2,
                    required_provenance="documented",
                    cooldown_key="mood:deescalate",
                )
            )
        return proposals
