"""
Anonymise un historique de mains Winamax.

Remplace chaque pseudo de joueur par un nom neutre (Joueur1, Joueur2, ...)
pour pouvoir copier des mains dans tests/fixtures/ sans publier de vrais pseudos.

Usage :
    python anonymize.py data/historique.txt tests/fixtures/nom_du_cas.txt
"""

import sys


# Chaque main d'un historique Winamax commence par une ligne qui débute ainsi.
HAND_START = "Winamax Poker"

# Les lignes qui commencent par un de ces textes ne commencent jamais par un pseudo.
# On ne cherche donc pas de pseudo au début de ces lignes.
# Exemple : sans cette liste, un joueur nommé "Board" verrait remplacer
# le début de la ligne "Board: [2c 7d 9h]".
LINES_WITHOUT_NAME_AT_START = [
    HAND_START,
    "Table: ",
    "*** ",
    "Board: ",
    "Total pot ",
]

# Préfixe des lignes qui annoncent les cartes du joueur, ex. "Dealt to Joueur1 [Ah Kd]".
DEALT_TO_PREFIX = "Dealt to "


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


def split_into_hands(lines: list) -> list:
    """
    Découpe la liste des lignes du fichier en mains.

    Reçoit : la liste de toutes les lignes du fichier.
    Renvoie : une liste de mains, chaque main étant une liste de lignes.

    Une nouvelle main commence à chaque ligne qui débute par "Winamax Poker".
    Les lignes vides entre deux mains restent attachées à la main précédente,
    pour pouvoir reconstruire le fichier à l'identique.
    """
    hands = []
    current_hand = []
    for line in lines:
        if line.startswith(HAND_START) and len(current_hand) > 0:
            hands.append(current_hand)
            current_hand = []
        current_hand.append(line)
    if len(current_hand) > 0:
        hands.append(current_hand)
    return hands


def extract_name_from_seat_line(line: str) -> str:
    """
    Renvoie le pseudo contenu dans une ligne de siège du début de main.

    Le pseudo est le texte entre "Seat N: " et le DERNIER " (".
    On prend le dernier " (" car un pseudo peut lui-même contenir des parenthèses.

    Exemple : "Seat 3: Le Grand (Max) (1500)" -> "Le Grand (Max)"
    """
    name_start = line.index(": ") + 2
    name_end = line.rindex(" (")
    return line[name_start:name_end]


def is_header_seat_line(line: str) -> bool:
    """
    Dit si la ligne est une ligne de siège du début de main, avec le tapis.

    Exemple reconnu : "Seat 2: Joueur2 (950)"
    Les lignes "Seat ..." du résumé (SUMMARY) ne sont pas lues ici :
    find_player_names s'arrête avant d'y arriver.
    """
    if not line.startswith("Seat "):
        return False
    if ": " not in line:
        return False
    if " (" not in line:
        return False
    if not line.endswith(")"):
        return False
    return True


def find_player_names(hand_lines: list) -> list:
    """
    Renvoie la liste des pseudos des joueurs d'une main.

    Les pseudos sont lus dans les lignes "Seat N: <pseudo> (<tapis>)"
    situées au début de la main, avant la première ligne "*** ".
    """
    names = []
    for line in hand_lines:
        if line.startswith("*** "):
            # Fin de l'en-tête de la main : les sièges sont tous lus.
            break
        if is_header_seat_line(line):
            name = extract_name_from_seat_line(line)
            names.append(name)
    return names


def get_neutral_name(real_name: str, neutral_names: dict) -> str:
    """
    Renvoie le nom neutre associé à un pseudo, en le créant si besoin.

    neutral_names est un dictionnaire {pseudo réel: nom neutre} partagé
    par tout le fichier : le même pseudo garde donc le même nom neutre
    dans toutes les mains.

    Exemple : le premier pseudo rencontré devient "Joueur1", le deuxième "Joueur2", etc.
    """
    if real_name not in neutral_names:
        player_number = len(neutral_names) + 1
        neutral_names[real_name] = "Joueur" + str(player_number)
    return neutral_names[real_name]


def split_line_prefix(line: str) -> list:
    """
    Sépare le début fixe d'une ligne de la partie qui commence par un pseudo.

    Renvoie une liste de deux textes : [préfixe, reste de la ligne].
    Le pseudo, s'il y en a un, se trouve au tout début du "reste".

    Exemples :
        "Seat 2: Joueur2 (950)"      -> ["Seat 2: ", "Joueur2 (950)"]
        "Dealt to Joueur1 [Ah Kd]"   -> ["Dealt to ", "Joueur1 [Ah Kd]"]
        "Joueur1 raises 50 to 100"   -> ["", "Joueur1 raises 50 to 100"]
    """
    if line.startswith("Seat ") and ": " in line:
        prefix_end = line.index(": ") + 2
        return [line[:prefix_end], line[prefix_end:]]
    if line.startswith(DEALT_TO_PREFIX):
        return [DEALT_TO_PREFIX, line[len(DEALT_TO_PREFIX):]]
    return ["", line]


def has_no_name_at_start(line: str) -> bool:
    """Dit si la ligne fait partie de celles qui ne commencent jamais par un pseudo."""
    for start in LINES_WITHOUT_NAME_AT_START:
        if line.startswith(start):
            return True
    return False


def replace_name_in_line(line: str, names_longest_first: list, neutral_names: dict) -> str:
    """
    Remplace le pseudo présent dans une ligne par son nom neutre.

    Dans un historique Winamax, un pseudo apparaît toujours au même endroit :
    - au début d'une ligne d'action ("Joueur1 raises 50 to 100") ;
    - après "Seat N: " (sièges et résumé) ;
    - après "Dealt to ".
    On ne remplace donc qu'à ces endroits, et pas n'importe où dans la ligne :
    un joueur nommé "King" ne doit pas transformer "High card : King".

    names_longest_first doit être trié du plus long au plus court :
    ainsi "Max75" est essayé avant "Max", et "Max75 folds" ne devient pas "Joueur1 75 folds".
    """
    if has_no_name_at_start(line):
        return line

    parts = split_line_prefix(line)
    prefix = parts[0]
    rest_of_line = parts[1]

    for real_name in names_longest_first:
        # Le pseudo doit être suivi d'un espace : "Max" ne doit pas reconnaître "Max75".
        if rest_of_line.startswith(real_name + " "):
            neutral_name = neutral_names[real_name]
            text_after_name = rest_of_line[len(real_name):]
            return prefix + neutral_name + text_after_name
    return line


def sort_longest_first(names: list) -> list:
    """Renvoie une copie de la liste de pseudos, triée du plus long au plus court."""
    return sorted(names, key=len, reverse=True)


def find_leftover_names(hand_lines: list, real_names: list) -> list:
    """
    Cherche les pseudos réels encore présents dans une main déjà anonymisée.

    Renvoie une liste d'avertissements (textes). Liste vide = tout va bien.
    Un avertissement n'est pas forcément une fuite : un joueur nommé "King"
    sera signalé dans "High card : King". Il faut alors vérifier à la main.
    """
    warnings = []
    for line in hand_lines:
        for real_name in real_names:
            if real_name in line:
                warning = "Pseudo d'origine encore présent : '" + real_name + "' dans la ligne : " + line
                warnings.append(warning)
    return warnings


def anonymize_text(text: str) -> dict:
    """
    Anonymise tout le texte d'un historique.

    Reçoit : le texte complet du fichier.
    Renvoie : un dictionnaire avec
        "text"         : le texte anonymisé ;
        "hand_count"   : le nombre de mains trouvées ;
        "neutral_names": le dictionnaire {pseudo réel: nom neutre} ;
        "warnings"     : la liste des pseudos réels restés dans le texte.
    """
    lines = text.split("\n")
    hands = split_into_hands(lines)

    neutral_names = {}
    anonymized_lines = []
    warnings = []
    hand_count = 0

    for hand_lines in hands:
        if hand_lines[0].startswith(HAND_START):
            hand_count = hand_count + 1

        real_names = find_player_names(hand_lines)
        for real_name in real_names:
            get_neutral_name(real_name, neutral_names)
        names_longest_first = sort_longest_first(real_names)

        anonymized_hand = []
        for line in hand_lines:
            new_line = replace_name_in_line(line, names_longest_first, neutral_names)
            anonymized_hand.append(new_line)

        hand_warnings = find_leftover_names(anonymized_hand, real_names)
        for warning in hand_warnings:
            warnings.append(warning)

        for line in anonymized_hand:
            anonymized_lines.append(line)

    result = {
        "text": "\n".join(anonymized_lines),
        "hand_count": hand_count,
        "neutral_names": neutral_names,
        "warnings": warnings,
    }
    return result


def main():
    """Point d'entrée en ligne de commande : lit, anonymise, écrit, affiche un bilan."""
    if len(sys.argv) != 3:
        print("Usage : python anonymize.py <fichier_entree> <fichier_sortie>")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2]

    text = read_history_file(input_path)
    result = anonymize_text(text)

    # newline="\n" : on garde des fins de ligne Unix, même sous Windows.
    with open(output_path, "w", encoding="utf-8", newline="\n") as output_file:
        output_file.write(result["text"])

    print("Mains traitées : " + str(result["hand_count"]))
    print("Pseudos remplacés : " + str(len(result["neutral_names"])))
    if len(result["warnings"]) > 0:
        print("ATTENTION : des pseudos d'origine sont peut-être encore présents :")
        for warning in result["warnings"]:
            print("  " + warning)
    else:
        print("Vérification : aucun pseudo d'origine ne reste dans le fichier.")


if __name__ == "__main__":
    main()
