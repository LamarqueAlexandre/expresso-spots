# Fixtures de tests

Chaque fichier `.txt` contient **une seule main**, tirée d'un vrai historique Winamax et
**anonymisée** avec `anonymize.py` (les joueurs s'appellent `Joueur1`, `Joueur2`, …).
Seule exception : `quatre_joueurs_invente.txt`, écrite à la main (voir plus bas).

Rappel du spot étudié (voir `docs/SPEC.md`, section 2) : SB face à un open du bouton, en 3-handed,
tapis du BTN et de la SB > 15 BB.

| Fichier | Cas couvert | BB | Tapis BTN | Tapis SB | Éligible ? | Réponse SB |
|---|---|---|---|---|---|---|
| `open_btn_call_sb_showdown.txt` | Open BTN, call SB, showdown avec les cartes de la SB montrées (`9s 7h` → `97o`) | 20 | 29,5 BB | 22,5 BB | oui | CALL |
| `open_btn_call_sb_sans_showdown.txt` | Open BTN, call SB, la main s'arrête avant le showdown | 30 | 17,3 BB | 19 BB | oui | CALL |
| `open_btn_fold_sb.txt` | Open BTN, fold SB | 20 | 30 BB | 22,5 BB | oui | FOLD |
| `open_btn_3bet_sb.txt` | Open BTN, 3-bet SB (pas à tapis) | 20 | 25 BB | 25 BB | oui | RAISE |
| `open_btn_3bet_sb_tapis.txt` | Open BTN, 3-bet SB à tapis | 20 | 24,5 BB | 25,5 BB | oui | RAISE |
| `open_btn_tapis.txt` | Open BTN à tapis (exclu par C5) | 20 | 25,25 BB | 23 BB | non (C5) | — |
| `limp_btn.txt` | Le BTN limpe (exclu par C4) | 20 | 27 BB | 23 BB | non (C4) | — |
| `fold_btn.txt` | Le BTN folde (exclu par C4) | 30 | 31 BB | 14,3 BB | non (C4) | — |
| `tapis_sb_15bb_pile.txt` | Tapis SB **exactement** 15 BB (exclu par C3 : il faut strictement plus de 15) | 30 | 21,9 BB | 15 BB | non (C3) | — |
| `tapis_sb_moins_15bb.txt` | Tapis SB < 15 BB, la SB paye quand même (exclu par C3) | 30 | 15,3 BB | 13,6 BB | non (C3) | — |
| `tapis_btn_moins_15bb.txt` | Tapis BTN < 15 BB, la SB paye (exclu par C2) | 40 | 12,45 BB | 16,55 BB | non (C2) | — |
| `deux_joueurs.txt` | Main à 2 joueurs (exclu par C1) | 80 | — | — | non (C1) | — |
| `quatre_joueurs_invente.txt` | Main à 4 joueurs (exclu par C1) | 20 | 29,5 BB | 25 BB | non (C1) | — |

Les tapis sont ceux du **début de la main** (ligne `Seat N: JoueurX (tapis)`), divisés par la big blind.

## Pourquoi une main inventée ?

Les tables Expresso sont en **3-max** : aucune main réelle ne compte 4 joueurs.
`quatre_joueurs_invente.txt` reprend `open_btn_call_sb_showdown.txt` en ajoutant un
quatrième joueur (`Joueur2`, qui folde en premier) et la mention `4-max`. Le reste de la main
remplirait toutes les conditions du spot : seule la condition C1 doit l'exclure.

## Ajouter une fixture

1. Copier la main voulue depuis `data/` dans un fichier **hors du dépôt** (ex. un dossier temporaire).
2. L'anonymiser : `python anonymize.py chemin/main_brute.txt tests/fixtures/nom_du_cas.txt`.
3. Vérifier le message « aucun pseudo d'origine ne reste dans le fichier ».
4. Ajouter une ligne dans le tableau ci-dessus.

Le test `test_fixtures_only_use_neutral_names` (dans `tests/test_anonymize.py`) vérifie
que tous les joueurs des fixtures s'appellent bien `JoueurN`.
