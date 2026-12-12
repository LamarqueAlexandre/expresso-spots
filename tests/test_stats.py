"""
Tests des statistiques d'un spot (expresso_spots/stats.py).
"""

import os

from expresso_spots.parser import parse_file
from expresso_spots.spots import SB_VS_BUTTON_OPEN
from expresso_spots.stats import compute_call_frequency, compute_spot_stats


FIXTURES_FOLDER = os.path.join(os.path.dirname(__file__), "fixtures")


def load_all_fixture_hands() -> list:
    """Lit toutes les fixtures et renvoie la liste de toutes leurs mains."""
    hands = []
    for file_name in sorted(os.listdir(FIXTURES_FOLDER)):
        if not file_name.endswith(".txt"):
            continue
        result = parse_file(os.path.join(FIXTURES_FOLDER, file_name))
        for hand in result["hands"]:
            hands.append(hand)
    return hands


def test_stats_on_all_fixtures():
    # Mini-jeu connu : les 13 fixtures (voir tests/fixtures/README.md).
    # 5 sont éligibles : 2 CALL (avec et sans showdown), 1 FOLD, 2 RAISE (3-bet et 3-bet à tapis).
    hands = load_all_fixture_hands()
    assert len(hands) == 13
    stats = compute_spot_stats(hands, SB_VS_BUTTON_OPEN)
    assert stats["eligible"] == 5
    assert stats["call"] == 2
    assert stats["fold"] == 1
    assert stats["raise"] == 2
    assert stats["call_frequency"] == 0.4


def test_counts_add_up_to_eligible():
    hands = load_all_fixture_hands()
    stats = compute_spot_stats(hands, SB_VS_BUTTON_OPEN)
    assert stats["call"] + stats["fold"] + stats["raise"] == stats["eligible"]


def test_no_hand_gives_no_frequency():
    stats = compute_spot_stats([], SB_VS_BUTTON_OPEN)
    assert stats["eligible"] == 0
    assert stats["call"] == 0
    assert stats["call_frequency"] is None


def test_no_eligible_hand_gives_no_frequency():
    hands = []
    for file_name in ["deux_joueurs.txt", "limp_btn.txt", "open_btn_tapis.txt"]:
        hands.append(parse_file(os.path.join(FIXTURES_FOLDER, file_name))["hands"][0])
    stats = compute_spot_stats(hands, SB_VS_BUTTON_OPEN)
    assert stats["eligible"] == 0
    assert stats["call_frequency"] is None


def test_call_frequency_calculation():
    assert compute_call_frequency(17, 40) == 0.425
    assert compute_call_frequency(0, 10) == 0.0
    assert compute_call_frequency(0, 0) is None
