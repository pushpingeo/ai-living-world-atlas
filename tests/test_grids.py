"""atlas/grids.py: country files go onto the world grid whole-cell, and anything off it stops the build."""
import numpy as np
import pytest

from atlas import grids as g


def test_offsets_are_whole_cells_on_a_shared_part_cell_grid():
    # GBR and IRL corners as shipped: 0.8501 of a cell in x, 0.05 in y
    gb = (-180 + 20561.8501 * g.CELL, 90 - 3496.05 * g.CELL)
    ie = (-180 + 20319.8501 * g.CELL, 90 - 4146.05 * g.CELL)
    o = g.world_origin(*gb)
    assert -180 - g.CELL < o[0] <= -180 and 90 <= o[1] < 90 + g.CELL
    (r1, c1), (r2, c2) = g.cell_offset(*gb, o), g.cell_offset(*ie, o)
    assert (r2 - r1, c1 - c2) == (650, 242)
    with pytest.raises(ValueError):
        g.cell_offset(gb[0] + g.CELL / 3, gb[1], o)


def test_place_rounds_keeps_nodata_and_counts_shared_cells():
    w, n = np.full((4, 4), g.NODATA, dtype="uint8"), [0]
    assert g.place(w, n, np.array([[0.984, -9999], [0.004, 1.0]], dtype="float32"), -9999, 0, 0) == 3
    assert w[:2, :2].tolist() == [[98, 255], [0, 100]] and n == [0]
    g.place(w, n, np.array([[0.5, 0.7]], dtype="float32"), -9999, 0, 0)  # first cell already taken: the higher stays
    assert w[0, :2].tolist() == [98, 70] and n == [1]


def test_place_refuses_values_off_the_grid_or_out_of_range():
    w = np.full((2, 2), g.NODATA, dtype="uint8")
    g.place(w, [0], np.array([[-9999, 0.5]], dtype="float32"), -9999, 0, -1)  # only an empty cell hangs over: fine
    assert w[0, 0] == 50
    with pytest.raises(ValueError):
        g.place(w, [0], np.array([[0.5, 0.5]], dtype="float32"), -9999, 0, -1)
    with pytest.raises(ValueError):
        g.place(w, [0], np.array([[1.5]], dtype="float32"), -9999, 0, 0)


def test_margins_say_when_they_are_not_constant():
    a = np.array([[0.6, 0.7, -9999]], dtype="float32")
    m = g.margins(a, a - 0.5, np.ones_like(a), -9999)
    assert m == {"below": 0.5, "constant": True, "above": None}
    assert g.margins(a, a - np.array([[0.5, 0.3, 0]], dtype="float32"), np.ones_like(a), -9999)["constant"] is False


def test_kosovo_goes_on_the_nearest_cell_and_nothing_else_may():
    o = g.world_origin(-180 + 20561.8501 * g.CELL, 90 - 3496.05 * g.CELL)
    x, y = o[0] + 24002.15 * g.CELL, o[1] - 5608.95 * g.CELL
    assert g.cell_offset(x, y, o, g.OFF_GRID["XKX"]) == (5609, 24002)
    with pytest.raises(ValueError):
        g.cell_offset(x, y, o)
