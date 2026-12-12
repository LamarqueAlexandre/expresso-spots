"""
Matrice 13x13 des mains montrées par le joueur étudié.

Chaque main de départ (deux cartes) appartient à l'une des 169 catégories :
- les paires :  "AA", "KK", ... "22"
- les suitées : "AKs", "T9s", ... (deux cartes de la même couleur)
- les offsuit : "AKo", "T9o", ... (deux cartes de couleurs différentes)

Disposition de la grille (convention standard des « ranges » de poker) :
- lignes et colonnes dans l'ordre A, K, Q, J, T, 9, ... 2 ;
- sur la diagonale : les paires ;
- au-dessus de la diagonale (ligne < colonne) : les mains suitées ;
- en dessous de la diagonale (ligne > colonne) : les mains offsuit.

         A     K     Q   ...
    A   AA    AKs   AQs
    K   AKo   KK    KQs
    Q   AQo   KQo   QQ
   ...
"""

from expresso_spots.models import Hand
from expresso_spots.spots import RESPONSE_CALL, Spot


# Les 13 rangs, du plus fort au plus faible. La position dans la liste donne
# le numéro de ligne / colonne dans la grille : "A" -> 0, "K" -> 1, ... "2" -> 12.
RANKS = ["A", "K", "Q", "J", "T", "9", "8", "7", "6", "5", "4", "3", "2"]

GRID_SIZE = 13

SUITED_SUFFIX = "s"
OFFSUIT_SUFFIX = "o"


def get_rank_index(rank: str) -> int:
    """
    Renvoie la position d'un rang dans RANKS (0 pour l'As, 12 pour le 2).

    Plus le numéro est petit, plus la carte est forte.
    Exemple : get_rank_index("T") -> 4
    """
    if rank not in RANKS:
        raise ValueError("Rang de carte inconnu : " + rank)
    return RANKS.index(rank)


def cards_to_category(cards: str) -> str:
    """
    Convertit deux cartes en catégorie de main.

    Reçoit : les deux cartes séparées par un espace, au format Winamax
             (rang puis couleur : "Ah" = As de cœur, "Td" = Dix de carreau).
    Renvoie : la catégorie, avec la carte la plus forte en premier.

    Exemples :
        "Qs Qc" -> "QQ"   (paire : pas de suffixe)
        "Ah Kd" -> "AKo"  (couleurs différentes : offsuit)
        "Ks As" -> "AKs"  (même couleur : suited ; l'As passe devant)
        "Ts 9s" -> "T9s"
    """
    card_list = cards.split(" ")
    if len(card_list) != 2:
        raise ValueError("Il faut exactement deux cartes : " + cards)
    first_card = card_list[0]
    second_card = card_list[1]
    if len(first_card) != 2 or len(second_card) != 2:
        raise ValueError("Carte illisible dans : " + cards)

    # Chaque carte s'écrit en deux caractères : le rang, puis la couleur.
    first_rank = first_card[0]
    first_suit = first_card[1]
    second_rank = second_card[0]
    second_suit = second_card[1]

    if first_rank == second_rank:
        # Vérifie au passage que le rang existe.
        get_rank_index(first_rank)
        return first_rank + second_rank

    # La carte la plus forte (la plus petite position dans RANKS) passe en premier.
    if get_rank_index(first_rank) < get_rank_index(second_rank):
        high_rank = first_rank
        low_rank = second_rank
    else:
        high_rank = second_rank
        low_rank = first_rank

    if first_suit == second_suit:
        suffix = SUITED_SUFFIX
    else:
        suffix = OFFSUIT_SUFFIX
    return high_rank + low_rank + suffix


def get_cell_label(row: int, column: int) -> str:
    """
    Renvoie la catégorie de main affichée dans une case de la grille.

    Exemples :
        get_cell_label(0, 0) -> "AA"   (diagonale : paire)
        get_cell_label(0, 1) -> "AKs"  (au-dessus : suitée)
        get_cell_label(1, 0) -> "AKo"  (en dessous : offsuit)
    """
    row_rank = RANKS[row]
    column_rank = RANKS[column]
    if row == column:
        return row_rank + column_rank
    if row < column:
        # Au-dessus de la diagonale : la ligne porte la carte la plus forte.
        return row_rank + column_rank + SUITED_SUFFIX
    # En dessous de la diagonale : c'est la colonne qui porte la carte la plus forte.
    return column_rank + row_rank + OFFSUIT_SUFFIX


def get_cell_position(category: str) -> list:
    """
    Renvoie la case [ligne, colonne] d'une catégorie de main. C'est l'inverse de get_cell_label.

    Exemples :
        "AA"  -> [0, 0]
        "AKs" -> [0, 1]   (suitée : ligne de la plus forte, colonne de la plus faible)
        "AKo" -> [1, 0]   (offsuit : ligne de la plus faible, colonne de la plus forte)
    """
    high_index = get_rank_index(category[0])
    low_index = get_rank_index(category[1])
    if len(category) == 2:
        return [high_index, high_index]
    if category[2] == SUITED_SUFFIX:
        return [high_index, low_index]
    return [low_index, high_index]


def get_all_cell_labels() -> list:
    """
    Renvoie la grille 13x13 des libellés : une liste de 13 lignes, chacune de 13 textes.

    Exemple : get_all_cell_labels()[0][1] -> "AKs"
    """
    labels = []
    for row in range(GRID_SIZE):
        row_labels = []
        for column in range(GRID_SIZE):
            row_labels.append(get_cell_label(row, column))
        labels.append(row_labels)
    return labels


def build_empty_grid() -> list:
    """Renvoie une grille 13x13 remplie de zéros (liste de 13 listes de 13 entiers)."""
    grid = []
    for row in range(GRID_SIZE):
        row_counts = []
        for column in range(GRID_SIZE):
            row_counts.append(0)
        grid.append(row_counts)
    return grid


def get_shown_cards_after_call(hand: Hand, spot: Spot):
    """
    Renvoie les cartes montrées par le joueur étudié si la main compte pour la matrice,
    sinon None.

    La main compte si :
    - elle est éligible pour le spot ;
    - le joueur étudié a répondu CALL ;
    - ses cartes sont connues parce qu'il les a MONTRÉES (showdown, résumé, ou montrées
      volontairement). Les cartes "Dealt to" de l'auteur de l'historique ne comptent pas.
    """
    if not spot.is_eligible(hand):
        return None
    if spot.get_response(hand) != RESPONSE_CALL:
        return None
    hero = hand.get_player_by_position(spot.hero_position)
    return hero.cards


def build_matrix(hands: list, spot: Spot) -> list:
    """
    Construit la grille 13x13 des mains montrées après un CALL dans le spot.

    Reçoit : une liste de Hand et un Spot.
    Renvoie : une grille (liste de 13 listes de 13 entiers). La case [ligne][colonne]
              contient le nombre de fois où la catégorie de cette case a été montrée.

    Exemple : si la SB a payé puis montré "9s 7h" une fois, la case de "97o"
    (ligne 7, colonne 5) vaut 1.
    """
    grid = build_empty_grid()
    for hand in hands:
        shown_cards = get_shown_cards_after_call(hand, spot)
        if shown_cards is None:
            continue
        category = cards_to_category(shown_cards)
        position = get_cell_position(category)
        row = position[0]
        column = position[1]
        grid[row][column] = grid[row][column] + 1
    return grid


def count_hands_in_matrix(grid: list) -> int:
    """Renvoie le nombre total de mains comptées dans la grille (somme de toutes les cases)."""
    total = 0
    for row_counts in grid:
        for count in row_counts:
            total = total + count
    return total
