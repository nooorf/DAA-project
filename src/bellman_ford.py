"""
Bellman-Ford algorithm for finding the shortest paths from a single source.

Written by Noor Fatima.

If a reachable negative cycle is detected, the algorithm returns it as part
of the result instead of raising an exception. This allows the calling code
to identify the cycle responsible for the problem.

When a negative cycle is found, the distance and predecessor arrays should
not be treated as valid shortest paths, since shortest paths are undefined
for vertices affected by a reachable negative cycle.

Complexity: O(V * E) time and O(V) space for dist and pred (the flat edge list
built below adds O(E)). Each pass relaxes every edge once and there are at most
V - 1 passes, plus one extra pass to test for a negative cycle.

Correctness: by induction on k, after pass k every vertex whose shortest path
uses at most k edges has its final distance. Without a reachable negative cycle
a shortest path is simple, so it has at most V - 1 edges and V - 1 passes are
enough. If the extra pass can still relax an edge, a reachable negative cycle
exists: otherwise summing dist[v] <= dist[u] + w around any cycle would give a
total weight >= 0. Edges whose tail is unreachable (dist = infinity) are
skipped, so unreachable negative cycles are ignored.

Early exit (early_exit=True) stops after the first pass that changes nothing.
It does not change the worst case: a path whose edges are listed against the
path direction still needs V passes (see generators.bellman_ford_worst_case).
"""

from dataclasses import dataclass

INF = float("inf")


@dataclass
class BellmanFordResult:
    source: int
    dist: list
    pred: list
    negative_cycle: list | None
    passes: int
    relaxations: int

    @property
    def has_negative_cycle(self):
        return self.negative_cycle is not None

    def path_to(self, target):
        if self.has_negative_cycle:
            raise ValueError("shortest paths are undefined: graph has a negative cycle")
        if self.dist[target] == INF:
            return None
        path = [target]
        while path[-1] != self.source:
            path.append(self.pred[path[-1]])
        path.reverse()
        return path


def bellman_ford(adj, source, early_exit=True):
    n = len(adj)
    if not 0 <= source < n:
        raise ValueError(f"source {source} is not a vertex (graph has vertices 0..{n - 1})")

    edges = [(u, v, w) for u in range(n) for (v, w) in adj[u]]

    dist = [INF] * n
    pred = [None] * n
    dist[source] = 0

    passes = 0
    relaxations = 0
    converged = False  
    for _ in range(n - 1):
        passes += 1
        changed = False
        for u, v, w in edges:
            if dist[u] != INF and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w    
                pred[v] = u
                relaxations += 1
                changed = True
        if not changed:
            converged = True
            if early_exit:
                break

    negative_cycle = None
    if not converged:
        passes += 1
        last_relaxed = None
        for u, v, w in edges:
            if dist[u] != INF and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                pred[v] = u
                relaxations += 1
                last_relaxed = v
        if last_relaxed is not None:
            negative_cycle = _extract_cycle(pred, last_relaxed, n)

    return BellmanFordResult(source, dist, pred, negative_cycle, passes, relaxations)


def _extract_cycle(pred, start, n):
    x = start
    for _ in range(n):
        x = pred[x]

    cycle = [x]
    y = pred[x]
    while y != x:
        cycle.append(y)
        y = pred[y]
    cycle.reverse()   
    return cycle
