from pathlib import Path

from pipeline.models import load_athletes, load_brands
from pipeline.scoring import cosine, score_pair

DATA = Path(__file__).parent.parent / "data"
A = {a.id: a for a in load_athletes(DATA / "athletes.csv")}
B = {b.id: b for b in load_brands(DATA / "brands.csv")}


def test_cosine_identical_vectors():
    assert round(cosine([1, 2, 3], [1, 2, 3]), 6) == 1.0


def test_competitor_conflict_is_filtered():
    p = score_pair(A["a1"], B["b2"])  # Nike athlete vs Adidas
    assert p.score is None and "Nike" in p.filtered_reason


def test_prohibited_category_is_filtered():
    p = score_pair(A["a3"], B["b6"])  # brewery
    assert p.score is None and "Prohibited" in p.filtered_reason


def test_recently_contacted_is_filtered():
    p = score_pair(A["a3"], B["b4"], recently_contacted={("a3", "b4")})
    assert p.score is None


def test_local_outdoors_pitcher_matches_fleet_farm_well():
    good = score_pair(A["a3"], B["b4"]).score
    weak = score_pair(A["a3"], B["b5"]).score
    assert good > weak
    assert 0 <= weak <= good <= 100
