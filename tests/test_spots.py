"""
Tests du spot « SB vs open BTN » (expresso_spots/spots.py).

Chaque condition C1 à C6 a au moins un test qui montre qu'elle exclut une main,
et que c'est bien CETTE condition qui l'exclut (find_first_failed_condition).
"""

import os

from expresso_spots.parser import parse_file, parse_text
from expresso_spots.spots import (
    ALL_SPOTS,
    SB_VS_BUTTON_OPEN,
    find_first_failed_condition,
)


FIXTURES_FOLDER = os.path.join(os.path.dirname(__file__), "fixtures")


def load_fixture_hand(file_name: str):
    """Lit une fixture et renvoie son unique main."""
    result = parse_file(os.path.join(FIXTURES_FOLDER, file_name))
    return result["hands"][0]


def read_fixture_text(file_name: str) -> str:
    """Renvoie le texte brut d'une fixture, pour le modifier dans un test."""
    with open(os.path.join(FIXTURES_FOLDER, file_name), encoding="utf-8") as fixture_file:
        return fixture_file.read()


# --- Mains éligibles et réponse de la SB -------------------------------------


def test_open_and_call_is_eligible():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    assert find_first_failed_condition(hand) is None
    assert SB_VS_BUTTON_OPEN.is_eligible(hand)
    assert SB_VS_BUTTON_OPEN.get_response(hand) == "CALL"


def test_call_without_showdown_is_eligible():
    hand = load_fixture_hand("open_btn_call_sb_sans_showdown.txt")
    assert SB_VS_BUTTON_OPEN.is_eligible(hand)
    assert SB_VS_BUTTON_OPEN.get_response(hand) == "CALL"


def test_open_and_fold_is_eligible():
    hand = load_fixture_hand("open_btn_fold_sb.txt")
    assert SB_VS_BUTTON_OPEN.is_eligible(hand)
    assert SB_VS_BUTTON_OPEN.get_response(hand) == "FOLD"


def test_open_and_3bet_is_eligible():
    hand = load_fixture_hand("open_btn_3bet_sb.txt")
    assert SB_VS_BUTTON_OPEN.is_eligible(hand)
    assert SB_VS_BUTTON_OPEN.get_response(hand) == "RAISE"


def test_open_and_all_in_3bet_is_eligible():
    # Un 3-bet à tapis de la SB compte comme RAISE : seule la relance du BTN ne doit pas être à tapis.
    hand = load_fixture_hand("open_btn_3bet_sb_tapis.txt")
    assert SB_VS_BUTTON_OPEN.is_eligible(hand)
    assert SB_VS_BUTTON_OPEN.get_response(hand) == "RAISE"


# --- C1 : exactement 3 joueurs ------------------------------------------------


def test_c1_two_players_hand_is_excluded():
    hand = load_fixture_hand("deux_joueurs.txt")
    assert find_first_failed_condition(hand) == "C1"
    assert not SB_VS_BUTTON_OPEN.is_eligible(hand)


def test_c1_four_players_hand_is_excluded():
    hand = load_fixture_hand("quatre_joueurs_invente.txt")
    assert find_first_failed_condition(hand) == "C1"
    assert not SB_VS_BUTTON_OPEN.is_eligible(hand)


# --- C2 : tapis du BTN > 15 BB --------------------------------------------------


def test_c2_short_button_is_excluded():
    # BTN à 12,45 BB : la SB paye, mais la main ne compte pas.
    hand = load_fixture_hand("tapis_btn_moins_15bb.txt")
    assert find_first_failed_condition(hand) == "C2"
    assert not SB_VS_BUTTON_OPEN.is_eligible(hand)


def test_c2_button_at_exactly_15_bb_is_excluded():
    # Le BTN (Joueur3) passe de 590 à 300 jetons, soit 15 BB pile à 10/20.
    text = read_fixture_text("open_btn_call_sb_showdown.txt").replace(
        "Seat 3: Joueur3 (590)", "Seat 3: Joueur3 (300)"
    )
    hand = parse_text(text)["hands"][0]
    assert hand.stack_in_bb("BTN") == 15
    assert find_first_failed_condition(hand) == "C2"


# --- C3 : tapis de la SB > 15 BB -----------------------------------------------


def test_c3_short_small_blind_is_excluded():
    hand = load_fixture_hand("tapis_sb_moins_15bb.txt")
    assert find_first_failed_condition(hand) == "C3"
    assert not SB_VS_BUTTON_OPEN.is_eligible(hand)


def test_c3_small_blind_at_exactly_15_bb_is_excluded():
    # « Strictement supérieur à 15 » : 15 BB pile ne suffit pas.
    hand = load_fixture_hand("tapis_sb_15bb_pile.txt")
    assert hand.stack_in_bb("SB") == 15
    assert find_first_failed_condition(hand) == "C3"


def test_big_blind_stack_does_not_matter():
    # La BB (Joueur2) passe à 100 jetons (5 BB) : la main reste éligible.
    text = read_fixture_text("open_btn_call_sb_showdown.txt").replace(
        "Seat 2: Joueur2 (460)", "Seat 2: Joueur2 (100)"
    )
    hand = parse_text(text)["hands"][0]
    assert SB_VS_BUTTON_OPEN.is_eligible(hand)


# --- C4 : le BTN agit en premier et relance ------------------------------------


def test_c4_button_limp_is_excluded():
    hand = load_fixture_hand("limp_btn.txt")
    assert find_first_failed_condition(hand) == "C4"
    assert not SB_VS_BUTTON_OPEN.is_eligible(hand)


def test_c4_button_fold_is_excluded():
    hand = load_fixture_hand("fold_btn.txt")
    assert find_first_failed_condition(hand) == "C4"
    assert not SB_VS_BUTTON_OPEN.is_eligible(hand)


# --- C5 : l'open du BTN n'est pas à tapis --------------------------------------


def test_c5_button_all_in_open_is_excluded():
    hand = load_fixture_hand("open_btn_tapis.txt")
    assert find_first_failed_condition(hand) == "C5"
    assert not SB_VS_BUTTON_OPEN.is_eligible(hand)


def test_c5_open_for_whole_stack_without_all_in_label_is_excluded():
    # Deuxième vérification de C5 : même sans la mention "and is all-in",
    # une relance égale au tapis du BTN exclut la main.
    text = read_fixture_text("open_btn_tapis.txt").replace(
        "raises 485 to 505 and is all-in", "raises 485 to 505"
    )
    hand = parse_text(text)["hands"][0]
    assert not hand.preflop_actions()[0].is_all_in
    assert find_first_failed_condition(hand) == "C5"


# --- C6 : la SB décide juste après l'open --------------------------------------


def test_c6_small_blind_without_decision_is_excluded():
    # Main construite : la ligne de la SB est retirée, la BB parle juste après le BTN.
    # (Dans les vrais historiques, cela n'arrive pas une fois C1 à C5 vérifiées.)
    text = read_fixture_text("open_btn_fold_sb.txt").replace("Joueur3 folds\n", "")
    hand = parse_text(text)["hands"][0]
    assert find_first_failed_condition(hand) == "C6"
    assert not SB_VS_BUTTON_OPEN.is_eligible(hand)


# --- Liste des spots -----------------------------------------------------------


def test_all_spots_contains_sb_vs_button_open():
    assert SB_VS_BUTTON_OPEN in ALL_SPOTS
    assert SB_VS_BUTTON_OPEN.name == "SB vs open BTN (3-handed, > 15 BB)"
    assert SB_VS_BUTTON_OPEN.hero_position == "SB"
