"""
Checks on the campus-navigation case study (case_study/).

The plan asks for one campus route checked by hand or against a map.  Gate 1 ->
SEECS is checked both ways: its edges are added up by hand below, and its
length is compared with the OSRM walking router (case_study/data/validation.csv).
"""

import csv
import sys
from pathlib import Path

import networkx as nx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "case_study"))
from campus import DATA, INF, Campus  # noqa: E402


@pytest.fixture(scope="module")
def campus():
    return Campus()


def vertex(campus, name):
    return campus.find(name)["vertex"]


def test_campus_graph_is_what_the_case_study_describes(campus):
    assert campus.n == 864
    assert len(campus.places) == 52
    assert campus.m == 2420
    weights = {(u, v): w for u in range(campus.n) for v, w in campus.adj[u]}
    assert all(isinstance(w, int) and w >= 1 for w in weights.values())
    # every path can be walked both ways, at the same length
    assert all(weights.get((v, u)) == w for (u, v), w in weights.items())


def test_every_vertex_is_reachable_from_the_main_gate(campus):
    result = campus.shortest_paths(vertex(campus, "Gate 1"))
    assert INF not in result.dist
    assert result.scans == campus.n ** 2


def test_gate1_to_seecs_route_checked_by_hand(campus):
    gate, seecs = vertex(campus, "Gate 1"), vertex(campus, "SEECS")
    result = campus.shortest_paths(gate)
    path = result.path_to(seecs)
    assert result.dist[seecs] == 1487
    assert path[0] == gate and path[-1] == seecs

    # 33 edges whose weights add up to the distance Dijkstra reports
    assert len(path) - 1 == 33
    assert sum(campus.paths[(a, b)][0] for a, b in zip(path, path[1:])) == 1487

    # the same walk as the six legs a person follows (see run_case_study.py)
    assert [leg[1] for leg in campus.legs(path)] == [527, 131, 409, 164, 102, 154]
    assert 527 + 131 + 409 + 164 + 102 + 154 == 1487

    # no walk can be shorter than the straight line between the two places
    assert result.dist[seecs] >= campus.straight_line_m(gate, seecs)


def validation_rows():
    with open(DATA / "validation.csv", newline="") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("row", validation_rows(), ids=lambda r: f"{r['from']}->{r['to']}")
def test_routes_agree_with_the_osrm_walking_router(campus, row):
    a, b = vertex(campus, row["from"]), vertex(campus, row["to"])
    ours = campus.shortest_paths(a).dist[b]
    assert ours == int(row["ours_m"])                      # the stored table is current
    assert abs(ours - int(row["osrm_m"])) <= 0.05 * int(row["osrm_m"])


def test_hand_measurements_when_recorded(campus):
    measured = [r for r in validation_rows() if r["manual_m"].strip()]
    if not measured:
        pytest.skip("no hand measurement in case_study/data/validation.csv yet")
    for row in measured:
        a, b = vertex(campus, row["from"]), vertex(campus, row["to"])
        ours, manual = campus.shortest_paths(a).dist[b], float(row["manual_m"])
        assert abs(ours - manual) <= 0.10 * manual, f"{row['from']} -> {row['to']}"


@pytest.mark.parametrize("gate", ["Gate 1", "Gate 2", "Gate 4", "Gate 10"])
def test_campus_distances_match_networkx(campus, gate):
    g = nx.DiGraph()
    for u in range(campus.n):
        for v, w in campus.adj[u]:
            if not g.has_edge(u, v) or w < g[u][v]["weight"]:
                g.add_edge(u, v, weight=w)
    source = vertex(campus, gate)
    expected = nx.single_source_dijkstra_path_length(g, source)
    assert campus.shortest_paths(source).dist == [expected[v] for v in range(campus.n)]
