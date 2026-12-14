"""
Functions for generating random and specially designed graphs for testing
and experimentation.

Each generator accepts a seed so that running it with the same inputs
produces the same graph every time. This makes it easier to reproduce
results and compare experiments.

All generated graphs use the adjacency list format defined in graph_io.py.
"""

import random


def random_graph(n, m, seed, w_min=1, w_max=100, source=0):
    if not n - 1 <= m <= n * (n - 1):
        raise ValueError(f"m must be between {n - 1} and {n * (n - 1)} for n = {n}")
    rng = random.Random(seed)
    adj = [[] for _ in range(n)]
    used = set()

    def add_edge(u, v):
        adj[u].append((v, rng.randint(w_min, w_max)))
        used.add((u, v))

    order = [v for v in range(n) if v != source]
    rng.shuffle(order)
    in_tree = [source]
    for v in order:
        add_edge(rng.choice(in_tree), v)
        in_tree.append(v)

    while len(used) < m:
        u, v = rng.randrange(n), rng.randrange(n)
        if u != v and (u, v) not in used:
            add_edge(u, v)
    return adj


def add_negative_edges_without_cycle(adj, seed, spread=50):
    rng = random.Random(seed)
    n = len(adj)
    p = [rng.randint(0, spread) for _ in range(n)]
    return [[(v, w + p[u] - p[v]) for v, w in adj[u]] for u in range(n)]


def bellman_ford_worst_case(n):
    adj = [[] for _ in range(n)]
    for u in range(1, n):
        adj[u].append((u - 1, 1))
    return adj, n - 1


def bellman_ford_best_case(n):
    adj = [[] for _ in range(n)]
    for u in range(n - 1):
        adj[u].append((u + 1, 1))
    return adj, 0
