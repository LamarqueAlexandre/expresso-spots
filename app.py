"""
Interface graphique de l'outil, avec Streamlit.

Lancement (depuis le dossier du projet, environnement virtuel activé) :
    streamlit run app.py

Streamlit exécute ce fichier de haut en bas à chaque interaction de l'utilisateur
(fichier choisi, spot changé...) et affiche au fur et à mesure ce que demandent
les fonctions st.xxx. Il n'y a donc pas de boucle ni d'événement à gérer :
on décrit simplement la page, dans l'ordre.

Ce fichier ne contient aucun calcul : il appelle le parseur, les statistiques
et la matrice, puis affiche leurs résultats.
"""

import streamlit as st

from expresso_spots.display import build_colored_matrix, format_call_frequency
from expresso_spots.matrix import build_matrix, count_hands_in_matrix
from expresso_spots.parser import decode_history_bytes, parse_text
from expresso_spots.spots import ALL_SPOTS, Spot
from expresso_spots.stats import compute_spot_stats


APP_TITLE = "expresso-spots"


def get_spot_name(spot: Spot) -> str:
    """
    Renvoie le nom d'un spot, pour l'afficher dans le menu déroulant.

    st.selectbox reçoit la liste des objets Spot ; cette fonction lui dit
    quel texte montrer pour chacun.
    """
    return spot.name


def show_file_counts(parse_result: dict):
    """
    Affiche le nombre de mains lues dans le fichier et le nombre de mains ignorées.

    Reçoit : le dictionnaire renvoyé par parse_text.
    Si des mains ont été ignorées, leur identifiant et la raison sont
    disponibles dans un bloc dépliable.
    """
    read_hand_count = len(parse_result["hands"])
    ignored_hand_count = len(parse_result["ignored_hands"])
    total_hand_count = read_hand_count + ignored_hand_count

    # st.columns découpe la ligne en colonnes, pour afficher les chiffres côte à côte.
    columns = st.columns(2)
    columns[0].metric("Mains dans le fichier", total_hand_count)
    columns[1].metric("Mains ignorées", ignored_hand_count)

    if ignored_hand_count > 0:
        with st.expander("Voir les mains ignorées et pourquoi"):
            st.table(parse_result["ignored_hands"])


def show_call_frequency(stats: dict):
    """
    Affiche le nombre de mains éligibles et la fréquence de call.

    Reçoit : le dictionnaire renvoyé par compute_spot_stats.
    Exemple d'affichage : « Fréquence de call : 42,5 % (17 / 40) ».
    """
    columns = st.columns(2)
    columns[0].metric("Mains éligibles", stats["eligible"])
    columns[1].metric("Fréquence de call", format_call_frequency(stats))


def show_matrix(grid: list):
    """
    Affiche la matrice 13x13 colorée et le nombre total de mains montrées.

    Reçoit : la grille renvoyée par build_matrix.
    """
    shown_hand_count = count_hands_in_matrix(grid)
    st.subheader("Mains montrées après un call")
    st.write("Nombre total de mains montrées : **" + str(shown_hand_count) + "**")
    st.table(build_colored_matrix(grid))
    st.caption(
        "Au-dessus de la diagonale : mains suitées (s). Sur la diagonale : paires. "
        "En dessous : mains offsuit (o). Plus la case est foncée, plus la main a été montrée."
    )


def main():
    """Décrit la page, de haut en bas."""
    st.title(APP_TITLE)
    st.write("Analyse d'un historique de mains Winamax (Expresso, 3 joueurs).")

    uploaded_file = st.file_uploader("Historique Winamax (.txt)", type=["txt"])
    selected_spot = st.selectbox("Spot", ALL_SPOTS, format_func=get_spot_name)

    if uploaded_file is None:
        st.info("Choisis un fichier d'historique pour voir les résultats.")
        return

    # Le fichier envoyé arrive sous forme d'octets : on le transforme en texte,
    # puis le parseur le découpe en mains, comme pour un fichier lu sur le disque.
    file_text = decode_history_bytes(uploaded_file.getvalue())
    parse_result = parse_text(file_text)
    hands = parse_result["hands"]

    show_file_counts(parse_result)

    stats = compute_spot_stats(hands, selected_spot)
    show_call_frequency(stats)

    grid = build_matrix(hands, selected_spot)
    show_matrix(grid)


main()
