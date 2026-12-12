"""
Construction de la séquence préflop d'une main, sous forme de texte court.

Exemple : "BTN:R SB:C BB:F" se lit « le bouton relance, la SB paye, la BB se couche ».

Cette chaîne sert à repérer rapidement le déroulé d'une main (idée reprise des
« actors / aggressors » de PokerTracker, en plus lisible). Les détails (montants,
tapis) restent disponibles dans hand.actions.
"""

from expresso_spots.models import (
    ACTION_BET,
    ACTION_CALL,
    ACTION_CHECK,
    ACTION_FOLD,
    ACTION_RAISE,
    Action,
    Hand,
)


# Code d'une lettre pour chaque type d'action.
# Une mise ("BET") n'existe pas au préflop, puisque la grosse blinde est déjà une mise ;
# le code "B" est là seulement pour ne pas planter si cela arrivait un jour.
ACTION_CODES = {
    ACTION_FOLD: "F",
    ACTION_CHECK: "X",
    ACTION_CALL: "C",
    ACTION_RAISE: "R",
    ACTION_BET: "B",
}

# Lettre ajoutée après "R" quand la relance met le joueur à tapis : "BTN:RA".
ALL_IN_CODE = "A"

# Texte utilisé à la place de la position pour un joueur qui n'est ni BTN, ni SB, ni BB
# (cela n'arrive qu'à 4 joueurs ou plus).
UNKNOWN_POSITION = "?"


def build_action_code(action: Action) -> str:
    """
    Renvoie le code d'une action, ex. "BTN:R".

    Format : <position>:<lettre de l'action>, avec "A" en plus pour une relance à tapis.
    Exemples :
        BTN qui relance                -> "BTN:R"
        BTN qui relance à tapis        -> "BTN:RA"
        SB qui paye                    -> "SB:C"
        joueur sans position qui folde -> "?:F"

    Seules les RELANCES à tapis reçoivent le "A" (règle de docs/SPEC.md, section 5.2) :
    un call à tapis reste "C".
    """
    position = action.position
    if position is None:
        position = UNKNOWN_POSITION

    action_letter = ACTION_CODES[action.kind]
    if action.kind == ACTION_RAISE and action.is_all_in:
        action_letter = action_letter + ALL_IN_CODE

    return position + ":" + action_letter


def build_preflop_sequence(hand: Hand) -> str:
    """
    Renvoie la séquence des actions préflop d'une main, séparées par des espaces.

    Exemple, pour la main où le bouton ouvre, la SB paye et la BB se couche :
        "BTN:R SB:C BB:F"

    Les blindes ne font pas partie de la séquence (ce ne sont pas des actions).
    Si personne n'agit au préflop, la séquence est vide : "".
    """
    action_codes = []
    for action in hand.preflop_actions():
        action_codes.append(build_action_code(action))
    return " ".join(action_codes)
