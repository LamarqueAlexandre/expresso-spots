"""
Tests de la séquence préflop (expresso_spots/sequence.py).
"""

import os

from expresso_spots.models import Action
from expresso_spots.parser import parse_file, parse_text
from expresso_spots.sequence import build_action_code, build_preflop_sequence


FIXTURES_FOLDER = os.path.join(os.path.dirname(__file__), "fixtures")


def sequence_of_fixture(file_name: str) -> str:
    """Lit une fixture et renvoie la séquence préflop de son unique main."""
    result = parse_file(os.path.join(FIXTURES_FOLDER, file_name))
    hand = result["hands"][0]
    return build_preflop_sequence(hand)


# --- Codes d'une seule action ------------------------------------------------


def test_code_of_a_raise():
    action = Action("Joueur1", "BTN", "PREFLOP", "RAISE", 40, False)
    assert build_action_code(action) == "BTN:R"


def test_code_of_an_all_in_raise():
    action = Action("Joueur1", "BTN", "PREFLOP", "RAISE", 505, True)
    assert build_action_code(action) == "BTN:RA"


def test_all_in_call_has_no_all_in_letter():
    # D'après la spec, seul une relance à tapis reçoit le "A".
    action = Action("Joueur1", "SB", "PREFLOP", "CALL", 300, True)
    assert build_action_code(action) == "SB:C"


def test_code_of_a_check():
    action = Action("Joueur1", "BB", "PREFLOP", "CHECK", 0, False)
    assert build_action_code(action) == "BB:X"


def test_code_without_position():
    action = Action("Joueur1", None, "PREFLOP", "FOLD", 0, False)
    assert build_action_code(action) == "?:F"


# --- Séquences des fixtures -----------------------------------------------


def test_reference_hand_open_call_fold():
    # La main d'exemple de la spec (section 4) : open BTN, call SB, fold BB.
    assert sequence_of_fixture("open_btn_call_sb_showdown.txt") == "BTN:R SB:C BB:F"


def test_button_open_all_in():
    assert sequence_of_fixture("open_btn_tapis.txt") == "BTN:RA SB:F BB:F"


def test_sb_fold():
    assert sequence_of_fixture("open_btn_fold_sb.txt") == "BTN:R SB:F BB:F"


def test_sb_3bet_then_button_folds():
    assert sequence_of_fixture("open_btn_3bet_sb.txt") == "BTN:R SB:R BB:F BTN:F"


def test_sb_3bet_all_in():
    assert sequence_of_fixture("open_btn_3bet_sb_tapis.txt") == "BTN:R SB:RA BB:F BTN:F"


def test_button_limp():
    assert sequence_of_fixture("limp_btn.txt") == "BTN:C SB:F BB:R BTN:F"


def test_button_fold():
    assert sequence_of_fixture("fold_btn.txt") == "BTN:F SB:F"


def test_two_players():
    # En heads-up, il n'y a pas de BTN : le bouton est la SB.
    assert sequence_of_fixture("deux_joueurs.txt") == "SB:F"


def test_four_players_unknown_position():
    assert sequence_of_fixture("quatre_joueurs_invente.txt") == "?:F BTN:R SB:C BB:F"


# --- Cas construits à la main -----------------------------------------------

# Main où le bouton folde, la SB complète et la BB checke.
LIMP_AND_CHECK_HAND = """Winamax Poker - Tournament "Expresso" buyIn: 1.86€ + 0.14€ level: 1 - HandId: #1-1-1 - Holdem no limit (10/20) - 2026/10/17 15:00:00 UTC
Table: 'Expresso(1)#0' 3-max (real money) Seat #1 is the button
Seat 1: Joueur1 (500)
Seat 2: Joueur2 (500)
Seat 3: Joueur3 (500)
*** ANTE/BLINDS ***
Joueur2 posts small blind 10
Joueur3 posts big blind 20
*** PRE-FLOP ***
Joueur1 folds
Joueur2 calls 10
Joueur3 checks
*** FLOP *** [2c 7d 9h]
Joueur2 bets 20
Joueur3 folds
Joueur2 collected 60 from pot
*** SUMMARY ***
Total pot 60 | No rake
Seat 2: Joueur2 (small blind) won 60"""


def test_check_of_big_blind():
    hand = parse_text(LIMP_AND_CHECK_HAND)["hands"][0]
    assert build_preflop_sequence(hand) == "BTN:F SB:C BB:X"


def test_flop_actions_are_not_in_preflop_sequence():
    hand = parse_text(LIMP_AND_CHECK_HAND)["hands"][0]
    # La main a 5 actions (3 au préflop, 2 au flop), mais la séquence n'en garde que 3.
    assert len(hand.actions) == 5
    sequence_codes = build_preflop_sequence(hand).split(" ")
    assert len(sequence_codes) == 3
