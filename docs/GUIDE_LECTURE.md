# Guide de lecture du code

Ce guide explique comment lire et comprendre le code du projet, même en débutant en Python.
Il est complété au fur et à mesure des issues : chaque issue y ajoute ce qu'elle apporte.

## Par où commencer

Ordre de lecture conseillé :

1. `expresso_spots/models.py` : les classes `Player`, `Action` et `Hand`. C'est le
   « vocabulaire » de tout le projet ; le reste du code manipule ces objets.
2. `expresso_spots/parser.py` : comment le texte d'un fichier Winamax devient une liste de `Hand`.
3. `tests/test_parser.py` : des exemples concrets de ce que le parseur produit pour chaque main de test.
4. `expresso_spots/sequence.py` et `tests/test_sequence.py` : le résumé d'une main en une ligne (`"BTN:R SB:C BB:F"`).
5. `tests/fixtures/README.md` : la liste des mains de test et ce que chacune doit donner.
6. `anonymize.py` et `tests/test_anonymize.py` : l'outil qui prépare les mains de test (autonome).

## Le rôle de chaque fichier

| Fichier | Rôle |
|---|---|
| `expresso_spots/models.py` | Définit les classes `Player` (un joueur dans une main), `Action` (fold, check, call, bet, raise) et `Hand` (une main complète). Elles ne font que ranger des données, avec quelques méthodes de recherche (`get_player_by_position`, `stack_in_bb`, `preflop_actions`). |
| `expresso_spots/parser.py` | Lit un fichier d'historique, le découpe en mains et transforme chaque main en objet `Hand`. Une main illisible est ignorée (pas de plantage) et notée avec la raison. |
| `expresso_spots/sequence.py` | Résume les actions préflop d'une main en une ligne de texte, ex. `"BTN:R SB:C BB:F"`. Pratique pour repérer d'un coup d'œil le déroulé d'une main. |
| `expresso_spots/__init__.py` | Marque le dossier `expresso_spots/` comme un « paquet » Python, c'est-à-dire un dossier dont on peut importer les fichiers (`from expresso_spots import parser`). |
| `anonymize.py` | Outil de développement. Remplace les pseudos d'un historique par `Joueur1`, `Joueur2`, … pour pouvoir copier des mains dans les tests sans publier de vrais pseudos. Réutilise `read_history_file` du parseur. |
| `tests/test_sequence.py` | Tests de la séquence préflop, sur chaque fixture et sur quelques actions isolées. |
| `tests/test_parser.py` | Tests du parseur : une série de tests par fixture, plus des mains construites à la main pour les cas d'erreur. |
| `tests/test_anonymize.py` | Tests de `anonymize.py`, sur des mains inventées, plus un garde-fou qui vérifie que toutes les fixtures sont anonymisées. |
| `tests/fixtures/` | Mains réelles anonymisées, une par fichier, une par cas à tester. |
| `pytest.ini` | Réglages de pytest : où sont les tests, et depuis quel dossier importer le code. |
| `requirements.txt` | Liste des bibliothèques à installer avec `pip`. |

## Le trajet d'une main (jusqu'ici)

Exemple : la main de `tests/fixtures/open_btn_call_sb_showdown.txt`.

1. **`parse_file(chemin)`** lit le fichier avec `read_history_file` (UTF-8, ou latin-1 en secours),
   puis appelle `parse_text(texte)`.
2. **`parse_text`** découpe le texte en mains avec `split_into_hand_texts` (une main commence à
   chaque ligne `Winamax Poker`), puis appelle `parse_hand` pour chacune. Il renvoie un dictionnaire :
   `{"hands": [liste de Hand], "ignored_hands": [{"hand_id": ..., "reason": ...}]}`.
3. **`parse_hand`** crée un objet `Hand`, lit l'identifiant et les blindes dans la première ligne
   (`read_hand_id`, `read_blind_levels`), puis lit les lignes une par une. La variable `section`
   indique où on en est ; elle change à chaque ligne `*** ... ***` (`read_section_marker`).
4. Selon la section, la ligne part dans la bonne fonction :

   | Section | Fonction | Exemple de ligne | Ce qui est rempli |
   |---|---|---|---|
   | en-tête | `parse_header_line` | `Seat 1: Joueur1 (450)` | un `Player` (siège 1, tapis 450) ajouté à `hand.players` |
   | blindes | `parse_blinds_line` | `Joueur1 posts small blind 10` | `position = "SB"` pour Joueur1 |
   | préflop… river | `parse_action_line` | `Joueur3 raises 20 to 40` | une `Action` ajoutée à `hand.actions` |
   | showdown | `parse_showdown_line` | `Joueur1 shows [9s 7h] (...)` | `cards = "9s 7h"` pour Joueur1 |
   | résumé | `parse_summary_line` | `Seat 1: Joueur1 (small blind) showed [9s 7h] ...` | les cartes, si elles manquaient |

5. En arrivant sur `*** PRE-FLOP ***`, **`assign_positions`** donne la position `BTN` au joueur
   assis sur le siège du bouton (`Seat #3 is the button`). Les positions SB et BB ont déjà été
   données en lisant les blindes.

Résultat pour cette main :

```
Hand 5172839163690483713-4-1792251452, blindes 10/20
  Joueur1 : siège 1, SB,  tapis 450 (22,5 BB), cartes montrées "9s 7h"
  Joueur2 : siège 2, BB,  tapis 460
  Joueur3 : siège 3, BTN, tapis 590 (29,5 BB), cartes montrées "Qs Th"
  Actions préflop : BTN RAISE 40, SB CALL 40, BB FOLD 0
```

6. **`build_preflop_sequence(hand)`** (dans `sequence.py`) parcourt `hand.preflop_actions()` et
   transforme chaque action en code avec `build_action_code` : la position, deux-points, puis
   une lettre. Les codes sont assemblés avec des espaces (`" ".join(...)`) :

   ```
   BTN RAISE 40  ->  "BTN:R"
   SB  CALL  40  ->  "SB:C"
   BB  FOLD  0   ->  "BB:F"
   séquence      ->  "BTN:R SB:C BB:F"
   ```

## La séquence préflop

| Lettre | Action | Exemple |
|---|---|---|
| `F` | fold | `BB:F` |
| `X` | check | `BB:X` (la BB n'a rien à payer et ne relance pas) |
| `C` | call (y compris un limp) | `SB:C` |
| `R` | raise | `BTN:R` |
| `RA` | raise à tapis | `BTN:RA` |

- Seules les **relances** à tapis reçoivent le `A` (règle de la spec). Un call à tapis reste `C` ;
  l'information reste disponible dans `action.is_all_in`.
- Un joueur qui n'est ni BTN, ni SB, ni BB (à 4 joueurs ou plus) apparaît avec `?` : `?:F BTN:R ...`.
- En heads-up, il n'y a pas de BTN : le bouton paye la petite blinde et apparaît comme `SB`.
- Les blindes n'apparaissent pas : la séquence commence à la première action volontaire.
- Exemples réels fréquents à 3 joueurs : `BTN:F SB:F` (la BB gagne les blindes),
  `BTN:F SB:C BB:X` (la SB complète, la BB checke), `BTN:RA SB:F BB:F` (le bouton fait tapis, tout le monde se couche).

## Comment le parseur reconnaît chaque ligne

Le parseur n'utilise **aucune expression régulière** : chaque format est reconnu avec des méthodes
de chaîne (`startswith`, `split`, `index`). Les repères utilisés sont des constantes en haut de `parser.py`.

| Ce qu'on cherche | Comment | Exemple |
|---|---|---|
| Identifiant de la main | texte après `HandId: #`, jusqu'à l'espace suivant | `HandId: #5172839163690483713-4-1792251452 - ...` |
| Blindes | texte entre `Holdem no limit (` et `)`, coupé sur `/` | `Holdem no limit (10/20)` → 10 et 20 |
| Siège du bouton | texte après `Seat #`, jusqu'à l'espace suivant | `... Seat #3 is the button` → 3 |
| Joueur et tapis | pseudo entre `: ` et le **dernier** ` (` ; tapis entre ce ` (` et la `)` finale | `Seat 3: Le Grand (Max) (590)` → `Le Grand (Max)`, 590 |
| Joueur qui agit | la ligne commence par un pseudo connu suivi d'un espace (pseudos essayés du plus long au plus court) | `Joueur3 raises 20 to 40` |
| Tapis | la ligne finit par ` and is all-in` | `Joueur3 raises 485 to 505 and is all-in` |
| Type d'action | premier mot après le pseudo : `folds`, `checks`, `calls`, `bets`, `raises` | `raises 20 to 40` → mots `raises`, `20`, `to`, `40` |
| Cartes | texte entre `[` et `]` | `shows [9s 7h] (Two pairs ...)` → `9s 7h` |

**Le montant d'une action** est le total misé par le joueur sur le tour d'enchères, après l'action :

- `raises 20 to 40` : le total est écrit après `to` → 40 ;
- `calls 30` : Winamax écrit ce que le joueur **ajoute**. La SB avait déjà posté 10, donc le total
  est 10 + 30 = 40. Le dictionnaire `street_bets` retient ce que chaque joueur a déjà misé ;
- `folds` et `checks` : 0.

**Pourquoi deux attributs de cartes ?** `cards` contient les cartes **montrées** (showdown ou
résumé) ; `dealt_cards` contient les cartes reçues par l'auteur de l'historique (`Dealt to`).
Pour la matrice, seules les cartes montrées comptent : si tu es SB et que tu ne montres pas
ta main, elle ne doit pas y apparaître.

**Quand une main est-elle ignorée ?** Dès qu'une ligne n'est pas reconnue, la fonction qui la lit
« lève » une erreur (`raise ValueError("message")`). Cela interrompt la lecture de la main ;
`parse_text` « attrape » cette erreur (`try / except ValueError`), range la main dans
`ignored_hands` avec le message, et passe à la main suivante.

## Comment fonctionne `anonymize.py`

Le script lit tout le fichier, le découpe en mains, puis traite chaque main ainsi :

1. `find_player_names` lit les lignes `Seat N: <pseudo> (<tapis>)` du début de la main.
2. `get_neutral_name` donne un nom neutre à chaque pseudo. Le dictionnaire des noms est
   **partagé par tout le fichier** : un joueur présent dans plusieurs mains garde le même nom.
3. `replace_name_in_line` remplace le pseudo dans chaque ligne.
4. `find_leftover_names` vérifie qu'aucun pseudo d'origine ne reste dans la main.

**Pourquoi ne pas faire un simple « rechercher / remplacer » sur tout le texte ?**
Parce qu'un pseudo peut être un mot que Winamax utilise : un joueur nommé `King` abîmerait
la ligne `... with High card : King`. Dans un historique Winamax, un pseudo n'apparaît qu'à
trois endroits : au début d'une ligne d'action, après `Seat N: ` et après `Dealt to `.
Le script ne remplace donc qu'à ces endroits.

**Pourquoi trier les pseudos du plus long au plus court ?**
Si deux joueurs s'appellent `Max` et `Max 75`, la ligne `Max 75 folds` commence aussi par
`Max `. En essayant `Max 75` d'abord, on remplace le bon pseudo.

Le script n'utilise **aucune expression régulière** : les méthodes de chaîne
(`startswith`, `index`, `rindex`) suffisent.

## Le format réel des historiques Winamax

Libellés observés dans un vrai fichier Expresso (5 650 mains, octobre 2026). Ils servent
de référence pour le parseur, qui lit toutes les mains de ce fichier sans en ignorer aucune.

### Fichier

- Encodage **UTF-8 sans BOM**, fins de ligne Unix (`\n`).
- Les mains sont séparées par **deux lignes vides**.
- L'ordre des mains n'est **pas garanti** (plutôt de la plus récente à la plus ancienne, mais
  pas strictement) : le code ne doit pas dépendre de cet ordre.

### En-tête d'une main

```
Winamax Poker - Tournament "Expresso" buyIn: 1.86€ + 0.14€ level: 1 - HandId: #5172839163690483713-4-1792251452 - Holdem no limit (10/20) - 2026/10/17 15:37:32 UTC
Table: 'Expresso(1204395472)#0' 3-max (real money) Seat #3 is the button
Seat 1: Joueur1 (450)
Seat 2: Joueur2 (460)
Seat 3: Joueur3 (590)
```

- Les blindes sont entre parenthèses après `Holdem no limit` : `(petite blinde/grosse blinde)`.
- Le tapis de chaque joueur est entre parenthèses, en jetons, **avant** les blindes.
- Un joueur éliminé **disparaît** des sièges : une main à 2 joueurs n'a que 2 lignes `Seat`.
  Il n'y a **pas** de joueur « sitting out » (assis mais absent) dans ces fichiers.

### Blindes et antes

```
*** ANTE/BLINDS ***
Joueur1 posts small blind 10
Joueur2 posts big blind 20
Dealt to Joueur3 [Qs Th]
```

- **Pas d'antes** dans les Expresso (aucune ligne `posts ante`).
- Un joueur qui n'a pas assez pour payer sa blinde la paye à tapis :
  `Joueur2 posts big blind 40 and is all-in`.
- `Dealt to` ne montre que les cartes du joueur qui a enregistré l'historique.
- À 2 joueurs, le bouton paye la petite blinde (règle du heads-up).
- En 3-handed, le joueur qui ne paye aucune blinde est toujours celui de `Seat #X is the button`
  (vérifié sur toutes les mains du fichier).

### Actions

| Action | Exemple | Remarque |
|---|---|---|
| Fold | `Joueur2 folds` | |
| Check | `Joueur1 checks` | |
| Call | `Joueur1 calls 30` | Montant **ajouté**, pas le total. |
| Bet | `Joueur1 bets 60` | |
| Raise | `Joueur3 raises 20 to 40` | « relance de 20, **pour un total de** 40 ». Le total est après `to`. |
| All-in | `... and is all-in` | Ajouté à la fin de `calls`, `bets`, `raises` ou d'une blinde. |

Les sections de la main sont annoncées par `*** PRE-FLOP ***`, `*** FLOP *** [..]`,
`*** TURN *** [..][..]`, `*** RIVER *** [..][..]`, `*** SHOW DOWN ***`, `*** SUMMARY ***`.

### Showdown et résumé

```
*** SHOW DOWN ***
Joueur3 shows [Qs Th] (One pair : 8)
Joueur1 shows [9s 7h] (Two pairs : 8 and 7)
Joueur1 collected 100 from pot
*** SUMMARY ***
Total pot 100 | No rake
Board: [4h 7c 8s Jh 8h]
Seat 1: Joueur1 (small blind) showed [9s 7h] and won 100 with Two pairs : 8 and 7
Seat 3: Joueur3 (button) showed [Qs Th] and lost with One pair : 8
```

- Les cartes montrées apparaissent dans `shows [..]` **et** dans le résumé (`showed [..]`).
- Avec plusieurs pots : `collected 168 from main pot`, `collected 1332 from side pot 1`.
- Le résumé ne liste que les joueurs qui gagnent ou qui montrent leurs cartes :
  les joueurs qui ont foldé n'y apparaissent pas.
- Sans showdown : `Seat 1: Joueur1 (big blind) won 80`.
- Aucune ligne `mucks` ni `doesn't show` n'a été observée.
- Un gagnant peut montrer ses cartes **sans showdown**, après que tout le monde a foldé.
  La ligne `Joueur1 shows [Kd Ks] (One pair : Kings)` apparaît alors dans la section du tour
  en cours (préflop, flop…), et non dans `*** SHOW DOWN ***`.

## Glossaire

| Terme | Sens |
|---|---|
| BB, SB, BTN | Big blind, small blind, bouton (les trois positions en 3-handed). |
| Tapis en BB | Tapis du joueur divisé par la grosse blinde. 300 jetons à 10/20 = 15 BB. |
| Open | Première relance d'une main, quand personne n'a encore relancé. |
| Limp | Payer simplement la grosse blinde au lieu de relancer. |
| 3-bet | Relance d'une relance. |
| Showdown | Fin de la main où les joueurs restants montrent leurs cartes. |
| Fixture | Fichier de données fixe utilisé par les tests. |
| Classe | Un « modèle » d'objet : `Player` décrit ce qu'est un joueur ; `Player("Joueur1", 1, 450)` crée un joueur précis (un objet). |
| `__init__` | La fonction appelée à la création d'un objet ; elle remplit ses attributs (`self.name = name`). Comme `__construct` en PHP. |
| `self` | L'objet sur lequel on travaille, comme `$this` en PHP. |
| `__repr__` | Le texte affiché quand on fait `print(objet)` ; utile pour déboguer. Comme `__toString` en PHP. |
| `None` | « Pas de valeur », comme `null` en PHP. |
| `raise` / `try` / `except` | Lever une erreur / essayer un bloc / attraper l'erreur. Comme `throw` / `try` / `catch` en PHP. |
| Dictionnaire (`dict`) | Tableau associatif, comme un `array` PHP avec des clés : `{"Max": "Joueur1"}`. |
| Liste (`list`) | Tableau indexé, comme un `array` PHP sans clés : `["a", "b"]`. |
