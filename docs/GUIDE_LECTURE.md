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
5. `expresso_spots/spots.py` et `tests/test_spots.py` : le spot « SB vs open BTN », condition par condition.
6. `expresso_spots/stats.py` et `tests/test_stats.py` : le comptage des réponses et la fréquence de call.
7. `expresso_spots/matrix.py` et `tests/test_matrix.py` : la conversion des cartes et la grille 13x13.
8. `expresso_spots/display.py` et `tests/test_display.py` : la mise en forme des résultats (pourcentage, matrice colorée).
9. `app.py` : l'interface Streamlit, qui enchaîne tous les fichiers précédents.
10. `tests/fixtures/README.md` : la liste des mains de test et ce que chacune doit donner.
11. `anonymize.py` et `tests/test_anonymize.py` : l'outil qui prépare les mains de test (autonome).

## Le rôle de chaque fichier

| Fichier | Rôle |
|---|---|
| `expresso_spots/models.py` | Définit les classes `Player` (un joueur dans une main), `Action` (fold, check, call, bet, raise) et `Hand` (une main complète). Elles ne font que ranger des données, avec quelques méthodes de recherche (`get_player_by_position`, `stack_in_bb`, `preflop_actions`). |
| `expresso_spots/parser.py` | Lit un fichier d'historique, le découpe en mains et transforme chaque main en objet `Hand`. Une main illisible est ignorée (pas de plantage) et notée avec la raison. |
| `expresso_spots/sequence.py` | Résume les actions préflop d'une main en une ligne de texte, ex. `"BTN:R SB:C BB:F"`. Pratique pour repérer d'un coup d'œil le déroulé d'une main. |
| `expresso_spots/spots.py` | Définit les spots. Pour l'instant un seul : « SB vs open BTN », avec une petite fonction par condition (C1 à C6). La liste `ALL_SPOTS` regroupe les spots proposés dans l'interface. |
| `expresso_spots/stats.py` | Pour un spot et une liste de mains : compte les mains éligibles, les CALL, FOLD et RAISE, et calcule la fréquence de call. |
| `expresso_spots/matrix.py` | Convertit deux cartes en catégorie (`"Ah Kd"` → `"AKo"`) et construit la grille 13x13 qui compte les mains montrées par le joueur étudié après un CALL. |
| `expresso_spots/display.py` | Met les résultats en forme pour l'interface, sans aucun calcul de poker : la fréquence en texte (`"42,5 % (17 / 40)"`) et la matrice en tableau pandas coloré. Séparé de `app.py` pour pouvoir être testé. |
| `app.py` | L'interface Streamlit : choix du fichier et du spot, puis affichage des résultats. Elle ne fait qu'appeler les autres fichiers dans l'ordre. |
| `expresso_spots/__init__.py` | Marque le dossier `expresso_spots/` comme un « paquet » Python, c'est-à-dire un dossier dont on peut importer les fichiers (`from expresso_spots import parser`). |
| `anonymize.py` | Outil de développement. Remplace les pseudos d'un historique par `Joueur1`, `Joueur2`, … pour pouvoir copier des mains dans les tests sans publier de vrais pseudos. Réutilise `read_history_file` du parseur. |
| `tests/test_sequence.py` | Tests de la séquence préflop, sur chaque fixture et sur quelques actions isolées. |
| `tests/test_spots.py` | Un ou plusieurs tests par condition C1 à C6, qui vérifient qu'une main est exclue par la bonne condition. |
| `tests/test_stats.py` | Statistiques calculées sur l'ensemble des fixtures (résultat connu) et cas sans aucune main éligible. |
| `tests/test_matrix.py` | Conversion des cartes, position des cases (paires, suitées, offsuit), et quelles mains sont comptées ou non dans la matrice. |
| `tests/test_display.py` | Format du pourcentage et de la fréquence, texte des cases, et vérification que la matrice colorée se construit (y compris vide). |
| `tests/test_parser.py` | Tests du parseur : une série de tests par fixture, plus des mains construites à la main pour les cas d'erreur et pour le décodage d'un fichier envoyé par l'interface. |
| `tests/test_anonymize.py` | Tests de `anonymize.py`, sur des mains inventées, plus un garde-fou qui vérifie que toutes les fixtures sont anonymisées. |
| `tests/fixtures/` | Mains réelles anonymisées, une par fichier, une par cas à tester. |
| `pytest.ini` | Réglages de pytest : où sont les tests, et depuis quel dossier importer le code. |
| `requirements.txt` | Liste des bibliothèques à installer avec `pip`. |

## Le trajet d'une main

Exemple : la main de `tests/fixtures/open_btn_call_sb_showdown.txt`.

1. **Lecture du fichier.** Deux chemins possibles, qui aboutissent tous deux à `parse_text(texte)` :
   - dans les tests et `anonymize.py` : **`parse_file(chemin)`** lit le fichier sur le disque avec
     `read_history_file` (UTF-8, ou latin-1 en secours) ;
   - dans l'interface : le fichier envoyé par le navigateur arrive en **octets** ;
     **`decode_history_bytes(octets)`** le transforme en texte, avec les mêmes règles d'encodage.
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

7. **`SB_VS_BUTTON_OPEN.is_eligible(hand)`** (dans `spots.py`) vérifie les conditions C1 à C6
   avec `find_first_failed_condition`, qui renvoie `None` ici : la main est éligible.

   | Condition | Fonction | Pour cette main |
   |---|---|---|
   | C1 : 3 joueurs | `has_exactly_three_players` | 3 joueurs ✓ |
   | C2 : BTN > 15 BB | `button_stack_is_deep_enough` | 590 / 20 = 29,5 BB ✓ |
   | C3 : SB > 15 BB | `small_blind_stack_is_deep_enough` | 450 / 20 = 22,5 BB ✓ |
   | C4 : le BTN ouvre | `button_opens_with_a_raise` | 1re action : BTN RAISE ✓ |
   | C5 : open pas à tapis | `button_open_is_not_all_in` | pas « all-in », 40 < 590 ✓ |
   | C6 : la SB décide | `small_blind_acts_after_open` | 2e action : SB CALL ✓ |

8. **`SB_VS_BUTTON_OPEN.get_response(hand)`** renvoie le type de la 2e action préflop : `"CALL"`.

9. **`compute_spot_stats(hands, spot)`** (dans `stats.py`) fait ces deux appels pour chaque main
   du fichier et compte les réponses. Pour cette main, `eligible` et `call` augmentent de 1. À la fin :
   `call_frequency = call / eligible`, ou `None` s'il n'y a aucune main éligible.

10. **`build_matrix(hands, spot)`** (dans `matrix.py`) reprend chaque main. Pour celle-ci,
    `get_shown_cards_after_call` vérifie qu'elle est éligible, que la réponse est `CALL`, et renvoie
    les cartes **montrées** par la SB : `"9s 7h"`. Ensuite :

    ```
    cards_to_category("9s 7h")  ->  "97o"     (9 plus fort que 7, couleurs différentes)
    get_cell_position("97o")    ->  [7, 5]    (ligne du 7, colonne du 9 : sous la diagonale)
    grid[7][5]                  ->  0 + 1 = 1
    ```

11. **L'affichage** (dans `app.py`, avec l'aide de `display.py`) :

    ```
    format_call_frequency(stats)  ->  "40,0 % (2 / 5)"      (sur les 13 fixtures)
    count_hands_in_matrix(grid)   ->  1
    build_colored_matrix(grid)    ->  tableau 13x13, la case de la ligne « 7 », colonne « 9 » affiche "97o : 1" en vert
    ```

## L'interface (`app.py`)

**Comment Streamlit fonctionne.** Streamlit exécute `app.py` **de haut en bas, à chaque
interaction** (fichier choisi, spot changé…). Chaque appel `st.xxx(...)` ajoute un élément à la
page, dans l'ordre. Il n'y a donc ni événement ni boucle à écrire : on décrit la page. C'est
un peu comme un script PHP qui génère toute la page à chaque requête.

La fonction `main()` fait, dans l'ordre :

| Étape | Code | Ce qui s'affiche |
|---|---|---|
| Titre | `st.title(...)` | « expresso-spots » |
| Fichier | `st.file_uploader(...)` | une zone pour choisir le `.txt` ; renvoie `None` tant qu'aucun fichier n'est choisi |
| Spot | `st.selectbox("Spot", ALL_SPOTS, format_func=get_spot_name)` | un menu avec le nom de chaque spot ; renvoie l'objet `Spot` choisi |
| Pas de fichier | `st.info(...)` puis `return` | un message d'aide ; la suite n'est pas exécutée |
| Lecture | `decode_history_bytes` puis `parse_text` | — |
| Comptes | `show_file_counts` | mains dans le fichier, mains ignorées (et le détail dans un bloc dépliable) |
| Fréquence | `compute_spot_stats` puis `show_call_frequency` | mains éligibles, fréquence de call |
| Matrice | `build_matrix` puis `show_matrix` | total de mains montrées et grille colorée |

**`format_func=get_spot_name`** : le menu reçoit les objets `Spot` eux-mêmes ; `format_func`
est la fonction (passée sans parenthèses, voir « Fonction comme valeur ») qui donne le texte à
afficher pour chacun.

**La matrice colorée** (`build_colored_matrix` dans `display.py`) se construit en trois temps :

1. `build_matrix_text_table` : un DataFrame pandas de textes, ex. `"AKs : 3"`. Une case à 0
   n'affiche que son libellé (`"72o"`), pour que les mains réellement montrées ressortent.
2. `build_matrix_count_table` : le même tableau, mais avec les nombres.
3. `text_table.style.background_gradient(cmap="Greens", gmap=count_table, axis=None, vmin=0)` :
   pandas colore chaque case de texte selon le nombre de la même case. Plus le nombre est grand,
   plus le vert est foncé ; une case à 0 reste blanche. `axis=None` compare toutes les cases
   entre elles. Le résultat est affiché avec `st.table`.

**Pourquoi un fichier `display.py` à part ?** Importer `app.py` lancerait l'interface : on ne
peut pas le tester facilement avec pytest. Tout ce qui se teste (le format du pourcentage, le
contenu des cases) est donc rangé dans `display.py`, et `app.py` se contente d'afficher.

## La matrice des mains montrées

La grille a 13 lignes et 13 colonnes, dans l'ordre `A K Q J T 9 8 7 6 5 4 3 2`.
Chaque case correspond à une des 169 catégories de mains :

```
         A     K     Q    ...
    A   AA    AKs   AQs   ...     <- au-dessus de la diagonale : suitées
    K   AKo   KK    KQs   ...
    Q   AQo   KQo   QQ    ...     <- diagonale : paires
   ...                            <- en dessous : offsuit
```

- **Conversion** (`cards_to_category`) : chaque carte s'écrit en deux caractères, le rang puis la
  couleur (`"Ah"` = As de cœur, `"Td"` = Dix de carreau). On met la carte la plus forte en premier,
  puis `s` si les deux couleurs sont identiques, `o` sinon, et rien pour une paire.
- **Numéro de ligne ou de colonne** (`get_rank_index`) : la position du rang dans la liste `RANKS`
  (A → 0, K → 1, … 2 → 12). Plus le numéro est petit, plus la carte est forte.
- **Case d'une catégorie** (`get_cell_position`) : pour une suitée, ligne = carte forte et
  colonne = carte faible (au-dessus de la diagonale) ; pour une offsuit, c'est l'inverse.
  `get_cell_label` fait le chemin inverse : d'une case vers son libellé.
- **La grille** est une liste de 13 listes de 13 nombres : `grid[ligne][colonne]`.
  Comme un tableau PHP à deux dimensions `$grid[$ligne][$colonne]`.
- **Quelles mains sont comptées ?** Les mains éligibles où la SB a fait CALL **et** a montré ses
  cartes : au showdown, dans le résumé, ou volontairement après que tout le monde a foldé.
  Les cartes `Dealt to` de l'auteur de l'historique ne comptent pas s'il ne les a pas montrées.
- `count_hands_in_matrix` donne le total de mains montrées (la somme de toutes les cases).

Sur l'historique réel : 85 calls de la SB, dont **25** avec les cartes montrées.

## Le spot « SB vs open BTN »

Un spot est un objet `Spot` avec quatre attributs : un nom, la position du joueur étudié (`"SB"`),
et **deux fonctions** : `is_eligible` (la main correspond-elle au spot ?) et `get_response`
(qu'a fait le joueur étudié ?).

En Python, une fonction est une valeur comme une autre : on peut la ranger dans un attribut sans
l'appeler (on écrit son nom **sans** parenthèses), puis l'appeler plus tard :

```python
SB_VS_BUTTON_OPEN = Spot(
    "SB vs open BTN (3-handed, > 15 BB)",
    "SB",
    is_sb_vs_button_open_eligible,      # la fonction elle-même, pas son résultat
    get_sb_response_to_button_open,
)

SB_VS_BUTTON_OPEN.is_eligible(hand)     # appelle is_sb_vs_button_open_eligible(hand)
```

C'est ce qui permet à `stats.py` (et plus tard à l'interface) de traiter n'importe quel spot
de la même façon, sans savoir comment il est défini.

**Pourquoi `find_first_failed_condition` ?** Elle renvoie le nom de la première condition non
remplie (`"C1"` à `"C6"`), ce qui permet de savoir **pourquoi** une main est exclue. Les tests
s'en servent pour vérifier que chaque main de test est exclue par la bonne condition. L'ordre
des conditions compte : C1 garantit qu'il y a un BTN, une SB et une BB avant que C2 et C3 ne
lisent leurs tapis, et C4 garantit que la première action est l'open du BTN avant que C5 ne la lise.

Sur l'historique réel (5 650 mains), la répartition est la suivante :

| Première condition non remplie | Mains | Exemple typique |
|---|---|---|
| C1 (pas 3 joueurs) | 2 883 | mains à 2 joueurs |
| C2 (BTN ≤ 15 BB) | 1 088 | |
| C4 (pas d'open du BTN) | 902 | le BTN folde ou limpe |
| C3 (SB ≤ 15 BB) | 401 | |
| C5 (open à tapis) | 26 | |
| C6 | 0 | impossible en pratique une fois C1 à C5 vérifiées |
| **Éligibles** | **350** | 85 CALL, 216 FOLD, 49 RAISE → 24,3 % de call |

## Ajouter un nouveau spot

Exemple : « la BB face à un open du BTN, quand la SB s'est couchée ». Tout se passe dans `spots.py`.

```python
def is_bb_vs_button_open_eligible(hand: Hand) -> bool:
    """La main est à 3 joueurs, le BTN ouvre sans tapis, la SB folde, puis la BB décide."""
    if not has_exactly_three_players(hand):
        return False
    if not button_stack_is_deep_enough(hand):
        return False
    if not button_opens_with_a_raise(hand):
        return False
    if not button_open_is_not_all_in(hand):
        return False
    preflop_actions = hand.preflop_actions()
    if len(preflop_actions) < 3:
        return False
    # 2e action : la SB se couche.
    if preflop_actions[1].position != POSITION_SMALL_BLIND:
        return False
    if preflop_actions[1].kind != ACTION_FOLD:
        return False
    # 3e action : la décision de la BB.
    return preflop_actions[2].position == POSITION_BIG_BLIND


def get_bb_response_to_button_open(hand: Hand) -> str:
    """La réponse de la BB est la 3e action du préflop."""
    return hand.preflop_actions()[2].kind


BB_VS_BUTTON_OPEN = Spot(
    "BB vs open BTN, SB fold (3-handed)",
    POSITION_BIG_BLIND,
    is_bb_vs_button_open_eligible,
    get_bb_response_to_button_open,
)

ALL_SPOTS = [
    SB_VS_BUTTON_OPEN,
    BB_VS_BUTTON_OPEN,       # <- il suffit de l'ajouter ici
]
```

(Il faudrait aussi importer `POSITION_BIG_BLIND` en haut du fichier.) Les conditions déjà écrites
pour le premier spot (`has_exactly_three_players`, `button_opens_with_a_raise`…) se réutilisent
telles quelles. Le parseur et `stats.py` n'ont pas à être modifiés. Penser à ajouter des tests
dans `tests/test_spots.py`.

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
| Spot | Une situation précise d'une main de poker, ex. « la SB face à un open du bouton ». |
| Éligible | Se dit d'une main qui correspond au spot étudié (elle entre dans le calcul de la fréquence). |
| Suitée / offsuit | Deux cartes de la même couleur (`s`) / de couleurs différentes (`o`). |
| Matrice 13x13 | Le tableau standard des 169 mains de départ au poker (paires, suitées, offsuit). |
| Fonction comme valeur | Écrire le nom d'une fonction **sans** parenthèses la désigne sans l'appeler ; on peut alors la ranger dans une variable. Comme un `callable` en PHP. |
| Dictionnaire (`dict`) | Tableau associatif, comme un `array` PHP avec des clés : `{"Max": "Joueur1"}`. |
| Liste (`list`) | Tableau indexé, comme un `array` PHP sans clés : `["a", "b"]`. |
| Streamlit | Bibliothèque qui transforme un script Python en page web : chaque `st.xxx(...)` ajoute un élément à la page. |
| DataFrame | Tableau à deux dimensions de la bibliothèque pandas, avec des noms de lignes (l'« index ») et de colonnes. `table.loc["A", "K"]` lit la case de la ligne A, colonne K. |
| Styler | Un DataFrame avec sa mise en forme (couleurs…), obtenu par `table.style`. |
| Octets (`bytes`) | Le contenu brut d'un fichier, avant de le transformer en texte avec un encodage (`.decode("utf-8")`). |
