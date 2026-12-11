import argparse
import math
import sys
from pathlib import Path

from experiment import ALGORITHM_NAMES, load_algorithms
from graph_generator import dense_graph, random_graph, sparse_graph
from graph_io import read_graph

TEST_GRAPHS = Path(__file__).resolve().parent.parent / "tests" / "graphs"


def same_distances(a, b):
    """True if two distance lists agree (inf == inf, floats compared with a tolerance)."""
    return len(a) == len(b) and all(
        x == y or (math.isfinite(x) and math.isfinite(y) and math.isclose(x, y, rel_tol=1e-9, abs_tol=1e-9))
        for x, y in zip(a, b)
    )


def check_graph(algorithms, adj, source):
    """Run every algorithm from `source`; return a list of names whose distances differ from the first."""
    results = {name: algorithm(adj, source)[0] for name, algorithm in algorithms.items()}
    reference_name, reference = next(iter(results.items()))
    return [name for name, dist in results.items()
            if not same_distances(dist, reference)], reference_name


def cases(count, seed):
    """Hand-checked test graphs first, then seeded random graphs of several shapes."""
    for path in sorted(TEST_GRAPHS.glob("*.txt")):
        yield path.name, read_graph(path)
    for i in range(count):
        yield f"random n=30 m=60 seed={seed + i}", random_graph(30, 60, seed + i)  # other sources reach only part of it
        yield f"sparse n=200 seed={seed + i}", sparse_graph(200, seed + i)
        yield f"dense n=60 seed={seed + i}", dense_graph(60, seed + i, density=0.4)


def main():
    parser = argparse.ArgumentParser(description="Check that all SSSP algorithms agree on distances.")
    parser.add_argument("--graphs", type=int, default=10, help="random graphs of each shape")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    algorithms = load_algorithms(ALGORITHM_NAMES)
    if len(algorithms) < 2:
        print(f"only {list(algorithms)} available: need at least two algorithms to cross-check")
        return

    checked = failed = 0
    for label, adj in cases(args.graphs, args.seed):
        for source in {0, len(adj) // 2, len(adj) - 1}:
            mismatched, reference = check_graph(algorithms, adj, source)
            checked += 1
            if mismatched:
                failed += 1
                print(f"MISMATCH on {label}, source {source}: {mismatched} differ from {reference}")
    print(f"{checked - failed}/{checked} checks agree across {list(algorithms)}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
