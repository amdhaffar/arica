from __future__ import annotations

from datetime import datetime
from typing import List

from app.agents.base import ActionProposal, Agent


class MemoryAgent(Agent):
    name = "memory"

    def propose(self, twin: dict, now: datetime) -> List[ActionProposal]:
        pkg = twin.get("pkg", {})
        facts = pkg.get("facts", [])
        proposals: List[ActionProposal] = []
        for fact in facts[:2]:
            content = f"Memory cue: {fact['fact'].get('label', 'A familiar detail')}"
            proposals.append(
                ActionProposal(
                    action_type="PROMPT_PATIENT",
                    content=content,
                    rationale="Support orientation with trusted facts",
                    urgency="low",
                    risk=0.1,
                    required_provenance=fact.get("provenance", "unknown"),
                    cooldown_key=f"memory:{fact['fact_key']}",
                )
            )
        return proposals
