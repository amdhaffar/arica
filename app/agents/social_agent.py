from __future__ import annotations

from datetime import datetime
from typing import List

from app.agents.base import ActionProposal, Agent


class SocialAgent(Agent):
    name = "social"

    def propose(self, twin: dict, now: datetime) -> List[ActionProposal]:
        state = twin.get("state", {})
        proposals: List[ActionProposal] = []
        if state.get("prompt_tolerance", 0.0) > 0.4:
            proposals.append(
                ActionProposal(
                    action_type="PROMPT_PATIENT",
                    content="Would you like to call Anna Demo or share a memory today?",
                    rationale="Encourage social touchpoint when tolerance allows",
                    urgency="low",
                    risk=0.2,
                    required_provenance="documented",
                    cooldown_key="social:call",
                )
            )
        return proposals
