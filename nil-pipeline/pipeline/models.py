"""Typed data models shared by every stage of the pipeline."""
from __future__ import annotations

import csv
import json
from datetime import date, timedelta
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
    city: str = ""
    state: str = ""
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
    contact_name: str = ""
    contact_email: str = ""     # where approved pitches are sent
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


def iso_week(d: Optional[date] = None) -> str:
    """ISO week label, e.g. '2026-W50'. Part of the outreach idempotency key."""
    y, w, _ = (d or date.today()).isocalendar()
    return f"{y}-W{w:02d}"


def outreach_key(athlete_id: str, brand_id: str, week: str) -> str:
    return f"{athlete_id}:{brand_id}:{week}"


class Pitch(BaseModel):
    athlete_id: str
    brand_id: str
    subject: str
    body: str
    week: str = Field(default_factory=iso_week)
    status: str = "pending_review"  # pending_review | approved | rejected | sent

    @property
    def key(self) -> str:
        """Idempotency key: one pitch per (athlete, brand, week)."""
        return outreach_key(self.athlete_id, self.brand_id, self.week)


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


def load_recently_contacted(path: Path, days: int = 90,
                            today: Optional[date] = None) -> set[tuple[str, str]]:
    """(athlete_id, brand_id) pairs contacted within the last `days` days.

    Reads a CSV with columns athlete_id, brand_id, contacted_on (YYYY-MM-DD).
    A missing file means no contact history.
    """
    if not path.exists():
        return set()
    cutoff = (today or date.today()) - timedelta(days=days)
    with open(path, newline="") as f:
        return {(r["athlete_id"], r["brand_id"]) for r in csv.DictReader(f)
                if date.fromisoformat(r["contacted_on"]) >= cutoff}


class NilRules(BaseModel):
    """Prohibited brand categories: a default list plus additions by state and school."""
    default: set[str] = Field(default_factory=set)
    by_state: dict[str, set[str]] = Field(default_factory=dict)
    by_school: dict[str, set[str]] = Field(default_factory=dict)

    def prohibited_for(self, a: Athlete) -> set[str]:
        lookup = lambda table, name: {c.lower() for k, v in table.items()
                                      if k.lower() == name.lower() for c in v}
        return ({c.lower() for c in self.default}
                | lookup(self.by_state, a.state) | lookup(self.by_school, a.school))


def load_rules(path: Path) -> NilRules:
    return NilRules(**json.loads(path.read_text())["prohibited_categories"])
