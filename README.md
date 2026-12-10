# expresso-spots

Outil Python qui analyse un historique de mains Winamax (tournois Expresso, 3 joueurs)
et calcule des statistiques sur des spots préflop.
Premier spot visé : **la SB face à un open du bouton**.

Les spécifications sont dans [docs/SPEC.md](docs/SPEC.md).
Pour comprendre le code, lire [docs/GUIDE_LECTURE.md](docs/GUIDE_LECTURE.md).

> Projet en cours : le parseur d'historiques et l'outil d'anonymisation sont disponibles ; le calcul des statistiques et l'interface arrivent ensuite.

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

## Anonymiser des mains

Pour ajouter une main aux tests, il faut d'abord l'anonymiser :

```bash
python anonymize.py chemin/main_brute.txt tests/fixtures/nom_du_cas.txt
```

Voir [tests/fixtures/README.md](tests/fixtures/README.md) pour la marche à suivre.

## Lancer les tests

```bash
python -m pytest
```
