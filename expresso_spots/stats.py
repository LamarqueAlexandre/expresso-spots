"""
Statistiques d'un spot : combien de mains éligibles, et ce qu'a répondu le joueur étudié.
"""

from expresso_spots.spots import RESPONSE_CALL, RESPONSE_FOLD, RESPONSE_RAISE, Spot


def compute_call_frequency(call_count: int, eligible_count: int):
    """
    Renvoie la fréquence de call, entre 0.0 et 1.0, ou None s'il n'y a aucune main éligible.

    Exemple : 17 calls sur 40 mains éligibles -> 0.425 (soit 42,5 %).
    Renvoyer None évite une division par zéro quand il n'y a aucune main.
    """
    if eligible_count == 0:
        return None
    return call_count / eligible_count


def compute_spot_stats(hands: list, spot: Spot) -> dict:
    """
    Compte les mains éligibles d'un spot et les réponses du joueur étudié.

    Reçoit : une liste de Hand et un Spot.
    Renvoie un dictionnaire :
        "eligible"       : nombre de mains éligibles ;
        "call"           : nombre de CALL ;
        "fold"           : nombre de FOLD ;
        "raise"          : nombre de RAISE ;
        "call_frequency" : call / eligible (entre 0.0 et 1.0), ou None si eligible vaut 0.

    Exemple : {"eligible": 40, "call": 17, "fold": 20, "raise": 3, "call_frequency": 0.425}
    """
    eligible_count = 0
    call_count = 0
    fold_count = 0
    raise_count = 0

    for hand in hands:
        if not spot.is_eligible(hand):
            continue
        eligible_count = eligible_count + 1

        response = spot.get_response(hand)
        if response == RESPONSE_CALL:
            call_count = call_count + 1
        elif response == RESPONSE_FOLD:
            fold_count = fold_count + 1
        elif response == RESPONSE_RAISE:
            raise_count = raise_count + 1

    stats = {
        "eligible": eligible_count,
        "call": call_count,
        "fold": fold_count,
        "raise": raise_count,
        "call_frequency": compute_call_frequency(call_count, eligible_count),
    }
    return stats
