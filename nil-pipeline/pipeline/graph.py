"""LangGraph version of the outbound loop, with a human-review interrupt.

Phase 1 uses run.py (plain Python, CSV in, review queue out). Move to this
graph once you add Postgres and an approval UI. Requires `langgraph`.
"""
from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from .agents import write_pitch
from .models import Athlete, Brand, Pitch, ScoredPair
from .scoring import score_pair

MIN_SCORE = 55


class PipelineState(TypedDict, total=False):
    athletes: list[Athlete]
    brands: list[Brand]
    scored: list[ScoredPair]
    pitches: list[Pitch]
    approved_ids: list[tuple[str, str]]


def profile_athletes(state: PipelineState) -> PipelineState:
    # TODO: pull fresh social stats (Phyllo/Modash) and update athlete rows.
    return state


def discover_brands(state: PipelineState) -> PipelineState:
    # TODO: research agent + web search to append candidate brands.
    return state


def score_pairs(state: PipelineState) -> PipelineState:
    scored = [score_pair(a, b) for a in state["athletes"] for b in state["brands"]]
    return {"scored": [p for p in scored if p.score and p.score >= MIN_SCORE]}


def draft_pitches(state: PipelineState) -> PipelineState:
    a_by = {a.id: a for a in state["athletes"]}
    b_by = {b.id: b for b in state["brands"]}
    return {"pitches": [write_pitch(a_by[p.athlete_id], b_by[p.brand_id], p)
                        for p in state["scored"]]}


def human_review(state: PipelineState) -> PipelineState:
    # Graph pauses BEFORE this node. Resume with approved_ids set by the UI.
    return state


def send_and_log(state: PipelineState) -> PipelineState:
    # Phase 3 sending lives in pipeline/sending.py (send.py runs it). Wire it in
    # here with the phase 4 state store.
    return state


def build_graph(checkpointer=None):
    g = StateGraph(PipelineState)
    g.add_node("profile", profile_athletes)
    g.add_node("discover", discover_brands)
    g.add_node("score", score_pairs)
    g.add_node("draft", draft_pitches)
    g.add_node("review", human_review)
    g.add_node("send", send_and_log)

    g.set_entry_point("profile")
    g.add_edge("profile", "discover")
    g.add_edge("discover", "score")
    g.add_conditional_edges("score", lambda s: bool(s.get("scored")),
                            {True: "draft", False: END})
    g.add_edge("draft", "review")
    g.add_conditional_edges("review", lambda s: bool(s.get("approved_ids")),
                            {True: "send", False: END})
    g.add_edge("send", END)
    return g.compile(checkpointer=checkpointer, interrupt_before=["review"])
