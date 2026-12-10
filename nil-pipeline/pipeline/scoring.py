"""Brand-athlete fit scoring: hard filters first, then a weighted 0-100 score.

Weights are guesses until you have outcome data. Once a few hundred pitches
have outcomes logged, fit a logistic regression on the components and
replace WEIGHTS with learned values.
"""
from __future__ import annotations

import math
from typing import Callable, Optional

from .models import Athlete, Brand, ScoredPair

WEIGHTS = {"overlap": .35, "engagement": .20, "fit": .15,
           "likelihood": .15, "value": .15}

# Categories most school/state NIL policies prohibit. Check your state's rules.
PROHIBITED_CATEGORIES = {"alcohol", "gambling", "cannabis", "tobacco", "adult"}

MAX_LIKELIHOOD_SIGNALS = 3
TARGET_DEAL_VALUE = 5_000  # dollars; deals at or above this score 1.0


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def tier_benchmark(followers: int) -> float:
    """Typical engagement rate for a follower tier (rough industry figures)."""
    if followers < 10_000:
        return 0.05
    if followers < 50_000:
        return 0.035
    if followers < 250_000:
        return 0.02
    return 0.012


def estimate_value(a: Athlete) -> float:
    """Very rough deal value: engaged audience x $ per engaged follower."""
    return a.followers * a.engagement_rate * 1.5


def likelihood_signals(a: Athlete, b: Brand) -> int:
    signals = 0
    if b.recent_athlete_deals > 0:
        signals += 1
    if b.local_to and (b.local_to.lower() in a.school.lower()
                       or b.local_to.lower() in {"wisconsin", "milwaukee"}):
        signals += 1
    if set(a.interests) & set(b.interests):
        signals += 1
    return signals


def heuristic_fit(a: Athlete, b: Brand) -> tuple[int, str]:
    """Offline stand-in for the LLM fit rating (1-5). Replaced by
    agents.llm_fit when an API key is set."""
    shared = set(a.interests) & set(b.interests)
    rating = 1 + min(len(shared) * 2, 4)
    reason = (f"Shared interests: {', '.join(sorted(shared))}." if shared
              else "No shared interest areas.")
    return rating, reason


def hard_filter(a: Athlete, b: Brand,
                recently_contacted: set[tuple[str, str]]) -> Optional[str]:
    if b.category.lower() in PROHIBITED_CATEGORIES:
        return f"Prohibited category: {b.category}"
    conflicts = set(a.existing_sponsors) & set(b.competitor_of)
    if conflicts:
        return f"Conflicts with existing sponsor: {', '.join(conflicts)}"
    if (a.id, b.id) in recently_contacted:
        return "Contacted in the last 90 days"
    return None


def score_pair(a: Athlete, b: Brand,
               fit_fn: Callable[[Athlete, Brand], tuple[int, str]] = heuristic_fit,
               recently_contacted: Optional[set[tuple[str, str]]] = None) -> ScoredPair:
    base = dict(athlete_id=a.id, brand_id=b.id,
                athlete_name=a.name, brand_name=b.name)
    reason = hard_filter(a, b, recently_contacted or set())
    if reason:
        return ScoredPair(**base, score=None, filtered_reason=reason)

    fit_rating, fit_reason = fit_fn(a, b)
    components = {
        "overlap": cosine(a.demo_vector(), b.demo_vector()),
        "engagement": min(a.engagement_rate / tier_benchmark(a.followers), 2) / 2,
        "fit": (fit_rating - 1) / 4,
        "likelihood": likelihood_signals(a, b) / MAX_LIKELIHOOD_SIGNALS,
        "value": min(estimate_value(a) / TARGET_DEAL_VALUE, 1),
    }
    total = round(sum(WEIGHTS[k] * v for k, v in components.items()) * 100)
    return ScoredPair(**base, score=total,
                      components={k: round(v, 3) for k, v in components.items()},
                      fit_reasoning=fit_reason)
