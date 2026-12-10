"""Phase 1 runner: score every athlete-brand pair from CSVs, draft pitches
for the top matches, and add them to the review queue in output/review_queue.json.

    python run.py                 # offline (heuristic fit + template pitches)
    ANTHROPIC_API_KEY=... python run.py --llm   # Claude for fit + writing

Re-running is safe: each pitch is keyed by (athlete, brand, ISO week), and a
key already in the queue is never drafted again, so reviewer edits survive.
"""
from __future__ import annotations

import argparse
import os
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

from pipeline.agents import llm_fit, write_pitch
from pipeline.models import (iso_week, load_athletes, load_brands,
                             load_recently_contacted, load_rules, outreach_key)
from pipeline.review import load_queue, queue_lock, save_queue
from pipeline.scoring import heuristic_fit, score_pair

ROOT = Path(__file__).parent


def main() -> None:
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--llm", action="store_true", help="use Claude for fit scoring and pitch writing")
    ap.add_argument("--min-score", type=int, default=55)
    ap.add_argument("--top", type=int, default=3, help="max pitches per athlete per week")
    ap.add_argument("--max-per-brand", type=int, default=1,
                    help="max pitches to one brand across the roster per week")
    ap.add_argument("--rules", type=Path, default=ROOT / "config/nil_rules.json")
    ap.add_argument("--contact-log", type=Path, default=ROOT / "data/contact_log.csv")
    ap.add_argument("--queue", type=Path, default=ROOT / "output/review_queue.json")
    args = ap.parse_args()

    if args.llm and not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("--llm needs ANTHROPIC_API_KEY. Add it to .env (see .env.example) "
                 "or run without --llm.")

    athletes = load_athletes(ROOT / "data/athletes.csv")
    brands = load_brands(ROOT / "data/brands.csv")
    rules = load_rules(args.rules)
    recent = load_recently_contacted(args.contact_log)
    fit_fn = llm_fit if args.llm else heuristic_fit
    week = iso_week()

    # Existing queue: keep every entry, and count this week's toward the caps.
    queue = load_queue(args.queue)
    queued_keys = {q["key"] for q in queue}
    this_week = [q for q in queue if q["week"] == week]
    per_athlete = Counter(q["athlete_id"] for q in this_week)
    per_brand = Counter(q["brand_id"] for q in this_week)

    candidates = []
    for a in athletes:
        print(f"\n=== {a.name} ({a.sport}, {a.school}) ===")
        scored = [score_pair(a, b, fit_fn, recent, rules.prohibited_for(a))
                  for b in brands]
        for p in sorted(scored, key=lambda p: p.score or -1, reverse=True):
            label = f"{p.score:>3}" if p.score is not None else "  -"
            note = p.filtered_reason or p.fit_reasoning
            print(f"  {label}  {p.brand_name:<24} {note}")
        candidates += [(a, p) for p in scored
                       if p.score is not None and p.score >= args.min_score]

    # Best pairs first across the whole roster, so a brand capped at one pitch
    # gets the athlete it fits best.
    a_by_brand = {b.id: b for b in brands}
    new_entries, skipped = [], Counter()
    for a, p in sorted(candidates, key=lambda c: c[1].score, reverse=True):
        if outreach_key(a.id, p.brand_id, week) in queued_keys:
            skipped["already queued this week"] += 1
            continue
        if per_athlete[a.id] >= args.top:
            skipped["athlete cap"] += 1
            continue
        if per_brand[p.brand_id] >= args.max_per_brand:
            skipped["brand cap"] += 1
            continue
        pitch = write_pitch(a, a_by_brand[p.brand_id], p, use_llm=args.llm)
        pitch.week = week
        new_entries.append({"key": pitch.key, "score": p.score, "components": p.components,
                      "fit_reasoning": p.fit_reasoning, **pitch.model_dump(),
                      "athlete": a.name, "brand": p.brand_name})
        queued_keys.add(pitch.key)
        per_athlete[a.id] += 1
        per_brand[p.brand_id] += 1

    # Drafting can take a while (Claude calls), so merge into the queue as it
    # is now, under the lock, in case a reviewer changed it meanwhile.
    with queue_lock(args.queue):
        queue = load_queue(args.queue)
        keys = {q["key"] for q in queue}
        fresh = [e for e in new_entries if e["key"] not in keys]
        save_queue(args.queue, queue + fresh)
    added = len(fresh)
    note = ", ".join(f"{n} {why}" for why, n in skipped.items())
    print(f"\n{added} new pitches added to {args.queue} "
          f"for week {week}" + (f" (skipped: {note})" if note else "") + ".")


if __name__ == "__main__":
    main()
