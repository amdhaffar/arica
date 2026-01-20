from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List


@dataclass(frozen=True)
class ActionProposal:
    action_type: str
    content: str
    rationale: str
    urgency: str
    risk: float
    required_provenance: str
    cooldown_key: str


class Agent:
    name: str = "base"

    def propose(self, twin: dict, now: datetime) -> List[ActionProposal]:
        raise NotImplementedError
