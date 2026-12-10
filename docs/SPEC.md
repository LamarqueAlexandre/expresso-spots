# Spécifications — Analyse de spots préflop Winamax (3-handed)

## 1. Objectif

Outil Python qui lit un historique de mains Winamax (un seul fichier texte) et calcule des statistiques sur un **spot préflop**, c'est-à-dire une séquence d'actions précise.

Premier spot à implémenter : **SB face à un open du bouton, en 3-handed**.
On veut :

1. **La fréquence de call de la SB** dans ce spot, tous joueurs confondus.
2. **Une matrice 13x13 des mains montrées au showdown** par la SB quand elle a payé.
3. **Une petite interface graphique Streamlit** pour charger le fichier et voir les résultats.

Le code doit être **facilement réadaptable à d'autres spots** : ajouter un spot doit se résumer à écrire un nouveau filtre, sans toucher au parseur.

## Stack technique

| Élément | Choix |
|---------|-------|
| Langage | Python 3.11 ou plus |
| Parsing | Bibliothèque standard (`re`, méthodes de chaîne) |
| Données / matrice | `pandas` |
| Couleurs de la matrice | `matplotlib` (utilisé par le style pandas) |
| Interface graphique | `streamlit` |
| Tests | `pytest` |
| Gestion de version | Git, branches `main` / `dev` / `feature/...` (règles dans `.claude/CLAUDE.md`) |

## 2. Définition exacte du spot « SB call vs open BTN »

Une main est **éligible** (elle entre dans le dénominateur) si toutes ces conditions sont vraies :

| # | Condition | Détail |
|---|-----------|--------|
| C1 | 3 joueurs reçoivent des cartes | Exactement 3 joueurs actifs dans la main (pas 2, pas 4+). Un joueur assis mais absent (sitting out, sans blinde ni cartes) ne compte pas. |
| C2 | Le tapis du BTN est > 15 BB | Tapis au **début de la main** (avant blindes et antes), divisé par la big blind de la main. Strictement supérieur à 15. |
| C3 | Le tapis de la SB est > 15 BB | Même règle que C2. Le tapis de la BB n'est pas pris en compte. |
| C4 | Le BTN est le premier à agir et relance | Première action préflop du BTN = `raises`. Un limp (`calls` la BB) ou un fold exclut la main. |
| C5 | La relance du BTN n'est pas à tapis | La relance n'est pas marquée all-in **et** le montant total de la relance est inférieur au tapis du BTN. |
| C6 | La SB a ensuite une décision | La SB agit juste après le BTN : `folds`, `calls` ou `raises` (3-bet, à tapis ou non). |

Pour chaque main éligible, on note la réponse de la SB : **CALL**, **FOLD** ou **RAISE**.

**Fréquence de call** = nombre de CALL / nombre de mains éligibles (CALL + FOLD + RAISE).

Pour l'instant, **seul le call est affiché**, mais le code compte aussi FOLD et RAISE (utile plus tard et pour vérifier que les totaux sont cohérents).

## 3. Matrice des mains au showdown

Parmi les mains éligibles où la SB a **CALL**, on garde celles où les cartes de la SB sont **visibles au showdown** (ligne `shows` dans la section showdown, ou cartes montrées dans le résumé).

Les cartes montrées **volontairement** sans showdown (la SB gagne parce que tout le monde a foldé, puis montre quand même) **sont comptées** aussi. Autrement dit : toute main où `Player.cards` de la SB est connu entre dans la matrice, que `went_to_showdown` soit vrai ou non.

Chaque main est convertie en l'une des 169 catégories :

- paires : `AA`, `KK`, … `22`
- suitées : `AKs`, `T9s`, …
- offsuit : `AKo`, `T9o`, …

Règle de conversion : la carte la plus haute en premier ; `s` si même couleur, `o` sinon ; pas de suffixe pour une paire. Ordre des rangs : `A K Q J T 9 8 7 6 5 4 3 2`.

Disposition de la grille 13x13 (convention standard) :

- lignes et colonnes dans l'ordre A, K, Q, … 2 ;
- **diagonale** : paires ;
- **au-dessus de la diagonale** (ligne < colonne) : mains suitées ;
- **en dessous de la diagonale** (ligne > colonne) : mains offsuit.

Chaque case contient le **nombre de fois** où la main a été montrée. Afficher aussi le nombre total de mains montrées.

## 4. Format d'entrée : historique Winamax

- Un seul fichier `.txt`, plusieurs mains les unes après les autres.
- Chaque main commence par une ligne qui débute par `Winamax Poker`.
- Encodage : lire en `utf-8-sig` (gère le BOM éventuel) ; en cas d'erreur, réessayer en `latin-1`.

Exemple **indicatif** de main (le format exact doit être vérifié sur un vrai fichier, voir issue #1) :

```
Winamax Poker - Tournament "Expresso" buyIn: 4.80€ + 0.20€ level: 3 - HandId: #123-45-1700000000 - Holdem no limit (25/50) - 2026/12/01 20:00:00 UTC
Table: 'Expresso(987654321)#0' 3-max (real money) Seat #1 is the button
Seat 1: Joueur1 (1200)
Seat 2: Joueur2 (950)
Seat 3: Joueur3 (850)
*** ANTE/BLINDS ***
Joueur2 posts small blind 25
Joueur3 posts big blind 50
Dealt to Joueur1 [Ah Kd]
*** PRE-FLOP *** 
Joueur1 raises 50 to 100
Joueur2 calls 75
Joueur3 folds
*** FLOP *** [2c 7d 9h]
Joueur2 checks
Joueur1 checks
*** TURN *** [2c 7d 9h][Js]
Joueur2 checks
Joueur1 checks
*** RIVER *** [2c 7d 9h Js][3s]
Joueur2 checks
Joueur1 checks
*** SHOW DOWN ***
Joueur2 shows [Qs Qc] (One pair : Queens)
Joueur1 shows [Ah Kd] (High card : Ace)
Joueur2 collected 225 from pot
*** SUMMARY ***
Total pot 225 | No rake
Board: [2c 7d 9h Js 3s]
Seat 1: Joueur1 (button) showed [Ah Kd] and lost with High card : Ace
Seat 2: Joueur2 (small blind) showed [Qs Qc] and won 225 with One pair : Queens
```

Points d'attention :

- Le libellé all-in est `and is all-in`, à la fin de la ligne (confirmé sur un vrai fichier). Il peut aussi suivre une blinde : `posts big blind 40 and is all-in`.
- Les Expresso n'ont pas d'antes. Si une ligne `posts ante` apparaissait, elle ne compterait pas comme une action volontaire.
- Il n'y a pas de joueur « sitting out » dans les fichiers observés : un joueur éliminé disparaît simplement des lignes `Seat`.
- Les tables sont en 3-max : une main réelle a 2 ou 3 joueurs, jamais 4 ou plus.
- Libellés détaillés observés : voir `docs/GUIDE_LECTURE.md`, section « Le format réel des historiques Winamax ».
- Positions : la **SB** est le joueur qui `posts small blind`, la **BB** celui qui `posts big blind`, le **BTN** est le troisième joueur (en 3-handed). Vérifier la cohérence avec `Seat #X is the button`.
- Une ligne de main qui n'est pas reconnue ne doit **pas** faire planter le programme : la main est ignorée et comptée dans un compteur « mains ignorées », avec la raison.

## 4 bis. Données personnelles et anonymisation

Les historiques Winamax contiennent les pseudos des joueurs. Règle du projet :

- **Les vrais historiques** sont rangés dans `data/`, qui est dans le `.gitignore`. Ils servent à développer et à lancer l'application en local, et ne sont **jamais commités**.
- **Les fixtures de tests** (`tests/fixtures/`) sont commitées, donc elles passent **toujours** par `anonymize.py` avant d'être ajoutées.
- Aucun pseudo réel ne doit apparaître dans le code, les tests, la documentation, les messages de commit ou les descriptions de PR.

### Script `anonymize.py`

Usage : `python anonymize.py data/historique.txt tests/fixtures/nom_du_cas.txt`

Comportement :

1. Lit le fichier d'entrée (mêmes règles d'encodage que le parseur).
2. Pour chaque main, récupère les pseudos à partir des lignes `Seat N: <pseudo> (<tapis>)`.
3. Attribue à chaque pseudo un nom neutre `Joueur1`, `Joueur2`, … **Le même pseudo garde le même nom neutre dans tout le fichier**, pour que les tests restent cohérents si un joueur apparaît dans plusieurs mains.
4. Remplace chaque pseudo aux endroits où Winamax écrit un pseudo : au début des lignes (blindes, actions, showdown), après `Seat N: ` (sièges et résumé) et après `Dealt to `. Le reste de la ligne n'est pas modifié, pour ne pas abîmer un mot de Winamax identique à un pseudo (ex. un joueur nommé `King` et `High card : King`).
5. Remplace les pseudos du plus long au plus court, pour éviter qu'un pseudo contenu dans un autre (ex. `Max` dans `Max75`) ne soit remplacé de travers.
6. Écrit le fichier de sortie et affiche le nombre de mains et de pseudos remplacés.
7. Vérifie à la fin qu'aucun pseudo d'origine ne reste dans le fichier de sortie ; sinon, affiche un avertissement avec la ligne concernée.

Les pseudos peuvent contenir des espaces, des chiffres ou des caractères spéciaux : le script doit les prendre tels quels (texte entre `Seat N: ` et le dernier ` (`).

## 5. Architecture

```
expresso-spots/
├── .claude/
│   └── CLAUDE.md             # règles de code et de Git pour Claude Code
├── README.md
├── requirements.txt          # streamlit, pandas, matplotlib, pytest
├── app.py                    # interface Streamlit
├── anonymize.py              # anonymise un historique Winamax (outil de dev)
├── data/                     # vrais historiques (ignoré par Git, jamais commité)
├── expresso_spots/
│   ├── __init__.py
│   ├── models.py             # classes Hand, Player, Action
│   ├── parser.py             # fichier texte -> liste de Hand
│   ├── sequence.py           # construction de la séquence préflop
│   ├── spots.py              # définitions des spots (filtres)
│   ├── stats.py              # comptage CALL / FOLD / RAISE, fréquence
│   ├── matrix.py             # conversion des cartes et matrice 13x13
│   └── display.py            # mise en forme des résultats pour l'interface
├── docs/
│   ├── SPEC.md               # ces spécifications
│   └── GUIDE_LECTURE.md      # comment lire et comprendre le code
└── tests/
    ├── fixtures/             # extraits ANONYMISÉS d'historiques Winamax
    ├── test_parser.py
    ├── test_sequence.py
    ├── test_spots.py
    ├── test_stats.py
    ├── test_matrix.py
    └── test_display.py
```

### 5.1 Modèle de données (`models.py`)

Classes simples (pas de dataclass, voir `.claude/CLAUDE.md`) :

**Player**
- `name` (str)
- `seat` (int)
- `stack` (float) : tapis au début de la main, en jetons
- `position` (str) : `"BTN"`, `"SB"` ou `"BB"` (ou `None` si non déterminée)
- `cards` (str ou None) : cartes **montrées** (showdown, résumé, ou montrées volontairement après que tout le monde a foldé), ex. `"Qs Qc"`
- `dealt_cards` (str ou None) : cartes reçues par l'auteur de l'historique (ligne `Dealt to`). Gardées à part pour que des cartes non montrées n'entrent pas dans la matrice du showdown.

**Action**
- `player_name` (str)
- `position` (str)
- `street` (str) : `"PREFLOP"`, `"FLOP"`, `"TURN"`, `"RIVER"`
- `kind` (str) : `"FOLD"`, `"CHECK"`, `"CALL"`, `"BET"`, `"RAISE"`
- `amount` (float) : montant **total** misé par le joueur sur ce tour d'enchères après l'action (le « to » des raises ; pour un call, la blinde déjà postée + le montant ajouté ; 0 pour un fold ou un check)
- `is_all_in` (bool)

**Hand**
- `hand_id` (str)
- `small_blind` (float), `big_blind` (float)
- `button_seat` (int) : siège du bouton (`Seat #X is the button`)
- `players` (liste de Player)
- `actions` (liste d'Action), dans l'ordre du fichier
- `went_to_showdown` (bool) : la main contient une section `*** SHOW DOWN ***`
- `raw_text` (str) : texte brut de la main, pour le débogage
- méthodes utiles : `get_player_by_position(position)`, `get_player_by_name(name)`, `stack_in_bb(position)`, `preflop_actions()`

Les blindes et antes **ne sont pas** stockées comme des actions volontaires.

Positions : à 2 joueurs, le bouton paye la petite blinde, il a donc la position `"SB"` et personne n'a `"BTN"`. À 4 joueurs ou plus, les joueurs autres que BTN, SB et BB ont la position `None`.

Le parseur (`parse_file`, `parse_text`) renvoie un dictionnaire `{"hands": [...], "ignored_hands": [{"hand_id": ..., "reason": ...}]}`.

### 5.2 Séquence préflop (`sequence.py`)

Inspiré des strings « actors / aggressors » de PokerTracker, mais lisible :

- Fonction `build_preflop_sequence(hand)` qui renvoie une chaîne du type :
  `"BTN:R SB:C BB:F"`
  avec les codes `F` (fold), `C` (call), `R` (raise), `X` (check).
- Si une raise est à tapis, on ajoute `A` : `"BTN:RA"`. Un call à tapis reste `C`.
- Un joueur sans position (ni BTN, ni SB, ni BB, à 4 joueurs ou plus) est noté `?` : `"?:F BTN:R SB:C BB:F"`.
- Les blindes ne figurent pas dans la séquence ; si personne n'agit au préflop, la séquence est vide.
- La chaîne sert à filtrer rapidement ; les détails (montants, all-in) restent dans `hand.actions`.

### 5.3 Spots (`spots.py`)

Un spot = un objet (ou un simple dictionnaire) avec :

- un `name` lisible, ex. `"SB vs open BTN (3-handed, > 15 BB)"` ;
- une fonction `is_eligible(hand)` qui renvoie `True` / `False` (conditions C1 à C6) ;
- une fonction `get_response(hand)` qui renvoie `"CALL"`, `"FOLD"` ou `"RAISE"` ;
- la position du joueur étudié (`"SB"`), pour savoir de qui récupérer les cartes.

Une liste `ALL_SPOTS` regroupe les spots disponibles. **Ajouter un spot = ajouter une entrée dans cette liste**, sans modifier les autres fichiers.

Implémentation : une classe simple `Spot(name, hero_position, is_eligible, get_response)`, dont les deux derniers attributs sont des fonctions. Pour le spot « SB vs open BTN », chaque condition C1 à C6 est une petite fonction, et `find_first_failed_condition(hand)` renvoie la première condition non remplie (`"C1"` … `"C6"`) ou `None`, pour savoir pourquoi une main est exclue.

### 5.4 Statistiques (`stats.py`)

- `compute_spot_stats(hands, spot)` renvoie un dictionnaire :
  `{"eligible": n, "call": n, "fold": n, "raise": n, "call_frequency": 0.0–1.0}`
- Si aucune main éligible : fréquence = `None` (pas de division par zéro).

### 5.5 Matrice (`matrix.py`)

- `cards_to_category("Qs Qc")` → `"QQ"` ; `"Ah Kd"` → `"AKo"` ; `"Ts 9s"` → `"T9s"`.
- `build_matrix(hands, spot)` renvoie une grille 13x13 (**liste de listes** d'entiers, `grid[ligne][colonne]`) avec les comptes, pour les mains éligibles où la SB a CALL et a montré ses cartes. La conversion en DataFrame pandas est laissée à l'interface.
- Une fonction pour obtenir le libellé de chaque case (`"AKs"`, `"AKo"`, …) afin de l'afficher dans la grille : `get_cell_label(ligne, colonne)`, et `get_all_cell_labels()` pour la grille complète des libellés.
- `get_cell_position(categorie)` fait l'inverse (libellé → `[ligne, colonne]`), et `count_hands_in_matrix(grid)` donne le total de mains montrées.

### 5.6 Interface (`app.py`, Streamlit)

- Titre de l'application.
- Upload du fichier `.txt` (`st.file_uploader`).
- Menu déroulant pour choisir le spot (alimenté par `ALL_SPOTS`).
- Affichage :
  - nombre de mains dans le fichier, nombre de mains ignorées ;
  - nombre de mains éligibles ;
  - **fréquence de call** en pourcentage, avec le nombre de calls (ex. `42,5 % (17 / 40)`) ;
  - **matrice 13x13** colorée selon le nombre d'occurrences (plus c'est fréquent, plus la couleur est foncée), avec le libellé de la main et le compte dans chaque case ;
  - nombre total de mains montrées au showdown.
- Lancement : `streamlit run app.py`.

Choix d'implémentation :

- Le fichier envoyé arrive en octets : `decode_history_bytes` (dans `parser.py`) le transforme en texte avec les mêmes règles d'encodage que `read_history_file`, puis `parse_text` prend le relais.
- La mise en forme testable est dans `expresso_spots/display.py` (`format_call_frequency`, `build_colored_matrix`…) : `app.py` ne fait qu'enchaîner les appels et afficher.
- Matrice : un DataFrame pandas de textes coloré avec `Styler.background_gradient` (palette matplotlib `Greens`, de 0 au maximum), affiché avec `st.table`. Une case affiche `"AKs : 3"` ; une case à 0 n'affiche que son libellé, pour faire ressortir les mains montrées.
- Les mains ignorées sont détaillées (identifiant et raison) dans un bloc dépliable.

## 6. Documentation (obligatoire)

L'utilisateur n'écrit pas le code lui-même : il doit pouvoir **le lire et le comprendre**.

### README.md
- À quoi sert l'outil.
- Installation (environnement virtuel, `pip install -r requirements.txt`).
- Lancement de l'interface et des tests.
- Où trouver la documentation du code.

### docs/GUIDE_LECTURE.md
- **Par où commencer** : l'ordre conseillé pour lire les fichiers.
- **Le trajet d'une main** : de la ligne de texte jusqu'à la case de la matrice, étape par étape, en suivant l'exemple de la section 4 (quelle fonction est appelée, qu'est-ce qu'elle renvoie).
- **Le rôle de chaque fichier** en 2-3 phrases.
- **Explication de chaque expression régulière** utilisée dans le parseur : ce qu'elle cherche, avec un exemple de ligne qu'elle reconnaît.
- **Comment ajouter un nouveau spot** : un exemple complet commenté (ex. « BB face à un open BTN »).
- **Glossaire** des termes poker et Python rencontrés (spot, open, 3-bet, showdown ; classe, méthode, liste, dictionnaire…).

La documentation est mise à jour dans la même issue que le code qu'elle décrit.

## 7. Découpage en issues

Chaque issue doit laisser le projet dans un état qui fonctionne, avec ses tests.

**#1 — Initialisation et échantillons**
- Créer l'arborescence, `requirements.txt`, `README.md` minimal.
- Écrire `anonymize.py` selon la section 4 bis, avec un test sur un petit exemple inventé (pseudo avec espace, pseudo contenu dans un autre, même pseudo sur deux mains).
- À partir des historiques que l'utilisateur place dans `data/`, extraire et **anonymiser** des mains dans `tests/fixtures/`, couvrant : open BTN + call SB, open BTN + fold SB, open BTN + 3-bet SB, open BTN à tapis, limp BTN, tapis ≤ 15 BB, main à 2 joueurs, main à 4 joueurs ou plus (inventée à la main : aucune main réelle n'en a, les tables étant en 3-max), showdown avec cartes montrées.
- Noter dans `docs/GUIDE_LECTURE.md` les libellés exacts observés (raise, all-in, shows, sitting out).
- ✅ Critère : les fixtures existent, sont anonymisées (aucun pseudo réel) et chaque cas est identifié par un commentaire ou un nom de fichier clair.

**#2 — Modèles et parseur**
- `models.py` et `parser.py` : découper le fichier en mains, extraire joueurs, tapis, blindes, positions, actions, cartes montrées.
- ✅ Critère : tests sur chaque fixture (nombre de joueurs, positions, tapis, actions préflop, all-in détecté, cartes au showdown). Une main malformée est ignorée sans planter.

**#3 — Séquence préflop**
- `sequence.py` : `build_preflop_sequence`.
- ✅ Critère : la fixture de la section 4 donne `"BTN:R SB:C BB:F"` ; l'open à tapis donne `"BTN:RA ..."`.

**#4 — Spot SB vs open BTN et fréquence de call**
- `spots.py` (conditions C1–C6) et `stats.py`.
- ✅ Critère : un test par condition qui exclut une main ; un test de calcul de fréquence sur un mini-jeu de mains connu ; pas d'erreur si zéro main éligible.

**#5 — Matrice des mains au showdown**
- `matrix.py` : conversion des cartes en catégorie, grille 13x13.
- ✅ Critère : `AhKd → AKo`, `KsAs → AKs`, `QsQc → QQ` ; une main suitée tombe au-dessus de la diagonale, une offsuit en dessous ; les mains sans showdown ne sont pas comptées.

**#6 — Interface Streamlit**
- `app.py` selon la section 5.6.
- ✅ Critère : l'application se lance, accepte un fichier, affiche la fréquence et la matrice colorée.

**#7 — Documentation complète**
- Finaliser `README.md` et `docs/GUIDE_LECTURE.md` selon la section 6.
- ✅ Critère : un lecteur débutant en Python peut suivre le trajet d'une main dans le code uniquement avec le guide.

## 8. Hors périmètre (pour l'instant)

- Affichage des fréquences de fold et de 3-bet (calculées mais non affichées).
- Autres spots (l'architecture doit les permettre, mais ils ne sont pas à coder).
- Autres salles que Winamax, cash game, plusieurs fichiers à la fois.
- Filtre par joueur.