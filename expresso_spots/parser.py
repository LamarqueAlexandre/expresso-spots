"""
Parseur d'historiques Winamax : transforme un fichier texte en liste de mains (Hand).

Point d'entrée principal : parse_file(chemin) ou parse_text(texte).

Fonctionnement général :
1. On découpe le texte en mains (chaque main commence par "Winamax Poker").
2. Chaque main est lue ligne par ligne. Les lignes "*** ... ***" découpent la main
   en sections (en-tête, blindes, préflop, flop, turn, river, showdown, résumé).
3. Chaque ligne est lue par la fonction qui correspond à sa section.
4. Si une ligne n'est pas reconnue, la main est IGNORÉE (pas de plantage) et
   on note pourquoi dans la liste des mains ignorées.

Aucune expression régulière n'est utilisée : les méthodes de chaîne
(startswith, split, index...) suffisent pour ce format.
"""

from expresso_spots.models import (
    ACTION_BET,
    ACTION_CALL,
    ACTION_CHECK,
    ACTION_FOLD,
    ACTION_RAISE,
    POSITION_BIG_BLIND,
    POSITION_BUTTON,
    POSITION_SMALL_BLIND,
    STREET_FLOP,
    STREET_PREFLOP,
    STREET_RIVER,
    STREET_TURN,
    Action,
    Hand,
    Player,
)


# --- Repères dans le texte -------------------------------------------------

# Chaque main commence par une ligne qui débute ainsi.
HAND_START = "Winamax Poker"

# Dans la première ligne : "... - HandId: #5172839163690483713-4-1792251452 - ..."
HAND_ID_MARKER = "HandId: #"

# Dans la première ligne : "... - Holdem no limit (10/20) - ..."
BLINDS_MARKER = "Holdem no limit ("

# Deuxième ligne : "Table: 'Expresso(1204395472)#0' 3-max (real money) Seat #3 is the button"
TABLE_LINE_START = "Table: "
BUTTON_SEAT_MARKER = "Seat #"

# Suffixe ajouté par Winamax quand une mise met le joueur à tapis.
# Exemple : "Joueur3 raises 485 to 505 and is all-in"
ALL_IN_SUFFIX = " and is all-in"

# Préfixe des lignes qui donnent les cartes de l'auteur de l'historique.
# Exemple : "Dealt to Joueur3 [Qs Th]"
DEALT_TO_PREFIX = "Dealt to "

# --- Sections d'une main ---------------------------------------------------

SECTION_HEADER = "HEADER"
SECTION_BLINDS = "BLINDS"
SECTION_SHOWDOWN = "SHOWDOWN"
SECTION_SUMMARY = "SUMMARY"
# Les sections préflop, flop, turn et river portent le même nom que les
# tours d'enchères (STREET_PREFLOP, etc.) : c'est plus simple pour créer les actions.
BETTING_SECTIONS = [STREET_PREFLOP, STREET_FLOP, STREET_TURN, STREET_RIVER]


# =========================================================================
# Lecture du fichier et découpage en mains
# =========================================================================


def read_history_file(file_path: str) -> str:
    """
    Lit un fichier d'historique et renvoie son contenu en texte.

    On essaie d'abord l'encodage "utf-8-sig" (UTF-8, qui ignore le BOM
    éventuel en début de fichier). Si le fichier n'est pas en UTF-8,
    on réessaie en "latin-1", qui accepte n'importe quel octet.
    """
    try:
        with open(file_path, "r", encoding="utf-8-sig") as history_file:
            return history_file.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="latin-1") as history_file:
            return history_file.read()


def decode_history_bytes(file_content: bytes) -> str:
    """
    Transforme le contenu brut d'un fichier (des octets) en texte.

    Sert à l'interface : un fichier envoyé par le navigateur arrive sous forme
    d'octets, pas sous forme de chemin sur le disque. Mêmes règles d'encodage
    que read_history_file : "utf-8-sig", puis "latin-1" en secours.

    Exemple : decode_history_bytes(b"Winamax Poker") -> "Winamax Poker"
    """
    try:
        return file_content.decode("utf-8-sig")
    except UnicodeDecodeError:
        return file_content.decode("latin-1")


def split_into_hand_texts(text: str) -> list:
    """
    Découpe le texte complet en mains.

    Renvoie une liste de textes, un par main. Les lignes vides en fin de main
    sont retirées. Le texte avant la première ligne "Winamax Poker" est ignoré.
    """
    hand_texts = []
    current_lines = []
    for line in text.split("\n"):
        if line.startswith(HAND_START):
            if len(current_lines) > 0:
                hand_texts.append("\n".join(current_lines).strip())
            current_lines = []
        current_lines.append(line)
    if len(current_lines) > 0 and current_lines[0].startswith(HAND_START):
        hand_texts.append("\n".join(current_lines).strip())
    return hand_texts


def parse_file(file_path: str) -> dict:
    """
    Lit un fichier d'historique et le transforme en mains.

    Renvoie le même dictionnaire que parse_text.
    """
    text = read_history_file(file_path)
    return parse_text(text)


def parse_text(text: str) -> dict:
    """
    Transforme le texte d'un historique en mains.

    Renvoie un dictionnaire :
        "hands"         : liste des Hand lues correctement ;
        "ignored_hands" : liste des mains ignorées, chacune sous la forme
                          {"hand_id": "...", "reason": "..."}.
    """
    hands = []
    ignored_hands = []
    for hand_text in split_into_hand_texts(text):
        try:
            hand = parse_hand(hand_text)
            hands.append(hand)
        except ValueError as error:
            # parse_hand signale une main illisible avec un ValueError.
            # On ne plante pas : on note la main et la raison, et on continue.
            ignored = {
                "hand_id": find_hand_id_or_unknown(hand_text),
                "reason": str(error),
            }
            ignored_hands.append(ignored)
    result = {
        "hands": hands,
        "ignored_hands": ignored_hands,
    }
    return result


# =========================================================================
# Lecture d'une main
# =========================================================================


def parse_hand(hand_text: str) -> Hand:
    """
    Transforme le texte d'une main en objet Hand.

    Lève une ValueError (avec un message en français) si la main ne peut pas être lue.
    """
    lines = hand_text.split("\n")
    first_line = lines[0]

    hand = Hand(read_hand_id(first_line))
    hand.raw_text = hand_text
    read_blind_levels(hand, first_line)

    section = SECTION_HEADER
    seen_preflop = False

    # Montant total misé par chaque joueur sur le tour d'enchères en cours.
    # Clé : pseudo, valeur : montant. Sert à calculer le total après un "calls".
    street_bets = {}

    for raw_line in lines[1:]:
        # rstrip enlève les espaces et retours chariot "\r" en fin de ligne.
        line = raw_line.rstrip()
        if line == "":
            continue

        if line.startswith("*** "):
            section = read_section_marker(line)
            if section == STREET_PREFLOP:
                # Les blindes sont lues : on peut fixer les positions.
                assign_positions(hand)
                seen_preflop = True
            elif section in BETTING_SECTIONS:
                # Nouveau tour d'enchères après le préflop : les mises repartent de zéro.
                street_bets = {}
            elif section == SECTION_SHOWDOWN:
                hand.went_to_showdown = True
            continue

        if section == SECTION_HEADER:
            parse_header_line(hand, line)
        elif section == SECTION_BLINDS:
            parse_blinds_line(hand, line, street_bets)
        elif section in BETTING_SECTIONS:
            parse_action_line(hand, line, section, street_bets)
        elif section == SECTION_SHOWDOWN:
            parse_showdown_line(hand, line)
        elif section == SECTION_SUMMARY:
            parse_summary_line(hand, line)

    if not seen_preflop:
        raise ValueError("Section *** PRE-FLOP *** absente")
    return hand


def read_hand_id(first_line: str) -> str:
    """
    Lit l'identifiant de la main dans la première ligne.

    Exemple : "... - HandId: #5172839163690483713-4-1792251452 - ..."
              -> "5172839163690483713-4-1792251452"
    """
    if HAND_ID_MARKER not in first_line:
        raise ValueError("HandId introuvable dans la première ligne : " + first_line)
    text_after_marker = first_line.split(HAND_ID_MARKER)[1]
    hand_id = text_after_marker.split(" ")[0]
    return hand_id


def find_hand_id_or_unknown(hand_text: str) -> str:
    """Renvoie l'identifiant de la main, ou "inconnu" s'il est illisible."""
    first_line = hand_text.split("\n")[0]
    try:
        return read_hand_id(first_line)
    except ValueError:
        return "inconnu"


def read_blind_levels(hand: Hand, first_line: str):
    """
    Lit la petite et la grosse blinde dans la première ligne, et les range dans la main.

    Exemple : "... - Holdem no limit (10/20) - ..." -> small_blind = 10, big_blind = 20
    """
    if BLINDS_MARKER not in first_line:
        raise ValueError("Niveau de blindes introuvable dans la première ligne : " + first_line)
    text_after_marker = first_line.split(BLINDS_MARKER)[1]
    blinds_text = text_after_marker.split(")")[0]
    blind_parts = blinds_text.split("/")
    if len(blind_parts) != 2:
        raise ValueError("Niveau de blindes illisible : " + blinds_text)
    hand.small_blind = read_amount(blind_parts[0], first_line)
    hand.big_blind = read_amount(blind_parts[1], first_line)
    if hand.big_blind <= 0:
        raise ValueError("Grosse blinde nulle : " + first_line)


def read_section_marker(line: str) -> str:
    """
    Renvoie le nom de la section annoncée par une ligne "*** ... ***".

    Exemples :
        "*** ANTE/BLINDS ***"        -> "BLINDS"
        "*** PRE-FLOP ***"           -> "PREFLOP"
        "*** FLOP *** [4h 7c 8s]"    -> "FLOP"
    """
    if line.startswith("*** ANTE/BLINDS ***"):
        return SECTION_BLINDS
    if line.startswith("*** PRE-FLOP ***"):
        return STREET_PREFLOP
    if line.startswith("*** FLOP ***"):
        return STREET_FLOP
    if line.startswith("*** TURN ***"):
        return STREET_TURN
    if line.startswith("*** RIVER ***"):
        return STREET_RIVER
    if line.startswith("*** SHOW DOWN ***"):
        return SECTION_SHOWDOWN
    if line.startswith("*** SUMMARY ***"):
        return SECTION_SUMMARY
    raise ValueError("Section inconnue : " + line)


# =========================================================================
# Outils communs
# =========================================================================


def read_amount(text: str, line: str) -> float:
    """
    Convertit un montant écrit en texte en nombre décimal.

    line est la ligne complète, utilisée seulement pour le message d'erreur.
    Exemple : read_amount("485", ...) -> 485.0
    """
    try:
        return float(text)
    except ValueError:
        raise ValueError("Montant illisible '" + text + "' dans la ligne : " + line)


def read_cards_between_brackets(text: str, line: str) -> str:
    """
    Renvoie les cartes écrites entre crochets.

    Exemple : "Joueur3 [Qs Th]" -> "Qs Th"
    """
    if "[" not in text or "]" not in text:
        raise ValueError("Cartes introuvables dans la ligne : " + line)
    start = text.index("[") + 1
    end = text.index("]")
    return text[start:end]


def remove_all_in_suffix(text: str) -> list:
    """
    Retire le suffixe " and is all-in" s'il est présent.

    Renvoie une liste de deux éléments : [texte sans le suffixe, True/False].
    Exemple : "raises 485 to 505 and is all-in" -> ["raises 485 to 505", True]
              "calls 30"                        -> ["calls 30", False]
    """
    if text.endswith(ALL_IN_SUFFIX):
        text_without_suffix = text[: len(text) - len(ALL_IN_SUFFIX)]
        return [text_without_suffix, True]
    return [text, False]


def find_player_at_start(hand: Hand, text: str):
    """
    Renvoie le joueur dont le pseudo est au début du texte, ou None.

    Les pseudos sont essayés du plus long au plus court : si deux joueurs
    s'appellent "Max" et "Max 75", le texte "Max 75 folds" doit trouver "Max 75".
    Le pseudo doit être suivi d'un espace, pour ne pas reconnaître "Max" dans "Max75".
    """
    players_longest_name_first = sort_players_longest_name_first(hand.players)
    for player in players_longest_name_first:
        if text.startswith(player.name + " "):
            return player
    return None


def get_name_length(player: Player) -> int:
    """Renvoie la longueur du pseudo d'un joueur (sert de critère de tri)."""
    return len(player.name)


def sort_players_longest_name_first(players: list) -> list:
    """
    Renvoie une copie de la liste des joueurs, du pseudo le plus long au plus court.

    sorted(..., key=get_name_length) trie selon la valeur renvoyée par get_name_length
    pour chaque joueur ; reverse=True met les plus grandes valeurs en premier.
    """
    return sorted(players, key=get_name_length, reverse=True)


def read_text_after_player(hand: Hand, line: str) -> list:
    """
    Sépare une ligne qui commence par un pseudo en [joueur, reste de la ligne].

    Exemple : "Joueur3 raises 20 to 40" -> [le Player Joueur3, "raises 20 to 40"]
    Lève une ValueError si la ligne ne commence par aucun pseudo de la main.
    """
    player = find_player_at_start(hand, line)
    if player is None:
        raise ValueError("Ligne non reconnue (aucun joueur connu au début) : " + line)
    rest_of_line = line[len(player.name) + 1:]
    return [player, rest_of_line]


# =========================================================================
# Lecture ligne par ligne, selon la section
# =========================================================================


def parse_header_line(hand: Hand, line: str):
    """
    Lit une ligne de l'en-tête (entre la première ligne et "*** ANTE/BLINDS ***").

    Lignes reconnues :
        "Table: 'Expresso(1204395472)#0' 3-max (real money) Seat #3 is the button"
        "Seat 1: Joueur1 (450)"
    """
    if line.startswith(TABLE_LINE_START):
        hand.button_seat = read_button_seat(line)
    elif line.startswith("Seat "):
        player = read_seat_line(line)
        hand.players.append(player)
    else:
        raise ValueError("Ligne d'en-tête non reconnue : " + line)


def read_button_seat(table_line: str) -> int:
    """
    Lit le numéro du siège du bouton dans la ligne "Table: ...".

    Exemple : "Table: 'Expresso(1204395472)#0' 3-max (real money) Seat #3 is the button" -> 3
    """
    if BUTTON_SEAT_MARKER not in table_line:
        raise ValueError("Siège du bouton introuvable : " + table_line)
    text_after_marker = table_line.split(BUTTON_SEAT_MARKER)[1]
    seat_text = text_after_marker.split(" ")[0]
    if not seat_text.isdigit():
        raise ValueError("Siège du bouton illisible : " + table_line)
    return int(seat_text)


def read_seat_line(line: str) -> Player:
    """
    Lit une ligne de siège de l'en-tête et renvoie le Player correspondant.

    Format : "Seat <numéro>: <pseudo> (<tapis>)"
    Exemple : "Seat 3: Le Grand (Max) (590)" -> Player("Le Grand (Max)", 3, 590.0)

    Le pseudo est le texte entre ": " et le DERNIER " (" : un pseudo peut
    contenir des espaces ou des parenthèses.
    """
    if ": " not in line or " (" not in line or not line.endswith(")"):
        raise ValueError("Ligne de siège non reconnue : " + line)
    colon_position = line.index(": ")
    last_parenthesis_position = line.rindex(" (")

    seat_text = line[len("Seat "):colon_position]
    if not seat_text.isdigit():
        raise ValueError("Numéro de siège illisible : " + line)

    name = line[colon_position + 2:last_parenthesis_position]
    # Le tapis est entre le dernier " (" et la parenthèse fermante finale.
    stack_text = line[last_parenthesis_position + 2:len(line) - 1]
    stack = read_amount(stack_text, line)

    return Player(name, int(seat_text), stack)


def parse_blinds_line(hand: Hand, line: str, street_bets: dict):
    """
    Lit une ligne de la section "*** ANTE/BLINDS ***".

    Lignes reconnues :
        "Joueur1 posts small blind 10"                -> le joueur devient SB
        "Joueur2 posts big blind 20"                  -> le joueur devient BB
        "Joueur2 posts big blind 40 and is all-in"    -> idem, blinde payée à tapis
        "Joueur1 posts ante 5"                        -> ignorée (pas d'antes en Expresso)
        "Dealt to Joueur3 [Qs Th]"                    -> cartes de l'auteur de l'historique

    Les blindes ne sont PAS des actions, mais leur montant compte dans les mises
    du préflop : une SB qui a posté 10 puis "calls 30" a misé 40 au total.
    """
    if line.startswith(DEALT_TO_PREFIX):
        text_after_prefix = line[len(DEALT_TO_PREFIX):]
        player = find_player_at_start(hand, text_after_prefix)
        if player is None:
            raise ValueError("Joueur inconnu dans la ligne : " + line)
        player.dealt_cards = read_cards_between_brackets(text_after_prefix, line)
        return

    parts = read_text_after_player(hand, line)
    player = parts[0]
    rest_of_line = remove_all_in_suffix(parts[1])[0]

    if rest_of_line.startswith("posts small blind "):
        amount_text = rest_of_line[len("posts small blind "):]
        player.position = POSITION_SMALL_BLIND
        street_bets[player.name] = read_amount(amount_text, line)
    elif rest_of_line.startswith("posts big blind "):
        amount_text = rest_of_line[len("posts big blind "):]
        player.position = POSITION_BIG_BLIND
        street_bets[player.name] = read_amount(amount_text, line)
    elif rest_of_line.startswith("posts ante "):
        # L'ante est une mise forcée : ce n'est pas une action volontaire,
        # et elle ne compte pas dans les mises du tour d'enchères.
        return
    else:
        raise ValueError("Ligne de blindes non reconnue : " + line)


def assign_positions(hand: Hand):
    """
    Donne la position BTN au joueur assis sur le siège du bouton, et vérifie la cohérence.

    Les positions SB et BB ont déjà été données en lisant les lignes "posts ... blind".
    Règles :
    - à 3 joueurs ou plus, le bouton ne paye aucune blinde : il devient "BTN" ;
    - à 2 joueurs (heads-up), le bouton paye la petite blinde : il reste "SB"
      et il n'y a pas de "BTN" ;
    - avec 4 joueurs ou plus, les joueurs restants n'ont pas de position (None).
    """
    if hand.get_player_by_position(POSITION_SMALL_BLIND) is None:
        raise ValueError("Aucun joueur ne paye la petite blinde")
    if hand.get_player_by_position(POSITION_BIG_BLIND) is None:
        raise ValueError("Aucun joueur ne paye la grosse blinde")

    button_player = None
    for player in hand.players:
        if player.seat == hand.button_seat:
            button_player = player
    if button_player is None:
        raise ValueError("Aucun joueur sur le siège du bouton (" + str(hand.button_seat) + ")")

    player_count = len(hand.players)
    if player_count == 2:
        if button_player.position != POSITION_SMALL_BLIND:
            raise ValueError("À 2 joueurs, le bouton devrait payer la petite blinde")
        return

    if button_player.position is not None:
        raise ValueError("Le bouton paye une blinde alors qu'il y a " + str(player_count) + " joueurs")
    button_player.position = POSITION_BUTTON


def parse_action_line(hand: Hand, line: str, street: str, street_bets: dict):
    """
    Lit une ligne d'action d'un tour d'enchères (préflop, flop, turn, river).

    Lignes reconnues (avec " and is all-in" possible à la fin) :
        "Joueur2 folds"
        "Joueur1 checks"
        "Joueur1 calls 30"            -> montant AJOUTÉ par le joueur
        "Joueur1 bets 60"
        "Joueur3 raises 20 to 40"     -> relance DE 20, POUR UN TOTAL DE 40
        "Joueur1 collected 80 from pot"  -> ignorée (gain, pas une action)
        "Joueur1 shows [Kd Ks] (...)"    -> cartes montrées volontairement, pas une action

    Ajoute une Action à hand.actions, avec le montant total misé sur ce tour.
    """
    parts = read_text_after_player(hand, line)
    player = parts[0]
    rest_of_line = parts[1]

    if rest_of_line.startswith("collected "):
        # Quand tout le monde folde, le gain est annoncé dans la section en cours.
        return

    if rest_of_line.startswith("shows "):
        # Le gagnant montre ses cartes VOLONTAIREMENT après que tout le monde a foldé.
        # Ce n'est pas un showdown (went_to_showdown reste False), mais les cartes
        # sont visibles : on les note.
        # Exemple : "Joueur1 shows [Kd Ks] (One pair : Kings)"
        player.cards = read_cards_between_brackets(rest_of_line, line)
        return

    suffix_check = remove_all_in_suffix(rest_of_line)
    action_text = suffix_check[0]
    is_all_in = suffix_check[1]

    words = action_text.split(" ")
    action_word = words[0]
    # Ce que le joueur a déjà misé sur ce tour (sa blinde au préflop, sinon 0).
    already_bet = 0.0
    if player.name in street_bets:
        already_bet = street_bets[player.name]

    if action_word == "folds" and len(words) == 1:
        kind = ACTION_FOLD
        total_amount = 0.0
    elif action_word == "checks" and len(words) == 1:
        kind = ACTION_CHECK
        total_amount = 0.0
    elif action_word == "calls" and len(words) == 2:
        kind = ACTION_CALL
        added_amount = read_amount(words[1], line)
        total_amount = already_bet + added_amount
    elif action_word == "bets" and len(words) == 2:
        kind = ACTION_BET
        added_amount = read_amount(words[1], line)
        total_amount = already_bet + added_amount
    elif action_word == "raises" and len(words) == 4 and words[2] == "to":
        kind = ACTION_RAISE
        total_amount = read_amount(words[3], line)
    else:
        raise ValueError("Action non reconnue : " + line)

    if kind == ACTION_CALL or kind == ACTION_BET or kind == ACTION_RAISE:
        street_bets[player.name] = total_amount

    action = Action(player.name, player.position, street, kind, total_amount, is_all_in)
    hand.actions.append(action)


def parse_showdown_line(hand: Hand, line: str):
    """
    Lit une ligne de la section "*** SHOW DOWN ***".

    Lignes reconnues :
        "Joueur1 shows [9s 7h] (Two pairs : 8 and 7)"  -> cartes montrées
        "Joueur1 collected 100 from pot"               -> ignorée
        "Joueur1 collected 1332 from side pot 1"       -> ignorée
    """
    parts = read_text_after_player(hand, line)
    player = parts[0]
    rest_of_line = parts[1]

    if rest_of_line.startswith("shows "):
        player.cards = read_cards_between_brackets(rest_of_line, line)
    elif rest_of_line.startswith("collected "):
        return
    else:
        raise ValueError("Ligne de showdown non reconnue : " + line)


def parse_summary_line(hand: Hand, line: str):
    """
    Lit une ligne de la section "*** SUMMARY ***".

    Seules les cartes montrées nous intéressent, au cas où elles ne seraient
    pas dans la section showdown :
        "Seat 1: Joueur1 (small blind) showed [9s 7h] and won 100 with Two pairs : 8 and 7"

    Lignes ignorées : "Total pot ...", "Board: [...]", et les lignes "Seat ..." sans cartes.
    """
    if line.startswith("Total pot ") or line.startswith("Board: "):
        return
    if not line.startswith("Seat ") or ": " not in line:
        raise ValueError("Ligne de résumé non reconnue : " + line)

    text_after_seat = line[line.index(": ") + 2:]
    player = find_player_at_start(hand, text_after_seat)
    if player is None:
        raise ValueError("Joueur inconnu dans le résumé : " + line)

    if " showed [" in text_after_seat and player.cards is None:
        text_from_showed = text_after_seat.split(" showed ")[1]
        player.cards = read_cards_between_brackets(text_from_showed, line)
