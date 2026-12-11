import math

from cross_check import check_graph, same_distances
from dijkstra_heap import dijkstra_heap

INF = math.inf


def test_same_distances():
    assert same_distances([0, 1.5, INF], [0, 1.5, INF])
    assert same_distances([0.1 + 0.2], [0.3])
    assert not same_distances([0, 1], [0, 2])
    assert not same_distances([0, INF], [0, 5])
    assert not same_distances([0], [0, 1])


def test_check_graph_flags_only_the_algorithm_that_disagrees():
    def wrong(adj, source):
        dist, pred = dijkstra_heap(adj, source)
        return [d + 1 for d in dist], pred

    adj = [[(1, 2)], [(2, 3)], []]
    algorithms = {"dijkstra_heap": dijkstra_heap, "copy": dijkstra_heap, "wrong": wrong}
    mismatched, reference = check_graph(algorithms, adj, 0)
    assert reference == "dijkstra_heap"
    assert mismatched == ["wrong"]
