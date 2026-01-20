from __future__ import annotations

from datetime import datetime
from typing import List

from app.agents.base import ActionProposal, Agent


class SafetyAgent(Agent):
    name = "safety"

    def propose(self, twin: dict, now: datetime) -> List[ActionProposal]:
        state = twin.get("state", {})
        policies = twin.get("policies", {})
        threshold = policies.get("escalation_thresholds", {}).get("wandering_risk_proxy", 0.7)
        proposals: List[ActionProposal] = []
        if state.get("wandering_risk_proxy", 0.0) > 0.5:
            proposals.append(
                ActionProposal(
                    action_type="PROMPT_PATIENT",
                    content="Safety check: please stay inside and let us know if you need help.",
                    rationale="Wandering risk proxy elevated",
                    urgency="med",
                    risk=0.3,
                    required_provenance="documented",
                    cooldown_key="safety:nudge",
                )
            )
        if state.get("wandering_risk_proxy", 0.0) > threshold:
            proposals.append(
                ActionProposal(
                    action_type="NOTIFY_CAREGIVER",
                    content="Escalation: wandering risk above threshold. Please check in.",
                    rationale="Policy escalation threshold exceeded",
                    urgency="high",
                    risk=0.4,
                    required_provenance="documented",
                    cooldown_key="safety:escalate",
                )
            )
        return proposals
