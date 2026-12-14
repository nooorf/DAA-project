import math
from pathlib import Path

import pytest

from dijkstra_heap import dijkstra_heap, reconstruct_path
from graph_io import read_graph

GRAPHS = Path(__file__).parent / "graphs"
INF = math.inf


def path_weight(adj, path):
    total = 0
    for u, v in zip(path, path[1:]):
        total += min(w for x, w in adj[u] if x == v)
    return total


def assert_pred_consistent(adj, source, dist, pred):
    """Every reachable vertex's predecessor path is a real path whose weight is dist[v]."""
    for v in range(len(adj)):
        path = reconstruct_path(pred, source, v)
        if dist[v] == INF:
            assert path == []
        else:
            assert path[0] == source and path[-1] == v
            assert path_weight(adj, path) == dist[v]


def test_small_graph_matches_hand_computed_distances():
    adj = read_graph(GRAPHS / "small.txt")
    dist, pred = dijkstra_heap(adj, 0)
    assert dist == [0, 7, 9, 20, 20, 11, 21]
    assert reconstruct_path(pred, 0, 6) == [0, 2, 5, 4, 6]
    assert_pred_consistent(adj, 0, dist, pred)


def test_equal_weight_paths_give_correct_distances_and_a_valid_path():
    adj = read_graph(GRAPHS / "ties.txt")
    dist, pred = dijkstra_heap(adj, 0)
    assert dist == [0, 1, 1, 2, 4]
    # Ties may be broken either way, so check the path is *a* shortest path
    # rather than asserting one particular predecessor.
    assert_pred_consistent(adj, 0, dist, pred)


@pytest.mark.parametrize("source, expected", [
    (0, [0, 2, 5, INF, INF, INF, INF]),
    (3, [5, 7, 10, 0, 1, 2, INF]),
])
def test_disconnected_graph_reports_infinity_for_unreachable(source, expected):
    adj = read_graph(GRAPHS / "disconnected.txt")
    dist, pred = dijkstra_heap(adj, source)
    assert dist == expected
    assert pred[6] is None
    assert reconstruct_path(pred, source, 6) == []
    assert_pred_consistent(adj, source, dist, pred)


def test_vertex_improved_several_times_despite_stale_heap_entries():
    # Distance to 3 goes 10 -> 6 -> 3 as better paths are found, so the heap
    # still holds two stale entries for vertex 3 after it is finalized.
    adj = [[(3, 10), (1, 1)], [(3, 5), (2, 1)], [(3, 1)], []]
    dist, pred = dijkstra_heap(adj, 0)
    assert dist == [0, 1, 2, 3]
    assert reconstruct_path(pred, 0, 3) == [0, 1, 2, 3]


def test_single_vertex():
    dist, pred = dijkstra_heap([[]], 0)
    assert (dist, pred) == ([0], [None])


def test_result_object_matches_the_shared_runner_interface():
    result = dijkstra_heap([[(1, 2)], [], []], 0)
    dist, pred = result
    assert dist is result.dist and pred is result.pred
    assert result.source == 0
    assert result.path_to(1) == [0, 1]
    assert result.path_to(0) == [0]
    assert result.path_to(2) is None


def test_float_weights():
    adj = [[(1, 0.5), (2, 2.25)], [(2, 1.25)], []]
    dist, _ = dijkstra_heap(adj, 0)
    assert dist == [0, 0.5, 1.75]


def test_negative_weight_is_rejected():
    adj = [[(1, 2)], [(2, -1)], []]
    with pytest.raises(ValueError, match="negative"):
        dijkstra_heap(adj, 0)


@pytest.mark.parametrize("source", [-1, 3])
def test_invalid_source_is_rejected(source):
    with pytest.raises(ValueError, match="source"):
        dijkstra_heap([[], [], []], source)


@pytest.mark.parametrize("seed", range(5))
@pytest.mark.parametrize("float_weights", [False, True])
def test_random_50_node_graph_matches_networkx(seed, float_weights):
    import random

    import networkx as nx

    rng = random.Random(seed)
    G = nx.gnm_random_graph(50, 200, seed=seed, directed=True)
    for u, v in G.edges:
        G[u][v]["weight"] = rng.uniform(0, 20) if float_weights else rng.randint(0, 20)
    adj = [[(v, G[u][v]["weight"]) for v in G.successors(u)] for u in range(50)]

    dist, pred = dijkstra_heap(adj, 0)
    expected = nx.single_source_dijkstra_path_length(G, 0)
    for v in range(50):
        assert dist[v] == pytest.approx(expected.get(v, INF))
    for v in range(50):
        path = reconstruct_path(pred, 0, v)
        if path:
            assert path_weight(adj, path) == pytest.approx(dist[v])
