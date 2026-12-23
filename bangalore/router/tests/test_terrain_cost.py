import networkx as nx
import pandas as pd
import pytest

from gnn.graph_builder import attach_elevation
from router.terrain_cost import edge_grade, speed_factor, ventilation_factor


@pytest.mark.parametrize("mode", ["walking", "jogger", "cyclist", "two_wheeler"])
def test_flat_ground_is_unchanged(mode):
    assert speed_factor(mode, 0.0) == pytest.approx(1.0)
    assert ventilation_factor(mode, 0.0) == pytest.approx(1.0)


@pytest.mark.parametrize("mode", ["walking", "cyclist"])
def test_uphill_is_slower_and_harder(mode):
    assert speed_factor(mode, 0.06) < 1.0
    assert ventilation_factor(mode, 0.06) > 1.0
    # steeper is worse
    assert speed_factor(mode, 0.10) < speed_factor(mode, 0.05)
    assert ventilation_factor(mode, 0.10) > ventilation_factor(mode, 0.05)


def test_uphill_dose_rises_for_walkers():
    # dose per metre ~ ventilation / speed
    flat = ventilation_factor("walking", 0.0) / speed_factor("walking", 0.0)
    up = ventilation_factor("walking", 0.08) / speed_factor("walking", 0.08)
    assert up > 1.3 * flat


def test_cyclist_descends_faster_with_less_effort():
    assert speed_factor("cyclist", -0.05) > 1.0
    assert ventilation_factor("cyclist", -0.05) < 1.0


def test_motorised_ignores_slope():
    assert speed_factor("two_wheeler", 0.1) == 1.0 and ventilation_factor("two_wheeler", 0.1) == 1.0


def test_grade_is_clipped_and_handles_missing():
    assert edge_grade(900.0, 910.0, 100.0) == pytest.approx(0.1)
    assert edge_grade(900.0, 1000.0, 200.0) == pytest.approx(0.3)
    assert edge_grade(900.0, 901.0, 20.0) == pytest.approx(0.01)  # short segments use a 100 m run
    assert edge_grade(None, 900.0, 100.0) == 0.0


def test_attach_elevation_sets_signed_grades(tmp_path):
    g = nx.MultiDiGraph()
    g.add_node(1)
    g.add_node(2)
    g.add_edge(1, 2, length=200.0)
    g.add_edge(2, 1, length=200.0)
    path = tmp_path / "elev.parquet"
    pd.DataFrame({"osmid": [1, 2], "elevation_true": [880.0, 890.0]}).to_parquet(path)
    attach_elevation(g, path)
    assert g[1][2][0]["grade"] == pytest.approx(0.05)
    assert g[2][1][0]["grade"] == pytest.approx(-0.05)
