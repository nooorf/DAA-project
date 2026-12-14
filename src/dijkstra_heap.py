import argparse
import heapq
import math
from dataclasses import dataclass

from graph_io import read_graph


@dataclass
class DijkstraResult:
    source: int
    dist: list  # dist[v]: shortest distance source -> v, math.inf if unreachable
    pred: list  # pred[v]: vertex before v on that path, None for source / unreachable

    def __iter__(self):
        # Lets callers write: dist, pred = dijkstra_heap(adj, source)
        return iter((self.dist, self.pred))

    def path_to(self, target):
        """Vertices on the shortest path source -> target, or None if unreachable."""
        if self.dist[target] == math.inf:
            return None
        return reconstruct_path(self.pred, self.source, target)


def dijkstra_heap(adj, source):
    """Single-source shortest paths using a binary heap (Python's heapq).

    adj[u] is a list of (v, w) pairs for directed edges u -> v with weight w >= 0.
    Returns a DijkstraResult with .dist, .pred, .source and .path_to(v);
    it also unpacks as a (dist, pred) pair.
    Raises ValueError for an invalid source or a negative edge weight.

    Running time O((V + E) log V), extra space O(V + E).
    """
    n = len(adj)
    if not 0 <= source < n:
        raise ValueError(f"source {source} is not a vertex (graph has {n} vertices)")

    dist = [math.inf] * n
    pred = [None] * n
    finalized = [False] * n

    dist[source] = 0
    heap = [(0, source)]

    while heap:
        d, u = heapq.heappop(heap)

        # heapq has no decrease-key, so an improved distance is pushed as a new
        # entry and the old one stays behind. Once u has been finalized, any
        # later entry for u is stale (its distance is >= dist[u]): skip it.
        if finalized[u]:
            continue
        finalized[u] = True

        # Invariant: d == dist[u] is now the true shortest distance to u.
        for v, w in adj[u]:
            if w < 0:
                raise ValueError(f"negative edge weight {w} on edge {u} -> {v}")
            new_dist = d + w
            if new_dist < dist[v]:
                dist[v] = new_dist
                pred[v] = u
                heapq.heappush(heap, (new_dist, v))

    return DijkstraResult(source, dist, pred)


def reconstruct_path(pred, source, target):
    """Vertices on the shortest path source -> target, or [] if target is unreachable."""
    if target != source and pred[target] is None:
        return []
    path = [target]
    while path[-1] != source:
        path.append(pred[path[-1]])
    path.reverse()
    return path


def main():
    parser = argparse.ArgumentParser(description="Run heap-based Dijkstra on a graph file.")
    parser.add_argument("graph", help="graph file (see README for the format)")
    parser.add_argument("source", type=int, help="source vertex")
    parser.add_argument("--target", type=int, help="only print the path to this vertex")
    args = parser.parse_args()

    adj = read_graph(args.graph)
    dist, pred = dijkstra_heap(adj, args.source)

    targets = [args.target] if args.target is not None else range(len(adj))
    print(f"{'vertex':>6}  {'distance':>10}  path")
    for v in targets:
        path = reconstruct_path(pred, args.source, v)
        path_text = " -> ".join(map(str, path)) if path else "unreachable"
        print(f"{v:>6}  {dist[v]:>10}  {path_text}")


if __name__ == "__main__":
    main()
