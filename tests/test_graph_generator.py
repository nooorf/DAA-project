import math

import pytest

from dijkstra_heap import dijkstra_heap
from graph_generator import dense_graph, random_graph, sparse_graph
from graph_io import count_edges


@pytest.mark.parametrize("n, m", [(1, 0), (10, 9), (50, 200), (30, 30 * 29), (40, 1200)])
def test_exact_edge_count_no_self_loops_or_duplicates(n, m):
    adj = random_graph(n, m, seed=1)
    assert len(adj) == n
    assert count_edges(adj) == m
    for u, neighbours in enumerate(adj):
        targets = [v for v, _ in neighbours]
        assert u not in targets
        assert len(targets) == len(set(targets))
        assert all(1 <= w <= 100 for _, w in neighbours)


@pytest.mark.parametrize("n, m", [(2, 1), (100, 99), (100, 400)])
def test_every_vertex_reachable_from_0(n, m):
    dist, _ = dijkstra_heap(random_graph(n, m, seed=3), 0)
    assert math.inf not in dist


def test_same_seed_same_graph_different_seed_different_graph():
    assert random_graph(60, 300, seed=7) == random_graph(60, 300, seed=7)
    assert random_graph(60, 300, seed=7) != random_graph(60, 300, seed=8)


def test_sparse_and_dense_sizes():
    assert count_edges(sparse_graph(100, seed=0)) == 400
    assert count_edges(dense_graph(100, seed=0, density=0.5)) == 4950


@pytest.mark.parametrize("m", [8, 91])
def test_impossible_edge_count_is_rejected(m):
    with pytest.raises(ValueError):
        random_graph(10, m, seed=0)
