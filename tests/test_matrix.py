"""
Tests de la matrice des mains montrées (expresso_spots/matrix.py).
"""

import os

from expresso_spots.matrix import (
    build_empty_grid,
    build_matrix,
    cards_to_category,
    count_hands_in_matrix,
    get_all_cell_labels,
    get_cell_label,
    get_cell_position,
)
from expresso_spots.parser import parse_file, parse_text
from expresso_spots.spots import SB_VS_BUTTON_OPEN


FIXTURES_FOLDER = os.path.join(os.path.dirname(__file__), "fixtures")


def load_fixture_hand(file_name: str):
    """Lit une fixture et renvoie son unique main."""
    return parse_file(os.path.join(FIXTURES_FOLDER, file_name))["hands"][0]


def read_fixture_text(file_name: str) -> str:
    """Renvoie le texte brut d'une fixture, pour le modifier dans un test."""
    with open(os.path.join(FIXTURES_FOLDER, file_name), encoding="utf-8") as fixture_file:
        return fixture_file.read()


# --- Conversion des cartes en catégorie --------------------------------------


def test_offsuit_hand():
    assert cards_to_category("Ah Kd") == "AKo"


def test_suited_hand_with_low_card_first():
    # La carte la plus forte passe devant, même si elle est écrite en second.
    assert cards_to_category("Ks As") == "AKs"


def test_pair():
    assert cards_to_category("Qs Qc") == "QQ"


def test_ten_is_written_t():
    assert cards_to_category("Ts 9s") == "T9s"


def test_low_offsuit_hand():
    assert cards_to_category("2c 7d") == "72o"


def test_invalid_cards_raise_an_error():
    error_message = ""
    try:
        cards_to_category("Ah")
    except ValueError as error:
        error_message = str(error)
    assert "deux cartes" in error_message


# --- Disposition de la grille --------------------------------------------------


def test_pair_is_on_the_diagonal():
    position = get_cell_position("QQ")
    assert position[0] == position[1]
    assert position == [2, 2]


def test_suited_hand_is_above_the_diagonal():
    position = get_cell_position("AKs")
    row = position[0]
    column = position[1]
    assert row < column
    assert position == [0, 1]


def test_offsuit_hand_is_below_the_diagonal():
    position = get_cell_position("AKo")
    row = position[0]
    column = position[1]
    assert row > column
    assert position == [1, 0]


def test_cell_labels():
    assert get_cell_label(0, 0) == "AA"
    assert get_cell_label(0, 1) == "AKs"
    assert get_cell_label(1, 0) == "AKo"
    assert get_cell_label(12, 12) == "22"
    assert get_cell_label(4, 5) == "T9s"


def test_all_169_categories_appear_once():
    labels = get_all_cell_labels()
    assert len(labels) == 13
    seen_labels = []
    for row_labels in labels:
        assert len(row_labels) == 13
        for label in row_labels:
            assert label not in seen_labels
            seen_labels.append(label)
    assert len(seen_labels) == 169


def test_label_and_position_agree_on_every_cell():
    for row in range(13):
        for column in range(13):
            label = get_cell_label(row, column)
            assert get_cell_position(label) == [row, column]


# --- Construction de la matrice ---------------------------------------------


def test_call_with_showdown_is_counted():
    # La SB paye l'open puis montre 9s 7h au showdown -> "97o".
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    grid = build_matrix([hand], SB_VS_BUTTON_OPEN)
    position = get_cell_position("97o")
    assert grid[position[0]][position[1]] == 1
    assert count_hands_in_matrix(grid) == 1


def test_call_without_showdown_is_not_counted():
    hand = load_fixture_hand("open_btn_call_sb_sans_showdown.txt")
    grid = build_matrix([hand], SB_VS_BUTTON_OPEN)
    assert count_hands_in_matrix(grid) == 0


def test_voluntary_show_after_call_is_counted():
    # La SB paye, gagne au flop sans showdown, puis montre volontairement ses cartes.
    text = read_fixture_text("open_btn_call_sb_sans_showdown.txt").replace(
        "Joueur2 collected 248 from pot",
        "Joueur2 shows [Ah Kh] (High card : Ace)\nJoueur2 collected 248 from pot",
    )
    hand = parse_text(text)["hands"][0]
    assert not hand.went_to_showdown
    grid = build_matrix([hand], SB_VS_BUTTON_OPEN)
    assert grid[0][1] == 1  # case "AKs"
    assert count_hands_in_matrix(grid) == 1


def test_cards_dealt_to_history_owner_are_not_counted():
    # La SB est l'auteur de l'historique ("Dealt to") mais ne montre pas ses cartes.
    text = read_fixture_text("open_btn_call_sb_sans_showdown.txt").replace(
        "Dealt to Joueur3 [3c Jc]", "Dealt to Joueur2 [Ah Kh]"
    )
    hand = parse_text(text)["hands"][0]
    assert hand.get_player_by_position("SB").dealt_cards == "Ah Kh"
    grid = build_matrix([hand], SB_VS_BUTTON_OPEN)
    assert count_hands_in_matrix(grid) == 0


def test_shown_cards_without_call_are_not_counted():
    # Main à 4 joueurs : la SB paye et montre, mais la main n'est pas éligible (C1).
    hand = load_fixture_hand("quatre_joueurs_invente.txt")
    grid = build_matrix([hand], SB_VS_BUTTON_OPEN)
    assert count_hands_in_matrix(grid) == 0


def test_same_category_is_counted_twice():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    grid = build_matrix([hand, hand], SB_VS_BUTTON_OPEN)
    position = get_cell_position("97o")
    assert grid[position[0]][position[1]] == 2
    assert count_hands_in_matrix(grid) == 2


def test_matrix_on_all_fixtures():
    hands = []
    for file_name in sorted(os.listdir(FIXTURES_FOLDER)):
        if file_name.endswith(".txt"):
            hands.append(load_fixture_hand(file_name))
    grid = build_matrix(hands, SB_VS_BUTTON_OPEN)
    # Parmi les fixtures, une seule main remplit tout : éligible, CALL, cartes montrées.
    assert count_hands_in_matrix(grid) == 1


def test_empty_grid():
    grid = build_empty_grid()
    assert len(grid) == 13
    assert count_hands_in_matrix(grid) == 0
