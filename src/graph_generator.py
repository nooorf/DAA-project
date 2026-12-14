import random


def random_graph(n, m, seed, max_weight=100):
    """Random directed graph with exactly m distinct edges and integer weights 1..max_weight.

    No self-loops or parallel edges. Edges along a random path starting at vertex 0
    are always included, so every vertex is reachable from 0 and every algorithm
    does a full amount of work. The same (n, m, seed) always gives the same graph.
    """
    if n < 1:
        raise ValueError("need at least one vertex")
    if not n - 1 <= m <= n * (n - 1):
        raise ValueError(f"m must be between {n - 1} and {n * (n - 1)} for n = {n}, got {m}")

    rng = random.Random(seed)
    edges = []
    seen = set()

    def add(u, v):
        if u != v and (u, v) not in seen:
            seen.add((u, v))
            edges.append((u, v))

    order = list(range(1, n))
    rng.shuffle(order)
    path = [0] + order
    for u, v in zip(path, path[1:]):
        add(u, v)

    if m <= n * (n - 1) // 2:
        # Sparse enough that rejection sampling rarely hits an existing edge.
        while len(edges) < m:
            add(rng.randrange(n), rng.randrange(n))
    else:
        # Dense: choose the remaining edges from the list of all unused pairs.
        unused = [(u, v) for u in range(n) for v in range(n) if u != v and (u, v) not in seen]
        for u, v in rng.sample(unused, m - len(edges)):
            add(u, v)

    adj = [[] for _ in range(n)]
    for u, v in edges:
        adj[u].append((v, rng.randint(1, max_weight)))
    return adj


def sparse_graph(n, seed, avg_out_degree=4, max_weight=100):
    """m = avg_out_degree * n edges (capped at the maximum possible)."""
    m = min(avg_out_degree * n, n * (n - 1))
    return random_graph(n, max(m, n - 1), seed, max_weight)


def dense_graph(n, seed, density=0.5, max_weight=100):
    """m = density * n * (n - 1) edges, i.e. a fraction of all possible directed edges."""
    m = round(density * n * (n - 1))
    return random_graph(n, max(m, n - 1), seed, max_weight)
