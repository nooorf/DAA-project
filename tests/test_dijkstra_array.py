import copy
import random
from pathlib import Path

import networkx as nx
import pytest

from bellman_ford import bellman_ford
from dijkstra_array import INF, dijkstra_array
from generators import random_graph
from graph_io import count_edges, read_graph

GRAPHS = Path(__file__).parent / "graphs"


def load(filename):
    return read_graph(GRAPHS / filename)


def run(filename, source=0, **kwargs):
    return dijkstra_array(load(filename), source, **kwargs)


def path_weight(adj, path):
    """Total weight of a path, using the cheapest edge when there are parallel ones."""
    return sum(min(w for x, w in adj[a] if x == b) for a, b in zip(path, path[1:]))


# ---------------------------------------------------------------------------
# The three self-tests from the plan, each with a hand-computed answer
# written out round by round in the graph file.
# ---------------------------------------------------------------------------

def test_baseline_distances_paths_and_order():
    r = run("dijkstra_array_baseline.txt")
    assert r.dist == [0, 3, 2, 8, 10, 12, 13]
    assert r.pred == [None, 2, 0, 1, 3, 4, 5]
    assert r.order == [0, 2, 1, 3, 4, 5, 6]
    assert r.path_to(6) == [0, 2, 1, 3, 4, 5, 6]
    assert r.relaxations == 11


def test_baseline_from_another_source():
    r = run("dijkstra_array_baseline.txt", source=2)
    assert r.dist == [INF, 1, 0, 6, 8, 10, 11]
    assert r.path_to(0) is None
    assert r.path_to(2) == [2]


def test_ties_follow_the_documented_rules():
    r = run("dijkstra_array_ties.txt")
    assert r.dist == [0, 2, 2, 5, 4, 6]
    assert r.order == [0, 1, 2, 4, 3, 5]          # rule (a): 1 before 2 on the tie
    assert r.pred == [None, 0, 0, 1, 2, 4]        # rule (b): first path found is kept
    assert r.path_to(3) == [0, 1, 3]
    assert r.path_to(5) == [0, 2, 4, 5]


def test_ties_give_the_same_path_every_run_and_for_any_edge_order():
    adj = load("dijkstra_array_ties.txt")
    first = dijkstra_array(adj, 0)
    rng = random.Random(2026)
    for _ in range(25):
        shuffled = [rng.sample(row, len(row)) for row in adj]
        r = dijkstra_array(shuffled, 0)
        assert (r.dist, r.pred, r.order) == (first.dist, first.pred, first.order)


def test_disconnected_graph_reports_infinity_instead_of_crashing():
    r = run("dijkstra_array_disconnected.txt")
    assert r.dist == [0, 5, 6, 8, INF, INF, INF]
    assert r.pred == [None, 0, 1, 2, None, None, None]
    assert [r.path_to(v) for v in (4, 5, 6)] == [None, None, None]
    assert r.order == [0, 1, 2, 3]
    assert r.scans == 5 * 7          # 4 useful rounds + 1 round that finds only inf


def test_disconnected_graph_from_the_other_piece():
    r = run("dijkstra_array_disconnected.txt", source=4)
    assert r.dist == [4, 9, 10, 12, 0, 3, INF]
    assert r.path_to(3) == [4, 5, 0, 1, 2, 3]


# ---------------------------------------------------------------------------
# Noor's hand-checked graphs: expected values copied from test_bellman_ford.py.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("filename, source, expected", [
    ("01_nonnegative.txt", 0, [0, 3, 1, 4, 7, 8]),
    ("01_nonnegative.txt", 2, [INF, 2, 0, 3, 6, 7]),
    ("04_negative_cycle_unreachable.txt", 0, [0, 2, 5, INF, INF]),  # negative edges never reached
    ("05_disconnected.txt", 0, [0, 3, 7, INF, INF, INF]),
    ("06_single_vertex.txt", 0, [0]),
    ("07_source_no_out_edges.txt", 0, [0, INF, INF]),
    ("08_zero_weight_cycle.txt", 0, [0, 1, 1, 3]),
    ("10_parallel_edges.txt", 0, [0, 2, 3]),
])
def test_shared_hand_checked_graphs(filename, source, expected):
    assert run(filename, source).dist == expected


def test_shared_graph_path():
    assert run("01_nonnegative.txt").path_to(5) == [0, 2, 1, 3, 4, 5]


# ---------------------------------------------------------------------------
# Negative weights
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("filename", [
    "02_negative_no_cycle.txt",
    "03_negative_cycle_reachable.txt",
    "09_negative_self_loop.txt",
    "11_dijkstra_counterexample.txt",
])
def test_negative_weight_is_rejected(filename):
    with pytest.raises(ValueError, match="negative edge weight"):
        run(filename)


def test_allow_negative_reproduces_the_textbook_wrong_answer():
    # Vertex 1 is finalized at 2 before the path 0 -> 2 -> 1 of weight 1 is
    # seen, so d(3) stays 3 although the true answer is 2.
    adj = load("11_dijkstra_counterexample.txt")
    wrong = dijkstra_array(adj, 0, allow_negative=True)
    assert wrong.dist == [0, 2, 3, 3]
    assert bellman_ford(adj, 0).dist == [0, 1, 3, 2]


# ---------------------------------------------------------------------------
# Input checks and the shared interface
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("bad_source", [-1, 7, 100])
def test_invalid_source_is_rejected(bad_source):
    with pytest.raises(ValueError):
        run("dijkstra_array_baseline.txt", source=bad_source)


def test_input_graph_is_not_modified():
    adj = load("dijkstra_array_baseline.txt")
    before = copy.deepcopy(adj)
    dijkstra_array(adj, 0)
    assert adj == before


def test_result_also_works_as_a_dist_pred_pair():
    r = run("dijkstra_array_baseline.txt")
    dist, pred = r
    assert dist is r.dist and pred is r.pred
    assert r[0] is r.dist and r[1] is r.pred


def test_recorded_steps_match_the_hand_computation():
    r = run("dijkstra_array_baseline.txt", record_steps=True)
    assert [u for u, _ in r.steps] == r.order
    assert r.steps[:3] == [(0, [1, 2]), (2, [1, 3, 4]), (1, [3])]
    assert sum(len(lowered) for _, lowered in r.steps) == r.relaxations
    assert run("dijkstra_array_baseline.txt").steps is None


# ---------------------------------------------------------------------------
# Cost: every round reads all V array entries
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("n", [1, 2, 10, 60])
def test_fully_reachable_graph_scans_exactly_v_squared(n):
    m = min(3 * n, n * (n - 1)) if n > 1 else 0
    adj = random_graph(n, max(m, n - 1), seed=n)   # every vertex reachable from 0
    r = dijkstra_array(adj, 0)
    assert len(r.order) == n
    assert r.scans == n * n
    assert r.relaxations <= count_edges(adj)


# ---------------------------------------------------------------------------
# Randomized cross-checks against networkx and Bellman-Ford
# ---------------------------------------------------------------------------

def networkx_distances(adj, source):
    g = nx.DiGraph()
    g.add_nodes_from(range(len(adj)))
    for u, row in enumerate(adj):
        for v, w in row:
            if not g.has_edge(u, v) or w < g[u][v]["weight"]:
                g.add_edge(u, v, weight=w)
    found = nx.single_source_dijkstra_path_length(g, source)
    return [found.get(v, INF) for v in range(len(adj))]


@pytest.mark.parametrize("seed", range(80))
def test_random_graphs_match_networkx_and_bellman_ford(seed):
    rng = random.Random(seed)
    n = rng.randint(1, 50)
    max_m = n * (n - 1)
    m = rng.randint(n - 1, max_m) if seed % 4 == 0 else rng.randint(n - 1, min(max_m, 4 * n))
    w_max = rng.choice([1, 3, 20, 1000])           # small ranges give many ties
    adj = random_graph(n, m, seed, w_min=0, w_max=w_max)
    source = rng.randrange(n)                      # not always 0, so some vertices are unreachable

    r = dijkstra_array(adj, source)
    assert r.dist == networkx_distances(adj, source)
    assert r.dist == bellman_ford(adj, source).dist

    finalized = [r.dist[v] for v in r.order]
    assert finalized == sorted(finalized)          # Dijkstra finalizes in distance order
    for v in range(n):
        path = r.path_to(v)
        if r.dist[v] == INF:
            assert path is None and v not in r.order
        else:
            assert path[0] == source and path[-1] == v
            assert path_weight(adj, path) == r.dist[v]
