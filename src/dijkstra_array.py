"""
Dijkstra's single-source shortest paths, array version (no priority queue).

Written by Syed Abdul Ahad.

The tentative distances live in a plain list.  Each round scans that whole list
for the unfinalized vertex with the smallest distance, finalizes it, and relaxes
its outgoing edges.  There are at most V rounds and each scan reads V entries,
so the scans cost O(V^2); every edge is relaxed at most once, O(E).  In total
O(V^2 + E) = O(V^2) time and O(V) extra space.

The binary-heap version costs O((V + E) log V) instead, so this array version is
the better choice on dense graphs (E close to V^2) and the worse one on sparse
graphs.  The counters in the result (scans, relaxations) let the experiments
show that cost directly, independent of machine speed.

Edge weights must be nonnegative.  A negative weight raises ValueError when the
algorithm relaxes that edge (edges it never reaches are not checked), unless
allow_negative=True, which runs the textbook algorithm anyway so the group can
demonstrate the wrong answer it then gives
(tests/graphs/11_dijkstra_counterexample.txt).
"""

import argparse
from dataclasses import dataclass

from graph_io import read_graph

INF = float("inf")


@dataclass
class DijkstraResult:
    source: int
    dist: list          # dist[v]: shortest distance source -> v, INF if unreachable
    pred: list          # pred[v]: vertex before v on that path, None for source/unreachable
    order: list         # vertices in the order they were finalized
    scans: int          # array entries read while searching for the minimum
    relaxations: int    # edge relaxations that lowered some dist[v]
    steps: list | None = None   # per round: (u, [v whose dist u lowered]), if recorded

    # Rida's harness expects a (dist, pred) pair and Noor's runner and tests
    # expect .dist / .pred / .path_to().  These two methods make the result work
    # as both:  dist, pred = dijkstra_array(adj, s)   and   result.dist.
    def __iter__(self):
        return iter((self.dist, self.pred))

    def __getitem__(self, index):
        return (self.dist, self.pred)[index]

    def path_to(self, target):
        """Vertices on the shortest path source -> target, or None if unreachable."""
        if self.dist[target] == INF:
            return None
        path = [target]
        while path[-1] != self.source:
            path.append(self.pred[path[-1]])
        path.reverse()
        return path


def dijkstra_array(adj, source, *, allow_negative=False, record_steps=False):
    """Shortest distances from `source` in the graph adj[u] = [(v, w), ...].

    Ties are broken deterministically: the scan keeps the lowest-numbered vertex
    among equal minimum distances, and a relaxation needs a strictly smaller
    distance, so each vertex keeps the first shortest path found to it.  The
    result therefore does not depend on the order edges are listed in.

    `adj` is never modified.
    """
    n = len(adj)
    if not 0 <= source < n:
        raise ValueError(f"source {source} is not a vertex (graph has vertices 0..{n - 1})")

    dist = [INF] * n
    pred = [None] * n
    done = [False] * n          # done[v] is True once dist[v] is final
    dist[source] = 0

    order = []
    steps = [] if record_steps else None
    scans = 0
    relaxations = 0

    for _ in range(n):
        # 1. Scan the whole array for the unfinalized vertex with the smallest
        #    distance.  Strict < keeps the first one found on a tie.
        u = None
        best = INF
        for v in range(n):
            if not done[v] and dist[v] < best:
                best = dist[v]
                u = v
        scans += n
        if u is None:
            break               # everything left is unreachable (distance INF)

        # 2. best is now the true shortest distance to u.
        done[u] = True
        order.append(u)

        # 3. Relax u's outgoing edges.  The `not done[v]` test only matters when
        #    negative weights are allowed: finalized distances never change.
        lowered = [] if record_steps else None
        for v, w in adj[u]:
            if w < 0 and not allow_negative:
                raise ValueError(f"negative edge weight {w} on edge {u} -> {v}")
            if not done[v] and best + w < dist[v]:
                dist[v] = best + w
                pred[v] = u
                relaxations += 1
                if lowered is not None:
                    lowered.append(v)
        if steps is not None:
            steps.append((u, lowered))

    return DijkstraResult(source, dist, pred, order, scans, relaxations, steps)


def format_dist(d):
    return "inf" if d == INF else str(d)


def main():
    parser = argparse.ArgumentParser(description="Run array-based Dijkstra on a graph file.")
    parser.add_argument("graph", help="graph file (format: see README / src/graph_io.py)")
    parser.add_argument("source", type=int, help="source vertex")
    parser.add_argument("--target", type=int, help="only print the path to this vertex")
    parser.add_argument("--allow-negative", action="store_true",
                        help="run even with negative weights (answers may be WRONG)")
    args = parser.parse_args()

    adj = read_graph(args.graph)
    result = dijkstra_array(adj, args.source, allow_negative=args.allow_negative)

    n = len(adj)
    print(f"Source {args.source}: {len(result.order)} of {n} vertices reachable, "
          f"{result.scans} array entries scanned, {result.relaxations} relaxations")
    if args.allow_negative:
        print("warning: negative weights allowed, Dijkstra's answer may be wrong")

    targets = [args.target] if args.target is not None else range(n)
    print(f"\n{'vertex':>6}  {'distance':>10}  path")
    for v in targets:
        path = result.path_to(v)
        path_text = " -> ".join(map(str, path)) if path else "unreachable"
        print(f"{v:>6}  {format_dist(result.dist[v]):>10}  {path_text}")


if __name__ == "__main__":
    main()
