from pathlib import Path

import pytest

from bellman_ford import INF, bellman_ford
from generators import bellman_ford_best_case, bellman_ford_worst_case
from graph_io import read_graph

GRAPHS = Path(__file__).parent / "graphs"


def run(filename, source=0, **kwargs):
    return bellman_ford(read_graph(GRAPHS / filename), source, **kwargs)


def same_cycle(found, expected):
    if len(found) != len(expected):
        return False
    k = found.index(expected[0]) if expected[0] in found else -1
    return k >= 0 and found[k:] + found[:k] == expected

def test_nonnegative_graph():
    r = run("01_nonnegative.txt")
    assert not r.has_negative_cycle
    assert r.dist == [0, 3, 1, 4, 7, 8]
    assert r.path_to(5) == [0, 2, 1, 3, 4, 5]


def test_negative_edges_no_cycle():
    r = run("02_negative_no_cycle.txt")
    assert not r.has_negative_cycle
    assert r.dist == [0, 2, 4, 7, -2]
    assert r.path_to(4) == [0, 3, 2, 1, 4]


def test_dijkstra_counterexample_is_solved_correctly():
    r = run("11_dijkstra_counterexample.txt")
    assert not r.has_negative_cycle
    assert r.dist == [0, 1, 3, 2]
    assert r.path_to(3) == [0, 2, 1, 3]

def test_reachable_negative_cycle_is_detected():
    r = run("03_negative_cycle_reachable.txt")
    assert r.has_negative_cycle
    assert same_cycle(r.negative_cycle, [1, 2, 3])


def test_unreachable_negative_cycle_is_ignored():
    r = run("04_negative_cycle_unreachable.txt")
    assert not r.has_negative_cycle
    assert r.dist == [0, 2, 5, INF, INF]


def test_negative_self_loop_is_a_cycle():
    r = run("09_negative_self_loop.txt")
    assert r.has_negative_cycle
    assert r.negative_cycle == [1]


def test_zero_weight_cycle_is_not_negative():
    r = run("08_zero_weight_cycle.txt")
    assert not r.has_negative_cycle
    assert r.dist == [0, 1, 1, 3]


def test_path_to_refuses_when_there_is_a_cycle():
    r = run("03_negative_cycle_reachable.txt")
    with pytest.raises(ValueError):
        r.path_to(2)

def test_disconnected_graph_gives_infinity():
    r = run("05_disconnected.txt")
    assert r.dist == [0, 3, 7, INF, INF, INF]
    assert r.path_to(4) is None
    assert r.pred[5] is None


def test_single_vertex():
    r = run("06_single_vertex.txt")
    assert r.dist == [0]
    assert r.path_to(0) == [0]


def test_source_with_no_outgoing_edges():
    r = run("07_source_no_out_edges.txt")
    assert r.dist == [0, INF, INF]


def test_parallel_edges_take_the_cheaper_one():
    r = run("10_parallel_edges.txt")
    assert r.dist == [0, 2, 3]


def test_other_source_vertex():
    # Same graph as test 1, started from vertex 2 instead of 0.
    r = run("01_nonnegative.txt", source=2)
    assert r.dist == [INF, 2, 0, 3, 6, 7]


@pytest.mark.parametrize("bad_source", [-1, 6, 100])
def test_invalid_source_is_rejected(bad_source):
    with pytest.raises(ValueError):
        run("01_nonnegative.txt", source=bad_source)


@pytest.mark.parametrize("n", [2, 5, 50])
def test_worst_case_order_needs_all_n_minus_1_passes(n):
    adj, source = bellman_ford_worst_case(n)
    r = bellman_ford(adj, source)
    assert r.dist == [n - 1 - v for v in range(n)]
    assert r.relaxations == n - 1
    assert r.passes == n


@pytest.mark.parametrize("n", [5, 50])
def test_best_case_order_stops_after_two_passes(n):
    adj, source = bellman_ford_best_case(n)
    r = bellman_ford(adj, source)
    assert r.dist == list(range(n))
    assert r.passes == 2         


@pytest.mark.parametrize("n", [5, 50])
def test_without_early_exit_all_passes_run(n):
    adj, source = bellman_ford_best_case(n)
    r = bellman_ford(adj, source, early_exit=False)
    assert r.dist == list(range(n))
    assert r.passes == n - 1     
