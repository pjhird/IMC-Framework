"""Brand-athlete fit scoring: hard filters first, then a weighted 0-100 score.

Weights are guesses until you have outcome data. Once a few hundred pitches
have outcomes logged, fit a logistic regression on the components and
replace WEIGHTS with learned values.
"""
from __future__ import annotations

from typing import Callable, Optional

from .models import Athlete, Brand, ScoredPair

WEIGHTS = {"overlap": .35, "engagement": .20, "fit": .15,
           "likelihood": .15, "value": .15}

# Fallback when no rules file is passed. Real runs load config/nil_rules.json,
# which can add categories per state and per school.
PROHIBITED_CATEGORIES = {"alcohol", "gambling", "cannabis", "tobacco", "adult"}

MAX_LIKELIHOOD_SIGNALS = 3
TARGET_DEAL_VALUE = 5_000  # dollars; deals at or above this score 1.0

# Average gap (in share points) between athlete audience and brand target at
# which overlap scores 0. A 0.4 gap means e.g. 30% female vs 70% female.
OVERLAP_MAX_GAP = 0.4


def audience_overlap(a: list[float], b: list[float]) -> float:
    """0-1 similarity of two demographic share vectors.

    Uses the mean absolute gap rather than cosine similarity: every share is
    positive, so cosine scored nearly every pair above 0.8 and could not tell
    a good audience match from a poor one.
    """
    gap = sum(abs(x - y) for x, y in zip(a, b)) / len(a)
    return max(0.0, 1 - gap / OVERLAP_MAX_GAP)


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
    if is_local(a, b):
        signals += 1
    if set(a.interests) & set(b.interests):
        signals += 1
    return signals


def is_local(a: Athlete, b: Brand) -> bool:
    """Brand is local to the athlete's city, state, or school."""
    place = b.local_to.strip().lower()
    return bool(place) and place in {a.city.lower(), a.state.lower(), a.school.lower()}


def heuristic_fit(a: Athlete, b: Brand) -> tuple[int, str]:
    """Offline stand-in for the LLM fit rating (1-5). Replaced by
    agents.llm_fit when an API key is set."""
    shared = set(a.interests) & set(b.interests)
    rating = 1 + min(len(shared) * 2, 4)
    reason = (f"Shared interests: {', '.join(sorted(shared))}." if shared
              else "No shared interest areas.")
    return rating, reason


def hard_filter(a: Athlete, b: Brand,
                recently_contacted: set[tuple[str, str]],
                prohibited: set[str] = PROHIBITED_CATEGORIES) -> Optional[str]:
    if b.category.lower() in {c.lower() for c in prohibited}:
        return f"Prohibited category: {b.category}"
    rivals = {c.strip().lower() for c in b.competitor_of}
    conflicts = sorted(s for s in a.existing_sponsors if s.strip().lower() in rivals)
    if conflicts:
        return f"Conflicts with existing sponsor: {', '.join(conflicts)}"
    if (a.id, b.id) in recently_contacted:
        return "Contacted in the last 90 days"
    return None


def score_pair(a: Athlete, b: Brand,
               fit_fn: Callable[[Athlete, Brand], tuple[int, str]] = heuristic_fit,
               recently_contacted: Optional[set[tuple[str, str]]] = None,
               prohibited: Optional[set[str]] = None) -> ScoredPair:
    base = dict(athlete_id=a.id, brand_id=b.id,
                athlete_name=a.name, brand_name=b.name)
    reason = hard_filter(a, b, recently_contacted or set(),
                         PROHIBITED_CATEGORIES if prohibited is None else prohibited)
    if reason:
        return ScoredPair(**base, score=None, filtered_reason=reason)

    fit_rating, fit_reason = fit_fn(a, b)
    components = {
        "overlap": audience_overlap(a.demo_vector(), b.demo_vector()),
        "engagement": min(a.engagement_rate / tier_benchmark(a.followers), 2) / 2,
        "fit": (fit_rating - 1) / 4,
        "likelihood": likelihood_signals(a, b) / MAX_LIKELIHOOD_SIGNALS,
        "value": min(estimate_value(a) / TARGET_DEAL_VALUE, 1),
    }
    total = round(sum(WEIGHTS[k] * v for k, v in components.items()) * 100)
    return ScoredPair(**base, score=total,
                      components={k: round(v, 3) for k, v in components.items()},
                      fit_reasoning=fit_reason)
