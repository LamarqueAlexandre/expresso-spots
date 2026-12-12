"""
Mise en forme des résultats pour l'interface (app.py).

Ce fichier ne fait aucun calcul de poker : il transforme les résultats de
stats.py et matrix.py en textes et en tableaux prêts à afficher.
Il est séparé de app.py pour pouvoir être testé avec pytest, sans lancer Streamlit.
"""

import pandas

from expresso_spots.matrix import RANKS, get_all_cell_labels


# Palette de couleurs matplotlib utilisée pour la matrice : du blanc (0 main)
# au vert foncé (la main la plus souvent montrée).
MATRIX_COLOR_MAP = "Greens"

# Texte affiché quand aucune main n'est éligible (la fréquence vaut None).
NO_ELIGIBLE_HAND_TEXT = "aucune main éligible"


def format_percentage(frequency: float) -> str:
    """
    Écrit une fréquence (entre 0.0 et 1.0) en pourcentage, à la française.

    Une décimale, une virgule comme séparateur, et un espace avant le signe %.
    Exemples :
        0.425 -> "42,5 %"
        0.4   -> "40,0 %"
        1.0   -> "100,0 %"
    """
    percentage = frequency * 100
    # "{:.1f}" arrondit à une décimale et écrit avec un point : 42.5 -> "42.5".
    percentage_text = "{:.1f}".format(percentage)
    percentage_text = percentage_text.replace(".", ",")
    return percentage_text + " %"


def format_call_frequency(stats: dict) -> str:
    """
    Écrit la fréquence de call avec le nombre de calls et de mains éligibles.

    Reçoit : le dictionnaire renvoyé par compute_spot_stats.
    Renvoie : par exemple "42,5 % (17 / 40)".
    S'il n'y a aucune main éligible, renvoie "aucune main éligible".
    """
    if stats["call_frequency"] is None:
        return NO_ELIGIBLE_HAND_TEXT
    percentage_text = format_percentage(stats["call_frequency"])
    counts_text = "(" + str(stats["call"]) + " / " + str(stats["eligible"]) + ")"
    return percentage_text + " " + counts_text


def build_cell_text(label: str, count: int) -> str:
    """
    Renvoie le texte d'une case de la matrice : le libellé, puis le compte.

    Une case à 0 n'affiche que le libellé, pour que les mains réellement
    montrées ressortent dans la grille.
    Exemples :
        ("AKs", 3) -> "AKs : 3"
        ("72o", 0) -> "72o"
    """
    if count == 0:
        return label
    return label + " : " + str(count)


def build_matrix_text_table(grid: list) -> pandas.DataFrame:
    """
    Construit le tableau de textes à afficher dans la matrice.

    Reçoit : la grille de build_matrix (13 listes de 13 entiers).
    Renvoie : un DataFrame pandas de 13 lignes et 13 colonnes, nommées A, K, Q, ... 2.
              Chaque case contient le texte de build_cell_text, ex. "AKs : 3".

    Un DataFrame est un tableau à deux dimensions, avec des noms de lignes
    (l'« index ») et des noms de colonnes. Streamlit sait l'afficher directement.
    """
    labels = get_all_cell_labels()
    text_rows = []
    for row in range(len(grid)):
        text_row = []
        for column in range(len(grid[row])):
            cell_text = build_cell_text(labels[row][column], grid[row][column])
            text_row.append(cell_text)
        text_rows.append(text_row)
    return pandas.DataFrame(text_rows, index=RANKS, columns=RANKS)


def build_matrix_count_table(grid: list) -> pandas.DataFrame:
    """
    Construit le tableau des comptes de la matrice (des nombres, pas du texte).

    Même forme que build_matrix_text_table. Sert à choisir la couleur de chaque case.
    """
    return pandas.DataFrame(grid, index=RANKS, columns=RANKS)


def build_colored_matrix(grid: list):
    """
    Renvoie la matrice prête à afficher : les textes des cases, colorés selon les comptes.

    Reçoit : la grille de build_matrix.
    Renvoie : un objet « Styler » de pandas (un DataFrame avec sa mise en forme),
              que Streamlit affiche avec st.table.

    background_gradient colore chaque case avec la palette MATRIX_COLOR_MAP :
    - gmap (« gradient map ») donne les nombres qui décident des couleurs : ici les
      comptes, alors que les cases affichent du texte ;
    - axis=None compare toutes les cases entre elles (et non ligne par ligne) ;
    - vmin=0 : une case à 0 est toujours la plus claire.
    La couleur du texte passe automatiquement en blanc sur les cases foncées.
    """
    text_table = build_matrix_text_table(grid)
    count_table = build_matrix_count_table(grid)
    styled_table = text_table.style.background_gradient(
        cmap=MATRIX_COLOR_MAP,
        gmap=count_table,
        axis=None,
        vmin=0,
    )
    return styled_table
