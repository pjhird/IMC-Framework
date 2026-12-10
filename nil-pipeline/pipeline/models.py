"""Typed data models shared by every stage of the pipeline."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


def _split(value: str) -> list[str]:
    return [v.strip() for v in (value or "").split(";") if v.strip()]


class Athlete(BaseModel):
    id: str
    name: str
    sport: str
    school: str
    followers: int
    engagement_rate: float
    age_18_24: float
    age_25_34: float
    female_pct: float
    midwest_pct: float
    interests: list[str] = Field(default_factory=list)
    existing_sponsors: list[str] = Field(default_factory=list)
    persona: str = ""

    def demo_vector(self) -> list[float]:
        return [self.age_18_24, self.age_25_34, self.female_pct, self.midwest_pct]


class Brand(BaseModel):
    id: str
    name: str
    category: str
    hq_region: str
    target_18_24: float
    target_25_34: float
    target_female_pct: float
    target_midwest_pct: float
    interests: list[str] = Field(default_factory=list)
    competitor_of: list[str] = Field(default_factory=list)
    recent_athlete_deals: int = 0
    local_to: str = ""
    values: str = ""

    def demo_vector(self) -> list[float]:
        return [self.target_18_24, self.target_25_34,
                self.target_female_pct, self.target_midwest_pct]


class ScoredPair(BaseModel):
    athlete_id: str
    brand_id: str
    athlete_name: str
    brand_name: str
    score: Optional[int]            # None = filtered out
    components: dict[str, float] = Field(default_factory=dict)
    filtered_reason: Optional[str] = None
    fit_reasoning: str = ""


class Pitch(BaseModel):
    athlete_id: str
    brand_id: str
    subject: str
    body: str
    status: str = "pending_review"  # pending_review | approved | rejected | sent


def load_athletes(path: Path) -> list[Athlete]:
    with open(path, newline="") as f:
        return [Athlete(**{**row,
                           "interests": _split(row["interests"]),
                           "existing_sponsors": _split(row["existing_sponsors"])})
                for row in csv.DictReader(f)]


def load_brands(path: Path) -> list[Brand]:
    with open(path, newline="") as f:
        return [Brand(**{**row,
                         "interests": _split(row["interests"]),
                         "competitor_of": _split(row["competitor_of"])})
                for row in csv.DictReader(f)]
