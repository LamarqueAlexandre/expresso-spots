"""
Tests du script anonymize.py.

Les mains utilisées ici sont INVENTÉES (pseudos fictifs), pour tester les cas
délicats : pseudo avec espace, pseudo contenu dans un autre, même pseudo sur deux mains.
"""

import os

from anonymize import (
    anonymize_text,
    extract_name_from_seat_line,
    find_player_names,
    read_history_file,
    replace_name_in_line,
)


# Dossier des fixtures, calculé à partir de l'emplacement de ce fichier de test.
FIXTURES_FOLDER = os.path.join(os.path.dirname(__file__), "fixtures")


# Deux mains inventées :
# - "Max" est contenu dans "Max75" ;
# - "Le Grand" contient un espace ;
# - "Max75" joue les deux mains ;
# - "King" est aussi un mot utilisé par Winamax ("High card : King").
INVENTED_HISTORY = """Winamax Poker - Tournament "Expresso" buyIn: 1.86€ + 0.14€ level: 1 - HandId: #1-1-1 - Holdem no limit (10/20) - 2026/10/18 21:21:45 UTC
Table: 'Expresso(1)#0' 3-max (real money) Seat #1 is the button
Seat 1: Max75 (500)
Seat 2: Max (500)
Seat 3: Le Grand (500)
*** ANTE/BLINDS ***
Max posts small blind 10
Le Grand posts big blind 20
Dealt to Le Grand [7h Td]
*** PRE-FLOP ***
Max75 raises 20 to 40
Max calls 30
Le Grand folds
*** FLOP *** [Jh 2h Th]
Max checks
Max75 checks
*** TURN *** [Jh 2h Th][3s]
Max checks
Max75 checks
*** RIVER *** [Jh 2h Th 3s][9d]
Max checks
Max75 checks
*** SHOW DOWN ***
Max shows [Kh Ts] (One pair : Tens)
Max75 shows [Ah Js] (One pair : Jacks)
Max75 collected 100 from pot
*** SUMMARY ***
Total pot 100 | No rake
Board: [Jh 2h Th 3s 9d]
Seat 1: Max75 (button) showed [Ah Js] and won 100 with One pair : Jacks
Seat 2: Max (small blind) showed [Kh Ts] and lost with One pair : Tens


Winamax Poker - Tournament "Expresso" buyIn: 1.86€ + 0.14€ level: 1 - HandId: #1-2-1 - Holdem no limit (10/20) - 2026/10/18 21:22:45 UTC
Table: 'Expresso(1)#0' 3-max (real money) Seat #2 is the button
Seat 1: Max75 (560)
Seat 2: King (440)
*** ANTE/BLINDS ***
King posts small blind 10
Max75 posts big blind 20
*** PRE-FLOP ***
King folds
*** SUMMARY ***
Total pot 20 | No rake
Seat 1: Max75 (big blind) won 20
"""


def test_extract_name_with_space():
    assert extract_name_from_seat_line("Seat 3: Le Grand (500)") == "Le Grand"


def test_extract_name_with_parentheses_inside():
    assert extract_name_from_seat_line("Seat 3: Le Grand (Max) (500)") == "Le Grand (Max)"


def test_short_name_does_not_replace_inside_longer_name():
    neutral_names = {"Max75": "Joueur1", "Max": "Joueur2"}
    names_longest_first = ["Max75", "Max"]
    new_line = replace_name_in_line("Max75 raises 20 to 40", names_longest_first, neutral_names)
    assert new_line == "Joueur1 raises 20 to 40"


def test_longest_name_is_tried_first():
    # "Max 75 folds" commence aussi par "Max " : il faut essayer "Max 75" avant "Max".
    text = "Winamax Poker - x\nSeat 1: Max (500)\nSeat 2: Max 75 (500)\n*** PRE-FLOP ***\nMax 75 folds\nMax folds"
    result = anonymize_text(text)
    lines = result["text"].split("\n")
    assert lines[4] == "Joueur2 folds"
    assert lines[5] == "Joueur1 folds"


def test_counts_hands_and_names():
    result = anonymize_text(INVENTED_HISTORY)
    assert result["hand_count"] == 2
    # Max75, Max, Le Grand, King : 4 pseudos différents.
    assert len(result["neutral_names"]) == 4


def test_same_name_keeps_same_neutral_name_across_hands():
    result = anonymize_text(INVENTED_HISTORY)
    assert result["neutral_names"]["Max75"] == "Joueur1"
    second_hand = result["text"].split("HandId: #1-2-1")[1]
    assert "Seat 1: Joueur1 (560)" in second_hand
    assert "Seat 1: Joueur1 (big blind) won 20" in second_hand


def test_name_with_space_is_replaced_everywhere():
    result = anonymize_text(INVENTED_HISTORY)
    text = result["text"]
    assert "Le Grand" not in text
    assert "Seat 3: Joueur3 (500)" in text
    assert "Joueur3 posts big blind 20" in text
    assert "Dealt to Joueur3 [7h Td]" in text
    assert "Joueur3 folds" in text


def test_every_line_kind_is_replaced():
    result = anonymize_text(INVENTED_HISTORY)
    text = result["text"]
    assert "Joueur2 posts small blind 10" in text
    assert "Joueur1 raises 20 to 40" in text
    assert "Joueur2 calls 30" in text
    assert "Joueur2 shows [Kh Ts] (One pair : Tens)" in text
    assert "Joueur1 collected 100 from pot" in text
    assert "Seat 2: Joueur2 (small blind) showed [Kh Ts] and lost with One pair : Tens" in text


def test_no_real_name_left_at_name_positions():
    result = anonymize_text(INVENTED_HISTORY)
    for line in result["text"].split("\n"):
        assert not line.startswith("Max")
        assert not line.startswith("Seat 1: Max")
        assert not line.startswith("King ")


def test_winamax_words_are_not_replaced():
    # "King" est un pseudo, mais "High card : King" ne doit pas être modifié.
    text = "Winamax Poker - x\nSeat 1: King (500)\nSeat 2: Bob (500)\n*** SUMMARY ***\nSeat 2: Bob showed [Kh 2c] and won 20 with High card : King"
    result = anonymize_text(text)
    assert "High card : King" in result["text"]


def test_leftover_name_produces_a_warning():
    text = "Winamax Poker - x\nSeat 1: King (500)\nSeat 2: Bob (500)\n*** SUMMARY ***\nSeat 2: Bob showed [Kh 2c] and won 20 with High card : King"
    result = anonymize_text(text)
    assert len(result["warnings"]) == 1
    assert "King" in result["warnings"][0]


def test_clean_history_has_no_warning():
    result = anonymize_text(INVENTED_HISTORY)
    assert result["warnings"] == []


def test_text_outside_names_is_unchanged():
    result = anonymize_text(INVENTED_HISTORY)
    original_lines = INVENTED_HISTORY.split("\n")
    new_lines = result["text"].split("\n")
    assert len(new_lines) == len(original_lines)
    assert new_lines[0] == original_lines[0]
    assert "Board: [Jh 2h Th 3s 9d]" in new_lines


def test_fixtures_only_use_neutral_names():
    # Garde-fou : toute fixture commitée doit avoir été anonymisée.
    # Chaque joueur assis doit donc s'appeler "Joueur" suivi d'un numéro.
    fixture_count = 0
    for file_name in os.listdir(FIXTURES_FOLDER):
        if not file_name.endswith(".txt"):
            continue
        fixture_count = fixture_count + 1
        text = read_history_file(os.path.join(FIXTURES_FOLDER, file_name))
        player_names = find_player_names(text.split("\n"))
        assert len(player_names) > 0, file_name + " : aucun joueur trouvé"
        for player_name in player_names:
            number_part = player_name[len("Joueur"):]
            assert player_name.startswith("Joueur"), file_name + " : " + player_name
            assert number_part.isdigit(), file_name + " : " + player_name
    assert fixture_count > 0
