from __future__ import annotations

from datetime import datetime, time
from typing import Dict, List

from app.agents.base import ActionProposal
from app.agents.caregiver_ops_agent import CaregiverOpsAgent
from app.agents.memory_agent import MemoryAgent
from app.agents.mood_agent import MoodAgent
from app.agents.routine_agent import RoutineAgent
from app.agents.safety_agent import SafetyAgent
from app.agents.social_agent import SocialAgent

AGENTS = [
    RoutineAgent(),
    MemoryAgent(),
    MoodAgent(),
    SafetyAgent(),
    SocialAgent(),
    CaregiverOpsAgent(),
]


def within_quiet_hours(now: datetime, quiet_hours: Dict[str, str]) -> bool:
    start = quiet_hours.get("start", "21:00")
    end = quiet_hours.get("end", "06:00")
    start_t = time.fromisoformat(start)
    end_t = time.fromisoformat(end)
    if start_t < end_t:
        return start_t <= now.time() <= end_t
    return now.time() >= start_t or now.time() <= end_t


def provenance_ok(required: str, available: str) -> bool:
    order = ["unknown", "inferred", "documented", "caregiver_confirmed"]
    return order.index(available) >= order.index(required)


def orchestrate(twin: Dict, now: datetime, prompt_counts: Dict[str, int]) -> List[ActionProposal]:
    proposals: List[ActionProposal] = []
    for agent in AGENTS:
        proposals.extend(agent.propose(twin, now))

    quiet_hours = twin.get("care_plan", {}).get("quiet_hours", {"start": "21:00", "end": "06:00"})
    max_per_hour = twin.get("policies", {}).get("max_prompts_per_hour", 4)
    max_per_day = twin.get("policies", {}).get("max_prompts_per_day", 12)
    fatigue = 1.0 - twin.get("state", {}).get("prompt_tolerance", 0.5)

    filtered: List[ActionProposal] = []
    for proposal in proposals:
        if proposal.action_type == "PROMPT_PATIENT" and within_quiet_hours(now, quiet_hours):
            if proposal.urgency != "high":
                continue
        if proposal.action_type == "PROMPT_PATIENT":
            if prompt_counts.get("hour", 0) >= max_per_hour or prompt_counts.get("day", 0) >= max_per_day:
                continue
        if proposal.action_type == "PROMPT_PATIENT" and proposal.required_provenance:
            if not provenance_ok("documented", proposal.required_provenance):
                continue
        filtered.append(proposal)

    scored = []
    for proposal in filtered:
        base_benefit = 0.6 if proposal.action_type == "PROMPT_PATIENT" else 0.4
        utility = base_benefit - proposal.risk - (fatigue * 0.3)
        scored.append((utility, proposal))

    scored.sort(key=lambda item: item[0], reverse=True)
    top_k = [proposal for _, proposal in scored[:3]]
    return top_k
