import argparse
import csv
import gc
import importlib
import statistics
import sys
import time
import zlib
from functools import partial
from pathlib import Path

from generators import random_graph
from graph_io import count_edges

# Agreed convention: src/<name>.py exposes a function <name>(adj, source).
# Only the running time is measured here, so the return value is not used.
ALGORITHM_NAMES = ["dijkstra_heap", "dijkstra_array", "bellman_ford", "bellman_ford_full"]

# Timed variants of an algorithm: name -> (module/function it comes from, keyword arguments).
# bellman_ford stops as soon as a pass changes nothing, which on random graphs is after a
# few passes. bellman_ford_full always does all V-1 passes, so it shows the O(V*E) bound.
VARIANTS = {"bellman_ford_full": ("bellman_ford", {"early_exit": False})}

# PLACEHOLDER sizes: replace with the sizes required by the project brief.
FULL = {
    "sparse": [100, 250, 500, 1000, 2000, 5000],    # m = 4n
    "dense": [100, 200, 400, 800, 1000],            # m = 0.5 n (n - 1)
    "sweep_n": 500,                                  # density sweep at fixed n
    "densities": [0.01, 0.02, 0.05, 0.1, 0.25, 0.5],
}
QUICK = {
    "sparse": [50, 100, 200],
    "dense": [50, 100],
    "sweep_n": 100,
    "densities": [0.05, 0.2, 0.5],
}

# Bellman-Ford is O(V * E), so in pure Python it is skipped on graphs where
# n * m exceeds this limit; otherwise a full run would take hours.
WORK_LIMIT = {"bellman_ford": 2e7, "bellman_ford_full": 2e7}

CSV_COLUMNS = ["algorithm", "kind", "n", "m", "density", "seed",
               "repeats", "median_s", "min_s", "max_s"]


def load_algorithms(names=ALGORITHM_NAMES):
    """Import each algorithm that exists in src/, skipping (with a note) any not written yet."""
    algorithms = {}
    for name in names:
        source, options = VARIANTS.get(name, (name, {}))
        try:
            module = importlib.import_module(source)
        except ModuleNotFoundError as error:
            if error.name != source:
                raise
            print(f"note: skipping {name} (src/{source}.py not found)", file=sys.stderr)
            continue
        algorithms[name] = partial(getattr(module, source), **options)
    return algorithms


def time_algorithm(algorithm, adj, source, repeats):
    """Run once to warm up, then time `repeats` runs. Returns the list of run times in seconds.

    The garbage collector is paused during timing so a collection does not land
    inside one run and distort it. Graph generation is never inside the timed region.
    """
    algorithm(adj, source)
    times = []
    gc_was_enabled = gc.isenabled()
    gc.disable()
    try:
        for _ in range(repeats):
            start = time.perf_counter()
            algorithm(adj, source)
            times.append(time.perf_counter() - start)
    finally:
        if gc_was_enabled:
            gc.enable()
    return times


def graph_cases(sizes, base_seed):
    """Yield (kind, seed, adj) for every graph in the experiment.

    Each graph is built once and then given to every algorithm, so all algorithms
    are timed on identical inputs. Seeds depend only on the case, not on order.
    Every vertex is reachable from vertex 0.
    """
    def build(kind, label, n, m):
        seed = base_seed + zlib.crc32(label.encode())
        m = max(n - 1, min(m, n * (n - 1)))
        return kind, seed, random_graph(n, m, seed)

    for n in sizes["sparse"]:
        yield build("sparse", f"sparse-{n}", n, 4 * n)
    for n in sizes["dense"]:
        yield build("dense", f"dense-{n}", n, round(0.5 * n * (n - 1)))
    n = sizes["sweep_n"]
    for p in sizes["densities"]:
        yield build("sweep", f"sweep-{n}-{p}", n, round(p * n * (n - 1)))


def run_experiments(algorithms, sizes, repeats, base_seed, source=0):
    rows = []
    for kind, seed, adj in graph_cases(sizes, base_seed):
        n, m = len(adj), count_edges(adj)
        for name, algorithm in algorithms.items():
            if n * m > WORK_LIMIT.get(name, float("inf")):
                print(f"  skip {name:15} {kind:6} n={n:<5} m={m:<7} (over work limit)")
                continue
            times = time_algorithm(algorithm, adj, source, repeats)
            row = {
                "algorithm": name, "kind": kind, "n": n, "m": m,
                "density": round(m / (n * (n - 1)), 6) if n > 1 else 0,
                "seed": seed, "repeats": repeats,
                "median_s": statistics.median(times),
                "min_s": min(times), "max_s": max(times),
            }
            rows.append(row)
            print(f"  {name:15} {kind:6} n={n:<5} m={m:<7} median={row['median_s']:.6f}s")
    return rows


def write_csv(rows, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Time the SSSP algorithms on random graphs.")
    parser.add_argument("--quick", action="store_true", help="small sizes, for a fast check")
    parser.add_argument("--repeats", type=int, default=7, help="timed runs per graph (median is reported)")
    parser.add_argument("--seed", type=int, default=0, help="base seed for graph generation")
    parser.add_argument("--algorithms", nargs="+", default=ALGORITHM_NAMES,
                        help="subset of algorithms to run")
    parser.add_argument("--out", default="data/results.csv", help="CSV file to write")
    args = parser.parse_args()

    algorithms = load_algorithms(args.algorithms)
    if not algorithms:
        sys.exit("no algorithms available to run")
    rows = run_experiments(algorithms, QUICK if args.quick else FULL, args.repeats, args.seed)
    write_csv(rows, args.out)
    print(f"wrote {len(rows)} rows to {args.out}")


if __name__ == "__main__":
    main()
