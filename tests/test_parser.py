"""
Tests du parseur (expresso_spots/parser.py) et des classes du modèle (models.py).

Chaque fixture de tests/fixtures/ contient une main réelle anonymisée.
Le tableau de tests/fixtures/README.md indique ce que chaque main contient.
"""

import os

from expresso_spots.parser import decode_history_bytes, parse_file, parse_text


FIXTURES_FOLDER = os.path.join(os.path.dirname(__file__), "fixtures")


def load_fixture_hand(file_name: str):
    """Lit une fixture et renvoie son unique main (objet Hand)."""
    result = parse_file(os.path.join(FIXTURES_FOLDER, file_name))
    assert len(result["ignored_hands"]) == 0
    assert len(result["hands"]) == 1
    return result["hands"][0]


def describe_preflop(hand) -> list:
    """
    Résume les actions préflop sous forme de textes courts, pour des asserts lisibles.
    Exemple : ["BTN RAISE 40.0", "SB CALL 40.0", "BB FOLD 0.0"]
    """
    descriptions = []
    for action in hand.preflop_actions():
        text = str(action.position) + " " + action.kind + " " + str(action.amount)
        if action.is_all_in:
            text = text + " ALLIN"
        descriptions.append(text)
    return descriptions


# --- Main de référence : open BTN, call SB, showdown -----------------------


def test_showdown_hand_header():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    assert hand.hand_id == "5172839163690483713-4-1792251452"
    assert hand.small_blind == 10
    assert hand.big_blind == 20
    assert hand.button_seat == 3


def test_showdown_hand_players_and_positions():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    assert len(hand.players) == 3
    assert hand.get_player_by_position("BTN").name == "Joueur3"
    assert hand.get_player_by_position("SB").name == "Joueur1"
    assert hand.get_player_by_position("BB").name == "Joueur2"


def test_showdown_hand_stacks():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    assert hand.get_player_by_name("Joueur1").stack == 450
    assert hand.stack_in_bb("BTN") == 29.5
    assert hand.stack_in_bb("SB") == 22.5


def test_showdown_hand_preflop_actions():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    # La SB a posté 10 puis "calls 30" : elle a misé 40 au total.
    assert describe_preflop(hand) == ["BTN RAISE 40.0", "SB CALL 40.0", "BB FOLD 0.0"]


def test_blinds_are_not_actions():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    first_action = hand.actions[0]
    assert first_action.position == "BTN"
    assert first_action.kind == "RAISE"


def test_actions_after_preflop_have_their_street():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    # 3 actions préflop, puis 2 checks sur chaque street.
    assert len(hand.actions) == 9
    assert hand.actions[3].street == "FLOP"
    assert hand.actions[3].kind == "CHECK"
    assert hand.actions[8].street == "RIVER"


def test_showdown_cards_are_read():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    assert hand.went_to_showdown
    assert hand.get_player_by_position("SB").cards == "9s 7h"
    assert hand.get_player_by_position("BTN").cards == "Qs Th"
    # La BB a foldé : ses cartes restent inconnues.
    assert hand.get_player_by_position("BB").cards is None


def test_dealt_cards_are_kept_apart_from_shown_cards():
    hand = load_fixture_hand("open_btn_call_sb_showdown.txt")
    button = hand.get_player_by_position("BTN")
    assert button.dealt_cards == "Qs Th"


# --- Autres fixtures --------------------------------------------------------


def test_call_without_showdown_has_no_shown_cards():
    hand = load_fixture_hand("open_btn_call_sb_sans_showdown.txt")
    assert describe_preflop(hand) == ["BTN RAISE 60.0", "SB CALL 60.0", "BB FOLD 0.0"]
    assert not hand.went_to_showdown
    for player in hand.players:
        assert player.cards is None


def test_sb_fold():
    hand = load_fixture_hand("open_btn_fold_sb.txt")
    assert describe_preflop(hand) == ["BTN RAISE 40.0", "SB FOLD 0.0", "BB FOLD 0.0"]


def test_sb_3bet():
    hand = load_fixture_hand("open_btn_3bet_sb.txt")
    assert describe_preflop(hand) == ["BTN RAISE 40.0", "SB RAISE 120.0", "BB FOLD 0.0", "BTN FOLD 0.0"]


def test_sb_3bet_all_in_is_detected():
    hand = load_fixture_hand("open_btn_3bet_sb_tapis.txt")
    assert describe_preflop(hand) == ["BTN RAISE 40.0", "SB RAISE 510.0 ALLIN", "BB FOLD 0.0", "BTN FOLD 0.0"]


def test_button_open_all_in_is_detected():
    hand = load_fixture_hand("open_btn_tapis.txt")
    first_action = hand.preflop_actions()[0]
    assert first_action.position == "BTN"
    assert first_action.kind == "RAISE"
    assert first_action.amount == 505
    assert first_action.is_all_in
    # Le montant total de la relance est égal au tapis du bouton.
    assert first_action.amount == hand.get_player_by_position("BTN").stack


def test_button_limp_is_a_call():
    hand = load_fixture_hand("limp_btn.txt")
    assert describe_preflop(hand) == ["BTN CALL 20.0", "SB FOLD 0.0", "BB RAISE 50.0", "BTN FOLD 0.0"]


def test_button_fold():
    hand = load_fixture_hand("fold_btn.txt")
    assert describe_preflop(hand) == ["BTN FOLD 0.0", "SB FOLD 0.0"]


def test_stack_exactly_15_bb():
    hand = load_fixture_hand("tapis_sb_15bb_pile.txt")
    assert hand.stack_in_bb("SB") == 15


def test_short_stacks_in_bb():
    hand = load_fixture_hand("tapis_sb_moins_15bb.txt")
    assert hand.stack_in_bb("SB") == 13.6
    hand = load_fixture_hand("tapis_btn_moins_15bb.txt")
    assert hand.stack_in_bb("BTN") == 12.45


def test_two_players_hand_has_no_button_position():
    hand = load_fixture_hand("deux_joueurs.txt")
    assert len(hand.players) == 2
    # En heads-up, le bouton paye la petite blinde : il a la position SB.
    assert hand.get_player_by_position("SB").seat == hand.button_seat
    assert hand.get_player_by_position("BB") is not None
    assert hand.get_player_by_position("BTN") is None
    assert hand.stack_in_bb("BTN") is None


def test_four_players_hand_positions():
    hand = load_fixture_hand("quatre_joueurs_invente.txt")
    assert len(hand.players) == 4
    assert hand.get_player_by_position("BTN").name == "Joueur3"
    assert hand.get_player_by_position("SB").name == "Joueur4"
    assert hand.get_player_by_position("BB").name == "Joueur1"
    # Le quatrième joueur n'est ni BTN, ni SB, ni BB.
    assert hand.get_player_by_name("Joueur2").position is None


# --- Cas construits à la main -----------------------------------------------

# Une main courte et valide, qui sert de base aux tests ci-dessous.
VALID_HAND = """Winamax Poker - Tournament "Expresso" buyIn: 1.86€ + 0.14€ level: 1 - HandId: #1-1-1 - Holdem no limit (10/20) - 2026/10/17 15:00:00 UTC
Table: 'Expresso(1)#0' 3-max (real money) Seat #1 is the button
Seat 1: Joueur1 (500)
Seat 2: Joueur2 (500)
Seat 3: Joueur3 (500)
*** ANTE/BLINDS ***
Joueur2 posts small blind 10
Joueur3 posts big blind 20
*** PRE-FLOP ***
Joueur1 raises 20 to 40
Joueur2 folds
Joueur3 folds
Joueur1 collected 60 from pot
*** SUMMARY ***
Total pot 60 | No rake
Seat 1: Joueur1 (button) won 60"""


def test_valid_hand_is_read():
    result = parse_text(VALID_HAND)
    assert len(result["hands"]) == 1
    assert result["ignored_hands"] == []


def test_malformed_hand_is_ignored_without_crash():
    malformed_hand = VALID_HAND.replace("HandId: #1-1-1", "HandId: #2-2-2").replace(
        "Joueur2 folds", "Joueur2 fait n'importe quoi"
    )
    text = VALID_HAND + "\n\n\n" + malformed_hand
    result = parse_text(text)
    # La main valide est lue, la main malformée est ignorée avec sa raison.
    assert len(result["hands"]) == 1
    assert len(result["ignored_hands"]) == 1
    assert result["ignored_hands"][0]["hand_id"] == "2-2-2"
    assert "Joueur2 fait n'importe quoi" in result["ignored_hands"][0]["reason"]


def test_unknown_player_line_is_ignored():
    text = VALID_HAND.replace("Joueur2 folds", "Inconnu folds")
    result = parse_text(text)
    assert len(result["hands"]) == 0
    assert "Inconnu folds" in result["ignored_hands"][0]["reason"]


def test_hand_without_big_blind_is_ignored():
    text = VALID_HAND.replace("Joueur3 posts big blind 20\n", "")
    result = parse_text(text)
    assert len(result["hands"]) == 0
    assert result["ignored_hands"][0]["reason"] == "Aucun joueur ne paye la grosse blinde"


def test_hand_without_preflop_is_ignored():
    text = VALID_HAND.split("*** PRE-FLOP ***")[0]
    result = parse_text(text)
    assert len(result["hands"]) == 0
    assert "PRE-FLOP" in result["ignored_hands"][0]["reason"]


def test_voluntary_show_without_showdown():
    # Tout le monde folde et le gagnant montre quand même ses cartes.
    text = VALID_HAND.replace(
        "Joueur1 collected 60 from pot",
        "Joueur1 shows [Kd Ks] (One pair : Kings)\nJoueur1 collected 60 from pot",
    )
    result = parse_text(text)
    hand = result["hands"][0]
    assert not hand.went_to_showdown
    assert hand.get_player_by_name("Joueur1").cards == "Kd Ks"
    # La ligne "shows" n'est pas une action.
    assert len(hand.actions) == 3


def test_name_with_space_and_prefix_of_another_name():
    text = (
        VALID_HAND.replace("Joueur1", "Max 75")
        .replace("Joueur2", "Max")
    )
    result = parse_text(text)
    hand = result["hands"][0]
    assert hand.get_player_by_position("BTN").name == "Max 75"
    assert hand.get_player_by_position("SB").name == "Max"
    assert describe_preflop(hand) == ["BTN RAISE 40.0", "SB FOLD 0.0", "BB FOLD 0.0"]


def test_blind_posted_all_in():
    text = VALID_HAND.replace("Seat 3: Joueur3 (500)", "Seat 3: Joueur3 (15)").replace(
        "Joueur3 posts big blind 20", "Joueur3 posts big blind 15 and is all-in"
    )
    result = parse_text(text)
    hand = result["hands"][0]
    assert hand.get_player_by_position("BB").name == "Joueur3"


def test_call_amount_is_total_including_blind():
    text = VALID_HAND.replace("Joueur2 folds", "Joueur2 calls 30").replace(
        "Joueur3 folds", "Joueur3 calls 20"
    )
    hand = parse_text(text)["hands"][0]
    assert describe_preflop(hand) == ["BTN RAISE 40.0", "SB CALL 40.0", "BB CALL 40.0"]


def test_latin1_file_is_read(tmp_path):
    # tmp_path est un dossier temporaire fourni par pytest.
    file_path = tmp_path / "latin1.txt"
    # Le symbole € n'existe pas en latin-1 : on le retire, et on met un pseudo accentué.
    text = VALID_HAND.replace("€", "").replace("Joueur1", "Joueurééé")
    file_path.write_bytes(text.encode("latin-1"))
    result = parse_file(str(file_path))
    assert len(result["hands"]) == 1
    assert result["hands"][0].get_player_by_position("BTN").name == "Joueurééé"


def test_utf8_file_with_bom_is_read(tmp_path):
    file_path = tmp_path / "bom.txt"
    file_path.write_bytes(VALID_HAND.encode("utf-8-sig"))
    result = parse_file(str(file_path))
    assert len(result["hands"]) == 1
    assert result["hands"][0].hand_id == "1-1-1"


def test_windows_line_endings_are_accepted():
    text = VALID_HAND.replace("\n", "\r\n")
    result = parse_text(text)
    assert len(result["hands"]) == 1


# --- Fichier envoyé par l'interface (octets) --------------------------------


def test_uploaded_utf8_bytes_are_decoded():
    text = decode_history_bytes(VALID_HAND.encode("utf-8"))
    result = parse_text(text)
    assert len(result["hands"]) == 1


def test_uploaded_bytes_with_bom_are_decoded():
    text = decode_history_bytes(VALID_HAND.encode("utf-8-sig"))
    # Le BOM est retiré : le texte commence directement par "Winamax Poker".
    assert text.startswith("Winamax Poker")


def test_uploaded_latin1_bytes_are_decoded():
    text = decode_history_bytes("Joueur été".encode("latin-1"))
    assert text == "Joueur été"