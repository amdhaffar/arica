from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./pdt.db")
    scheduler_interval_seconds: int = int(os.getenv("SCHEDULER_INTERVAL_SECONDS", "300"))
    max_prompts_per_hour: int = int(os.getenv("MAX_PROMPTS_PER_HOUR", "4"))
    max_prompts_per_day: int = int(os.getenv("MAX_PROMPTS_PER_DAY", "12"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")


settings = Settings()
