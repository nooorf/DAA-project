import random

import networkx as nx
import pytest

from bellman_ford import INF, bellman_ford
from dijkstra_array import dijkstra_array
from generators import add_negative_edges_without_cycle, random_graph
from dijkstra_heap import dijkstra_heap

NONNEGATIVE_ALGORITHMS = [
    ("dijkstra_heap", dijkstra_heap),
    ("bellman_ford", bellman_ford),
    # ("dijkstra_heap", dijkstra_heap),     add when merged
    ("dijkstra_array", dijkstra_array),
]

SEEDS = range(40)

def cheapest_weights(adj):
    """{(u, v): smallest weight of any edge u -> v}  (handles parallel edges)."""
    best = {}
    for u in range(len(adj)):
        for v, w in adj[u]:
            if (u, v) not in best or w < best[(u, v)]:
                best[(u, v)] = w
    return best


def to_networkx(adj):
    g = nx.DiGraph()
    g.add_nodes_from(range(len(adj)))
    for (u, v), w in cheapest_weights(adj).items():
        g.add_edge(u, v, weight=w)
    return g


def reference_distances(adj, source):
    """Distances from networkx's own Bellman-Ford, inf for unreachable."""
    found = nx.single_source_bellman_ford_path_length(to_networkx(adj), source)
    return [found.get(v, INF) for v in range(len(adj))]


def reference_has_reachable_negative_cycle(adj, source):
    g = to_networkx(adj)
    reachable = nx.descendants(g, source) | {source}
    return nx.negative_edge_cycle(g.subgraph(reachable).copy())


def check_paths_match_distances(adj, result):
    """Every reachable v: walking pred back to the source gives a real path
    whose total weight is exactly dist[v]."""
    w = cheapest_weights(adj)
    for v in range(len(adj)):
        path = result.path_to(v)
        if result.dist[v] == INF:
            assert path is None
            continue
        assert path[0] == result.source and path[-1] == v
        total = sum(w[(a, b)] for a, b in zip(path, path[1:]))
        assert total == result.dist[v]


def check_is_negative_cycle(adj, cycle):
    w = cheapest_weights(adj)
    edges = list(zip(cycle, cycle[1:] + cycle[:1]))   # last vertex back to first
    assert all(e in w for e in edges), "reported cycle uses an edge that does not exist"
    assert sum(w[e] for e in edges) < 0, "reported cycle is not negative"


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("name, algorithm", NONNEGATIVE_ALGORITHMS)
def test_nonnegative_random_graphs(seed, name, algorithm):
    rng = random.Random(seed)
    n = rng.randint(2, 40)
    m = rng.randint(n - 1, min(n * (n - 1), 4 * n))
    adj = random_graph(n, m, seed, w_min=0, w_max=20)
    source = rng.randrange(n)

    result = algorithm(adj, source)
    assert result.dist == reference_distances(adj, source), name
    check_paths_match_distances(adj, result)


@pytest.mark.parametrize("seed", SEEDS)
def test_negative_edges_without_cycle(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 40)
    m = rng.randint(n - 1, min(n * (n - 1), 4 * n))
    adj = add_negative_edges_without_cycle(random_graph(n, m, seed, w_min=0, w_max=20), seed)

    result = bellman_ford(adj, 0)
    assert not result.has_negative_cycle
    assert result.dist == reference_distances(adj, 0)
    check_paths_match_distances(adj, result)


def test_potential_graphs_really_contain_negative_edges():
    """Make sure the test above is not secretly only testing nonnegative graphs."""
    with_negatives = 0
    for seed in SEEDS:
        rng = random.Random(seed)
        n = rng.randint(2, 40)
        m = rng.randint(n - 1, min(n * (n - 1), 4 * n))
        adj = add_negative_edges_without_cycle(random_graph(n, m, seed, w_min=0, w_max=20), seed)
        if any(w < 0 for row in adj for _, w in row):
            with_negatives += 1
    assert with_negatives >= 0.9 * len(SEEDS)


@pytest.mark.parametrize("seed", range(300))
def test_random_mixed_weights_cycle_detection(seed):
    """Random negative weights: some graphs have a negative cycle, some do not."""
    rng = random.Random(seed)
    n = rng.randint(2, 15)
    m = rng.randint(n - 1, min(n * (n - 1), 3 * n))
    adj = random_graph(n, m, seed, w_min=-5, w_max=20)
    source = rng.randrange(n)

    result = bellman_ford(adj, source)
    expected_cycle = reference_has_reachable_negative_cycle(adj, source)
    assert result.has_negative_cycle == expected_cycle
    if expected_cycle:
        check_is_negative_cycle(adj, result.negative_cycle)
    else:
        assert result.dist == reference_distances(adj, source)
        check_paths_match_distances(adj, result)


def test_mixed_seeds_cover_both_outcomes():
    """Make sure the test above really exercises both branches."""
    outcomes = set()
    for seed in range(300):
        rng = random.Random(seed)
        n = rng.randint(2, 15)
        m = rng.randint(n - 1, min(n * (n - 1), 3 * n))
        adj = random_graph(n, m, seed, w_min=-5, w_max=20)
        outcomes.add(bellman_ford(adj, rng.randrange(n)).has_negative_cycle)
    assert outcomes == {True, False}


@pytest.mark.parametrize("seed", SEEDS)
def test_early_exit_does_not_change_the_answer(seed):
    rng = random.Random(seed)
    n = rng.randint(2, 40)
    adj = add_negative_edges_without_cycle(random_graph(n, 3 * n if n > 3 else n - 1, seed), seed)
    fast = bellman_ford(adj, 0, early_exit=True)
    full = bellman_ford(adj, 0, early_exit=False)
    assert fast.dist == full.dist
    assert fast.passes <= full.passes
