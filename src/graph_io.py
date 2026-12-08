def parse_weight(text):
    try:
        return int(text)
    except ValueError:
        return float(text)


def read_graph(path):
    with open(path) as f:
        lines = [line.split("#", 1)[0].strip() for line in f]
    lines = [line for line in lines if line]

    if not lines:
        raise ValueError(f"{path}: file is empty")

    n, m = map(int, lines[0].split())
    edge_lines = lines[1:]
    if len(edge_lines) != m:
        raise ValueError(f"{path}: header says {m} edges but found {len(edge_lines)}")

    adj = [[] for _ in range(n)]
    for line in edge_lines:
        u_text, v_text, w_text = line.split()
        u, v = int(u_text), int(v_text)
        if not (0 <= u < n and 0 <= v < n):
            raise ValueError(f"{path}: edge '{line}' uses a vertex outside 0..{n - 1}")
        adj[u].append((v, parse_weight(w_text)))
    return adj


def write_graph(path, adj, comment=None):
    n = len(adj)
    m = sum(len(neighbours) for neighbours in adj)
    with open(path, "w") as f:
        if comment:
            for line in comment.splitlines():
                f.write(f"# {line}\n")
        f.write(f"{n} {m}\n")
        for u in range(n):
            for v, w in adj[u]:
                f.write(f"{u} {v} {w}\n")


def count_edges(adj):
    return sum(len(neighbours) for neighbours in adj)
