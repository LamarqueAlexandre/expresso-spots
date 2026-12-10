# expresso-spots

Outil Python qui analyse un historique de mains Winamax (tournois Expresso, 3 joueurs)
et calcule des statistiques sur des spots préflop.
Premier spot visé : **la SB face à un open du bouton**.

Les spécifications sont dans [docs/SPEC.md](docs/SPEC.md).
Pour comprendre le code, lire [docs/GUIDE_LECTURE.md](docs/GUIDE_LECTURE.md).

> Projet en cours : le parseur, les spots, la fréquence de call, la matrice des mains montrées et l'interface sont disponibles ; la documentation complète arrive ensuite.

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

```bash
python -m pytest
```
