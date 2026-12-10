# Guide de lecture du code

Ce guide explique comment lire et comprendre le code du projet, même en débutant en Python.
Il est complété au fur et à mesure des issues : chaque issue y ajoute ce qu'elle apporte.

## Par où commencer

Pour l'instant, le projet contient :

1. `anonymize.py` : le script qui anonymise un historique (à lire en premier, il est autonome).
2. `tests/test_anonymize.py` : ses tests, qui montrent des exemples concrets d'entrée et de sortie.
3. `tests/fixtures/README.md` : la liste des mains de test et ce que chacune doit donner.

## Le rôle de chaque fichier

| Fichier | Rôle |
|---|---|
| `anonymize.py` | Outil de développement. Remplace les pseudos d'un historique par `Joueur1`, `Joueur2`, … pour pouvoir copier des mains dans les tests sans publier de vrais pseudos. |
| `expresso_spots/__init__.py` | Marque le dossier `expresso_spots/` comme un « paquet » Python, c'est-à-dire un dossier dont on peut importer les fichiers (`from expresso_spots import parser`). Il ne contient rien d'autre pour l'instant. |
| `tests/test_anonymize.py` | Tests de `anonymize.py`, sur des mains inventées, plus un garde-fou qui vérifie que toutes les fixtures sont anonymisées. |
| `tests/fixtures/` | Mains réelles anonymisées, une par fichier, une par cas à tester. |
| `pytest.ini` | Réglages de pytest : où sont les tests, et depuis quel dossier importer le code. |
| `requirements.txt` | Liste des bibliothèques à installer avec `pip`. |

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
de référence pour le parseur (issue suivante).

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
| Dictionnaire (`dict`) | Tableau associatif, comme un `array` PHP avec des clés : `{"Max": "Joueur1"}`. |
| Liste (`list`) | Tableau indexé, comme un `array` PHP sans clés : `["a", "b"]`. |
