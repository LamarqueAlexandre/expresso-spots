# expresso-spots

Outil Python qui analyse un historique de mains Winamax (tournois Expresso, 3 joueurs)
et calcule des statistiques sur des spots préflop.

Premier spot disponible : **la SB face à un open du bouton**. Pour un fichier d'historique,
l'outil affiche :

- combien de mains correspondent au spot ;
- à quelle fréquence la SB **paye** (call) l'open du bouton, ex. `24,3 % (85 / 350)` ;
- une **matrice 13x13** des mains que la SB a montrées après avoir payé
  (quelles mains de départ elle paye vraiment).

## Documentation

| Document | Contenu |
|---|---|
| [docs/GUIDE_LECTURE.md](docs/GUIDE_LECTURE.md) | **Pour lire le code** : par où commencer, le trajet d'une main dans le code, le rôle de chaque fichier, comment ajouter un spot, glossaire poker et Python. |
| [docs/SPEC.md](docs/SPEC.md) | Les spécifications : définition exacte du spot, format des fichiers Winamax, architecture. |
| [tests/fixtures/README.md](tests/fixtures/README.md) | Les mains de test et ce que chacune doit donner. |

Chaque fonction du code a aussi une docstring en français (le texte entre `"""` sous sa
définition) qui explique ce qu'elle reçoit et ce qu'elle renvoie.

## Organisation du projet

```
app.py                  interface Streamlit (point d'entrée)
anonymize.py            outil pour anonymiser des mains avant de les mettre dans les tests
expresso_spots/         le code d'analyse
    models.py             les objets Player, Action, Hand
    parser.py             texte Winamax -> liste de Hand
    sequence.py           résumé préflop d'une main ("BTN:R SB:C BB:F")
    spots.py              définition des spots
    stats.py              fréquence de call
    matrix.py             matrice 13x13 des mains montrées
    display.py            mise en forme des résultats pour l'interface
tests/                  tests pytest, et mains de test dans tests/fixtures/
docs/                   documentation
data/                   les historiques Winamax réels (non versionné)
```

## Installation

Il faut Python 3.11 ou plus.

```bash
# Créer un environnement virtuel (un dossier .venv propre au projet)
python -m venv .venv

# L'activer
# - sous Windows (PowerShell) :
.venv\Scripts\Activate.ps1
# - sous Windows (Git Bash) :
source .venv/Scripts/activate
# - sous Linux / macOS :
source .venv/bin/activate

# Installer les dépendances
pip install -r requirements.txt
```

## Les historiques de mains

Placer ses fichiers Winamax dans le dossier `data/`. Ce dossier est ignoré par Git :
les vrais historiques (et les pseudos qu'ils contiennent) ne sont jamais publiés.

## Lancer l'interface

Depuis le dossier du projet, environnement virtuel activé :

```bash
streamlit run app.py
```

Le navigateur s'ouvre sur l'application (sinon, aller sur l'adresse affichée,
en général http://localhost:8501). Ensuite :

1. choisir un fichier d'historique Winamax (`.txt`), par exemple dans `data/` ;
2. choisir le spot dans le menu déroulant ;
3. lire les résultats : nombre de mains lues et ignorées, nombre de mains éligibles,
   fréquence de call (ex. `42,5 % (17 / 40)`) et matrice 13x13 des mains montrées.

Pour arrêter l'application : `Ctrl + C` dans le terminal.

## Anonymiser des mains

Pour ajouter une main aux tests, il faut d'abord l'anonymiser :

```bash
python anonymize.py chemin/main_brute.txt tests/fixtures/nom_du_cas.txt
```

Voir [tests/fixtures/README.md](tests/fixtures/README.md) pour la marche à suivre.

## Lancer les tests

Depuis le dossier du projet, environnement virtuel activé :

```bash
python -m pytest
```

Pour plus de détails : `python -m pytest -v` affiche le nom de chaque test,
`python -m pytest tests/test_spots.py` ne lance que les tests d'un fichier.
