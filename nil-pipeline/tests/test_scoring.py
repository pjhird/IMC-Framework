import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

from pipeline.models import (Athlete, NilRules, Pitch, load_athletes, load_brands,
                             load_recently_contacted, load_rules)
from pipeline.scoring import audience_overlap, is_local, score_pair

ROOT = Path(__file__).parent.parent
DATA = ROOT / "data"
A = {a.id: a for a in load_athletes(DATA / "athletes.csv")}
B = {b.id: b for b in load_brands(DATA / "brands.csv")}


def test_overlap_identical_vectors():
    assert audience_overlap([.5, .3, .4, .9], [.5, .3, .4, .9]) == 1.0


def test_overlap_separates_good_and_poor_audience_matches():
    # Local, mostly male baseball audience vs Fleet Farm (rural Midwest)
    # and vs Ulta (national, 90% female). Cosine scored these 0.98 and 0.70.
    good = audience_overlap(A["a3"].demo_vector(), B["b4"].demo_vector())
    poor = audience_overlap(A["a3"].demo_vector(), B["b5"].demo_vector())
    assert good > 0.7 and poor < 0.3


def test_competitor_conflict_is_filtered():
    p = score_pair(A["a1"], B["b2"])  # Nike athlete vs Adidas
    assert p.score is None and "Nike" in p.filtered_reason


def test_competitor_conflict_ignores_case():
    a = A["a1"].model_copy(update={"existing_sponsors": ["nike "]})
    p = score_pair(a, B["b2"])
    assert p.score is None and "nike" in p.filtered_reason


def test_offline_pitch_ignores_api_key(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-used")
    import pipeline.agents as agents
    monkeypatch.setattr(agents, "_client", lambda: (_ for _ in ()).throw(
        AssertionError("Claude called without use_llm")))
    p = score_pair(A["a3"], B["b4"])
    pitch = agents.write_pitch(A["a3"], B["b4"], p)
    assert "Tyler Novak" in pitch.body
    assert agents.classify_response("Not interested, thanks") == "declined"


def test_prohibited_category_is_filtered():
    p = score_pair(A["a3"], B["b6"])  # brewery
    assert p.score is None and "Prohibited" in p.filtered_reason


def test_recently_contacted_is_filtered():
    p = score_pair(A["a3"], B["b4"], recently_contacted={("a3", "b4")})
    assert p.score is None


def test_contact_log_keeps_only_last_90_days(tmp_path):
    log = tmp_path / "log.csv"
    log.write_text("athlete_id,brand_id,contacted_on\n"
                   "a3,b4,2026-11-01\na1,b1,2026-06-01\n")
    assert load_recently_contacted(log, today=date(2026, 12, 10)) == {("a3", "b4")}
    assert load_recently_contacted(tmp_path / "missing.csv") == set()


def test_local_bonus_needs_matching_city_state_or_school():
    assert is_local(A["a3"], B["b4"])      # Fleet Farm: Wisconsin
    assert is_local(A["a2"], B["b1"])      # Kopp's: Milwaukee
    assert not is_local(A["a1"], B["b1"])  # Madison athlete, Milwaukee brand
    out_of_state = A["a1"].model_copy(update={"city": "Austin", "state": "Texas",
                                              "school": "Texas"})
    assert not is_local(out_of_state, B["b4"])


def test_rules_add_categories_by_state_and_school():
    rules = NilRules(default={"alcohol"}, by_state={"Wisconsin": {"Energy Drink"}},
                     by_school={"Marquette": {"beverage"}})
    assert rules.prohibited_for(A["a1"]) == {"alcohol", "energy drink"}
    assert "beverage" in rules.prohibited_for(A["a2"])
    p = score_pair(A["a2"], B["b3"], prohibited=rules.prohibited_for(A["a2"]))
    assert p.score is None and "beverage" in p.filtered_reason


def test_shipped_rules_file_loads():
    rules = load_rules(ROOT / "config/nil_rules.json")
    assert {"alcohol", "gambling"} <= rules.prohibited_for(A["a1"])


def test_pitch_key_is_athlete_brand_week():
    p = Pitch(athlete_id="a1", brand_id="b3", subject="s", body="b", week="2026-W50")
    assert p.key == "a1:b3:2026-W50"


def test_local_outdoors_pitcher_matches_fleet_farm_well():
    good = score_pair(A["a3"], B["b4"]).score
    weak = score_pair(A["a3"], B["b5"]).score
    assert good > weak
    assert 0 <= weak <= good <= 100


def _run(queue: Path, *extra: str) -> list[dict]:
    subprocess.run([sys.executable, "run.py", "--queue", str(queue), *extra],
                   cwd=ROOT, check=True, capture_output=True,
                   env={**os.environ, "ANTHROPIC_API_KEY": ""})  # offline, even if .env has a key
    return json.loads(queue.read_text())


def test_run_caps_brands_and_is_idempotent(tmp_path):
    queue = tmp_path / "queue.json"
    first = _run(queue)
    brands = [q["brand_id"] for q in first]
    assert len(brands) == len(set(brands))           # one pitch per brand
    first[0]["body"] = "edited by reviewer"
    queue.write_text(json.dumps(first))
    second = _run(queue)
    assert second == first                           # no duplicates, edits kept
    assert len({q["key"] for q in second}) == len(second)
