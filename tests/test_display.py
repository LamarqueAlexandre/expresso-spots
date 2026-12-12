"""
Tests de la mise en forme des résultats (expresso_spots/display.py).
"""

from expresso_spots.display import (
    build_cell_text,
    build_colored_matrix,
    build_matrix_count_table,
    build_matrix_text_table,
    format_call_frequency,
    format_percentage,
)
from expresso_spots.matrix import build_empty_grid


def test_percentage_uses_a_comma_and_one_decimal():
    assert format_percentage(0.425) == "42,5 %"


def test_percentage_keeps_the_decimal_for_a_round_number():
    assert format_percentage(0.4) == "40,0 %"


def test_percentage_of_one_hundred():
    assert format_percentage(1.0) == "100,0 %"


def test_call_frequency_text_with_counts():
    stats = {"eligible": 40, "call": 17, "fold": 20, "raise": 3, "call_frequency": 0.425}
    assert format_call_frequency(stats) == "42,5 % (17 / 40)"


def test_call_frequency_text_without_eligible_hand():
    stats = {"eligible": 0, "call": 0, "fold": 0, "raise": 0, "call_frequency": None}
    assert format_call_frequency(stats) == "aucune main éligible"


def test_cell_text_shows_label_and_count():
    assert build_cell_text("AKs", 3) == "AKs : 3"


def test_cell_text_with_zero_shows_only_the_label():
    assert build_cell_text("72o", 0) == "72o"


def test_text_table_has_ranks_as_row_and_column_names():
    table = build_matrix_text_table(build_empty_grid())
    assert table.shape == (13, 13)
    assert list(table.index)[0] == "A"
    assert list(table.columns)[12] == "2"


def test_text_table_places_suited_hand_above_the_diagonal():
    grid = build_empty_grid()
    grid[0][1] = 2
    table = build_matrix_text_table(grid)
    # Ligne A, colonne K : AKs, montrée 2 fois.
    assert table.loc["A", "K"] == "AKs : 2"
    # Ligne K, colonne A : AKo, jamais montrée.
    assert table.loc["K", "A"] == "AKo"


def test_count_table_keeps_the_numbers():
    grid = build_empty_grid()
    grid[7][5] = 1
    table = build_matrix_count_table(grid)
    assert table.loc["7", "9"] == 1


def test_colored_matrix_can_be_rendered():
    grid = build_empty_grid()
    grid[0][0] = 4
    grid[7][5] = 1
    styled_table = build_colored_matrix(grid)
    html = styled_table.to_html()
    assert "AA : 4" in html
    assert "background-color" in html


def test_colored_matrix_with_empty_grid_does_not_crash():
    styled_table = build_colored_matrix(build_empty_grid())
    html = styled_table.to_html()
    assert "AA" in html
