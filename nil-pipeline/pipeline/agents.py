"""LLM-backed agents. Each has one job and returns a typed result.

Claude is used only when the caller asks for it (use_llm=True, i.e.
`run.py --llm`); otherwise the offline heuristic/template versions run, even
if ANTHROPIC_API_KEY is set. Asking for Claude without a key raises an error.
"""
from __future__ import annotations

import json
import os

from .models import Athlete, Brand, Pitch, ScoredPair

STRONG_MODEL = os.getenv("STRONG_MODEL", "claude-opus-5-5")   # fit + writing
FAST_MODEL = os.getenv("FAST_MODEL", "claude-haiku-5-5")      # classification


def _client():
    if not os.getenv("ANTHROPIC_API_KEY"):
        return None
    import anthropic
    return anthropic.Anthropic()


def _ask_json(model: str, prompt: str, max_tokens: int = 800) -> dict:
    client = _client()
    if client is None:
        raise RuntimeError("ANTHROPIC_API_KEY is not set. Add it to .env "
                           "(see .env.example) or run without --llm.")
    msg = client.messages.create(
        model=model, max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    text = msg.content[0].text
    return json.loads(text[text.find("{"): text.rfind("}") + 1])


# ---------- Fit scorer ----------
def llm_fit(a: Athlete, b: Brand) -> tuple[int, str]:
    prompt = f"""Rate how well this athlete fits this brand for an NIL deal.
Athlete: {a.name}, {a.sport} at {a.school}. Persona: {a.persona}. Interests: {a.interests}.
Brand: {b.name} ({b.category}). Values: {b.values}. Interests: {b.interests}.
Return JSON only: {{"rating": <1-5 integer>, "reasoning": "<one sentence>"}}"""
    data = _ask_json(STRONG_MODEL, prompt, 200)
    return int(data["rating"]), data["reasoning"]


# ---------- Pitch writer ----------
def write_pitch(a: Athlete, b: Brand, pair: ScoredPair,
                use_llm: bool = False) -> Pitch:
    if not use_llm:
        return _template_pitch(a, b)
    prompt = f"""Write a short, specific NIL partnership pitch email from a sports agent
to the marketing lead at {b.name}. Cite real numbers from the athlete data.
Propose 2-3 concrete deliverables. Under 150 words. No hype.

Athlete: {a.model_dump_json()}
Brand: {b.model_dump_json()}
Why they fit: {pair.fit_reasoning}

Return JSON only: {{"subject": "...", "body": "..."}}"""
    data = _ask_json(STRONG_MODEL, prompt)
    return Pitch(athlete_id=a.id, brand_id=b.id, **data)


def _template_pitch(a: Athlete, b: Brand) -> Pitch:
    pct = lambda x: f"{round(x * 100)}%"
    body = (
        f"Hi {b.name} team,\n\n"
        f"I represent {a.name}, {a.sport} at {a.school}. "
        f"{pct(a.age_18_24)} of {a.name.split()[0]}'s {a.followers:,} followers are 18-24 "
        f"and {pct(a.midwest_pct)} are in the Midwest, with a {pct(a.engagement_rate)} "
        f"engagement rate.\n\n"
        f"We'd propose: two sponsored posts, one in-person appearance, and a "
        f"co-branded giveaway.\n\nOpen to a quick call next week?\n"
    )
    return Pitch(athlete_id=a.id, brand_id=b.id,
                 subject=f"{a.name} x {b.name} partnership idea", body=body)


# ---------- Response classifier (inbound loop) ----------
def classify_response(email_text: str, use_llm: bool = False) -> str:
    """Returns one of: interested | needs_info | declined | other."""
    if not use_llm:
        t = email_text.lower()
        if any(w in t for w in ("not interested", "no budget", "pass")):
            return "declined"
        if any(w in t for w in ("rates", "more info", "media kit", "?")):
            return "needs_info"
        if any(w in t for w in ("interested", "let's talk", "sounds great")):
            return "interested"
        return "other"
    data = _ask_json(FAST_MODEL, f"""Classify this reply to an NIL pitch as
interested, needs_info, declined, or other.
Reply: {email_text}
Return JSON only: {{"label": "..."}}""", 50)
    return data["label"]
