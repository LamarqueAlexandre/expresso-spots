"""
Modèle de données : les classes qui représentent une main de poker.

- Player : un joueur assis à la table pendant une main.
- Action : une action volontaire d'un joueur (fold, check, call, bet, raise).
- Hand   : une main complète, avec ses joueurs et ses actions.

Ces classes ne lisent pas le fichier : c'est le rôle de parser.py.
"""


# Les noms de positions utilisés dans tout le projet.
POSITION_BUTTON = "BTN"
POSITION_SMALL_BLIND = "SB"
POSITION_BIG_BLIND = "BB"

# Les noms des tours d'enchères (« streets »).
STREET_PREFLOP = "PREFLOP"
STREET_FLOP = "FLOP"
STREET_TURN = "TURN"
STREET_RIVER = "RIVER"

# Les types d'actions.
ACTION_FOLD = "FOLD"
ACTION_CHECK = "CHECK"
ACTION_CALL = "CALL"
ACTION_BET = "BET"
ACTION_RAISE = "RAISE"


class Player:
    """
    Un joueur assis à la table pendant une main.

    Attributs :
        name         (str)   : pseudo du joueur, ex. "Joueur1".
        seat         (int)   : numéro du siège, ex. 3.
        stack        (float) : tapis au DÉBUT de la main, en jetons (avant blindes et antes).
        position     (str)   : "BTN", "SB", "BB", ou None si la position n'est pas une des trois.
        cards        (str)   : cartes MONTRÉES au showdown, ex. "Qs Qc", sinon None.
        dealt_cards  (str)   : cartes reçues, connues seulement pour le joueur qui a
                               enregistré l'historique (ligne "Dealt to"), sinon None.

    Pourquoi deux attributs pour les cartes ? Pour la matrice du showdown, seules les
    cartes montrées comptent. Si l'auteur de l'historique est SB et ne montre pas ses
    cartes, elles ne doivent pas entrer dans la matrice.
    """

    def __init__(self, name: str, seat: int, stack: float):
        self.name = name
        self.seat = seat
        self.stack = stack
        self.position = None
        self.cards = None
        self.dealt_cards = None

    def __repr__(self):
        # Texte affiché quand on fait print(player) : pratique pour déboguer.
        return "Player(" + self.name + ", siège " + str(self.seat) + ", " + str(self.position) + ", tapis " + str(self.stack) + ")"


class Action:
    """
    Une action volontaire d'un joueur. Les blindes et les antes NE SONT PAS des actions.

    Attributs :
        player_name (str)   : pseudo du joueur qui agit.
        position    (str)   : position de ce joueur ("BTN", "SB", "BB" ou None).
        street      (str)   : "PREFLOP", "FLOP", "TURN" ou "RIVER".
        kind        (str)   : "FOLD", "CHECK", "CALL", "BET" ou "RAISE".
        amount      (float) : montant TOTAL misé par le joueur sur ce tour d'enchères
                              APRÈS l'action. 0 pour un fold ou un check.
        is_all_in   (bool)  : True si l'action met le joueur à tapis.

    Exemple, à 10/20 : la SB a posté 10, puis "calls 30".
    Le montant total misé est 10 + 30 = 40, donc amount = 40.
    Pour "raises 20 to 40", amount = 40 (le montant après « to »).
    """

    def __init__(self, player_name: str, position: str, street: str, kind: str, amount: float, is_all_in: bool):
        self.player_name = player_name
        self.position = position
        self.street = street
        self.kind = kind
        self.amount = amount
        self.is_all_in = is_all_in

    def __repr__(self):
        text = "Action(" + str(self.position) + " " + self.player_name + " " + self.kind + " " + str(self.amount)
        if self.is_all_in:
            text = text + " all-in"
        return text + ")"


class Hand:
    """
    Une main complète.

    Attributs :
        hand_id          (str)   : identifiant Winamax de la main, ex. "5172839163690483713-4-1792251452".
        small_blind      (float) : montant de la petite blinde.
        big_blind        (float) : montant de la grosse blinde.
        button_seat      (int)   : numéro du siège du bouton.
        players          (list)  : liste de Player, dans l'ordre des sièges.
        actions          (list)  : liste d'Action, dans l'ordre du fichier.
        went_to_showdown (bool)  : True si la main contient une section "*** SHOW DOWN ***".
        raw_text         (str)   : texte brut de la main, pour le débogage.
    """

    def __init__(self, hand_id: str):
        self.hand_id = hand_id
        self.small_blind = 0.0
        self.big_blind = 0.0
        self.button_seat = 0
        self.players = []
        self.actions = []
        self.went_to_showdown = False
        self.raw_text = ""

    def get_player_by_position(self, position: str):
        """
        Renvoie le joueur qui occupe la position demandée ("BTN", "SB" ou "BB").
        Renvoie None si personne n'occupe cette position.
        """
        for player in self.players:
            if player.position == position:
                return player
        return None

    def get_player_by_name(self, name: str):
        """Renvoie le joueur qui a ce pseudo, ou None s'il n'est pas dans la main."""
        for player in self.players:
            if player.name == name:
                return player
        return None

    def stack_in_bb(self, position: str):
        """
        Renvoie le tapis de début de main du joueur à cette position, en nombre de big blinds.

        Exemple : tapis de 450 jetons à 10/20 -> 450 / 20 = 22.5 BB.
        Renvoie None si personne n'occupe cette position.
        """
        player = self.get_player_by_position(position)
        if player is None:
            return None
        return player.stack / self.big_blind

    def preflop_actions(self) -> list:
        """Renvoie la liste des actions du préflop, dans l'ordre du fichier."""
        result = []
        for action in self.actions:
            if action.street == STREET_PREFLOP:
                result.append(action)
        return result

    def __repr__(self):
        return "Hand(" + self.hand_id + ", " + str(len(self.players)) + " joueurs, " + str(len(self.actions)) + " actions)"
