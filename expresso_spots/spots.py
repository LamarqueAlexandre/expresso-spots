"""
Définition des spots préflop.

Un spot est une situation précise de la main, par exemple « la SB face à un open du bouton ».
Pour chaque spot, on sait dire :
- si une main correspond au spot (elle est « éligible ») ;
- ce qu'a fait le joueur étudié dans cette main (sa « réponse » : CALL, FOLD ou RAISE).

Pour ajouter un spot :
1. écrire sa fonction d'éligibilité et sa fonction de réponse dans ce fichier ;
2. créer l'objet Spot correspondant ;
3. l'ajouter à la liste ALL_SPOTS (en bas du fichier).
Le parseur, les statistiques et l'interface n'ont pas à être modifiés.
"""

from expresso_spots.models import (
    ACTION_CALL,
    ACTION_FOLD,
    ACTION_RAISE,
    POSITION_BUTTON,
    POSITION_SMALL_BLIND,
    Hand,
)


# Réponses possibles du joueur étudié dans un spot.
RESPONSE_CALL = ACTION_CALL
RESPONSE_FOLD = ACTION_FOLD
RESPONSE_RAISE = ACTION_RAISE


class Spot:
    """
    Un spot préflop.

    Attributs :
        name          (str)      : nom lisible, affiché dans l'interface.
        hero_position (str)      : position du joueur étudié, ex. "SB". Sert à savoir
                                   de qui récupérer les cartes pour la matrice.
        is_eligible   (fonction) : reçoit une Hand, renvoie True si la main correspond au spot.
        get_response  (fonction) : reçoit une Hand éligible, renvoie "CALL", "FOLD" ou "RAISE".

    En Python, une fonction est une valeur comme une autre : on peut la ranger dans
    un attribut, puis l'appeler. Avec spot = SB_VS_BUTTON_OPEN, écrire
    spot.is_eligible(hand) appelle la fonction is_sb_vs_button_open_eligible(hand).
    """

    def __init__(self, name: str, hero_position: str, is_eligible, get_response):
        self.name = name
        self.hero_position = hero_position
        self.is_eligible = is_eligible
        self.get_response = get_response

    def __repr__(self):
        return "Spot(" + self.name + ")"


# =========================================================================
# Spot « SB face à un open du bouton » (docs/SPEC.md, section 2)
# =========================================================================

# Les tapis du BTN et de la SB doivent être STRICTEMENT supérieurs à cette valeur, en BB.
MINIMUM_STACK_IN_BB = 15


def has_exactly_three_players(hand: Hand) -> bool:
    """
    Condition C1 : exactement 3 joueurs reçoivent des cartes.

    Dans les historiques Winamax, un joueur éliminé disparaît des lignes "Seat" :
    le nombre de joueurs de la main est donc le bon.
    """
    return len(hand.players) == 3


def button_stack_is_deep_enough(hand: Hand) -> bool:
    """
    Condition C2 : le tapis du BTN au début de la main est strictement supérieur à 15 BB.

    Exemple : 590 jetons à 10/20 = 29,5 BB -> True. 300 jetons à 10/20 = 15 BB -> False.
    """
    button_stack_in_bb = hand.stack_in_bb(POSITION_BUTTON)
    if button_stack_in_bb is None:
        return False
    return button_stack_in_bb > MINIMUM_STACK_IN_BB


def small_blind_stack_is_deep_enough(hand: Hand) -> bool:
    """
    Condition C3 : le tapis de la SB au début de la main est strictement supérieur à 15 BB.

    Le tapis est pris AVANT que la SB ne poste sa blinde (c'est celui de la ligne "Seat").
    """
    small_blind_stack_in_bb = hand.stack_in_bb(POSITION_SMALL_BLIND)
    if small_blind_stack_in_bb is None:
        return False
    return small_blind_stack_in_bb > MINIMUM_STACK_IN_BB


def button_opens_with_a_raise(hand: Hand) -> bool:
    """
    Condition C4 : la première action du préflop est une relance du BTN.

    En 3-handed, le BTN parle toujours en premier au préflop. Un limp (le BTN paye
    simplement la BB, action CALL) ou un fold exclut la main.
    """
    preflop_actions = hand.preflop_actions()
    if len(preflop_actions) == 0:
        return False
    first_action = preflop_actions[0]
    if first_action.position != POSITION_BUTTON:
        return False
    return first_action.kind == ACTION_RAISE


def button_open_is_not_all_in(hand: Hand) -> bool:
    """
    Condition C5 : la relance du BTN ne le met pas à tapis.

    Deux vérifications, comme le demande la spec :
    - la ligne n'est pas marquée "and is all-in" ;
    - le montant total de la relance est inférieur au tapis du BTN.

    À appeler seulement si C4 est vraie (la première action est la relance du BTN).
    """
    first_action = hand.preflop_actions()[0]
    if first_action.is_all_in:
        return False
    button = hand.get_player_by_position(POSITION_BUTTON)
    return first_action.amount < button.stack


def small_blind_acts_after_open(hand: Hand) -> bool:
    """
    Condition C6 : juste après l'open du BTN, la SB prend une décision
    (fold, call, ou relance à tapis ou non).

    Exemple de séquence qui convient : "BTN:R SB:C BB:F".
    """
    preflop_actions = hand.preflop_actions()
    if len(preflop_actions) < 2:
        return False
    second_action = preflop_actions[1]
    if second_action.position != POSITION_SMALL_BLIND:
        return False
    if second_action.kind == ACTION_FOLD:
        return True
    if second_action.kind == ACTION_CALL:
        return True
    if second_action.kind == ACTION_RAISE:
        return True
    return False


def find_first_failed_condition(hand: Hand):
    """
    Renvoie le nom de la première condition non remplie ("C1" à "C6"),
    ou None si la main remplit toutes les conditions du spot.

    L'ordre compte : C1 vérifie qu'il y a bien un BTN, une SB et une BB
    avant que les conditions suivantes ne les utilisent, et C4 vérifie que
    la première action est la relance du BTN avant que C5 ne la lise.

    Pratique pour comprendre pourquoi une main est exclue.
    """
    if not has_exactly_three_players(hand):
        return "C1"
    if not button_stack_is_deep_enough(hand):
        return "C2"
    if not small_blind_stack_is_deep_enough(hand):
        return "C3"
    if not button_opens_with_a_raise(hand):
        return "C4"
    if not button_open_is_not_all_in(hand):
        return "C5"
    if not small_blind_acts_after_open(hand):
        return "C6"
    return None


def is_sb_vs_button_open_eligible(hand: Hand) -> bool:
    """Renvoie True si la main remplit les conditions C1 à C6 du spot « SB vs open BTN »."""
    failed_condition = find_first_failed_condition(hand)
    return failed_condition is None


def get_sb_response_to_button_open(hand: Hand) -> str:
    """
    Renvoie la réponse de la SB à l'open du BTN : "CALL", "FOLD" ou "RAISE".

    La réponse est la deuxième action du préflop (la première est l'open du BTN).
    À appeler seulement sur une main éligible.
    """
    second_action = hand.preflop_actions()[1]
    return second_action.kind


SB_VS_BUTTON_OPEN = Spot(
    "SB vs open BTN (3-handed, > 15 BB)",
    POSITION_SMALL_BLIND,
    is_sb_vs_button_open_eligible,
    get_sb_response_to_button_open,
)


# =========================================================================
# Liste des spots disponibles (affichée dans le menu de l'interface)
# =========================================================================

ALL_SPOTS = [
    SB_VS_BUTTON_OPEN,
]
