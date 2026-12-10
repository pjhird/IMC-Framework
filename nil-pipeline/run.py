"""Phase 1 runner: score every athlete-brand pair from CSVs, draft pitches
for the top matches, and write a review queue to output/review_queue.json.

    python run.py                 # offline (heuristic fit + template pitches)
    ANTHROPIC_API_KEY=... python run.py --llm   # Claude for fit + writing
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from pipeline.agents import llm_fit, write_pitch
from pipeline.models import load_athletes, load_brands
from pipeline.scoring import heuristic_fit, score_pair

ROOT = Path(__file__).parent


def main() -> None:
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", action="store_true", help="use Claude for fit scoring")
    ap.add_argument("--min-score", type=int, default=55)
    ap.add_argument("--top", type=int, default=3, help="max pitches per athlete")
    args = ap.parse_args()

    athletes = load_athletes(ROOT / "data/athletes.csv")
    brands = load_brands(ROOT / "data/brands.csv")
    fit_fn = llm_fit if args.llm else heuristic_fit

    queue = []
    for a in athletes:
        print(f"\n=== {a.name} ({a.sport}, {a.school}) ===")
        scored = [score_pair(a, b, fit_fn) for b in brands]
        for p in sorted(scored, key=lambda p: p.score or -1, reverse=True):
            label = f"{p.score:>3}" if p.score is not None else "  -"
            note = p.filtered_reason or p.fit_reasoning
            print(f"  {label}  {p.brand_name:<24} {note}")

        b_by = {b.id: b for b in brands}
        keepers = [p for p in scored if p.score and p.score >= args.min_score]
        for p in sorted(keepers, key=lambda p: p.score, reverse=True)[: args.top]:
            pitch = write_pitch(a, b_by[p.brand_id], p)
            queue.append({"score": p.score, "components": p.components,
                          "fit_reasoning": p.fit_reasoning, **pitch.model_dump(),
                          "athlete": a.name, "brand": p.brand_name})

    out = ROOT / "output"
    out.mkdir(exist_ok=True)
    (out / "review_queue.json").write_text(json.dumps(queue, indent=2))
    print(f"\n{len(queue)} pitches written to output/review_queue.json for review.")


if __name__ == "__main__":
    main()
