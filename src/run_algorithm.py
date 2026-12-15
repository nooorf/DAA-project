import argparse
import statistics
import sys
import time
import tracemalloc

from bellman_ford import bellman_ford
from dijkstra_array import dijkstra_array
from graph_io import count_edges, read_graph
from dijkstra_heap import dijkstra_heap

# Each algorithm takes (adj, source) and returns an object with .dist and .pred
# To add an algorithm, import it above and list it here.
ALGORITHMS = {
    "dijkstra_heap": dijkstra_heap,
    "bellman_ford": bellman_ford,
    "dijkstra_array": dijkstra_array,
}

SHOW_DETAILS_UP_TO = 30   


def time_algorithm(func, adj, source, repeats):
    """Median wall-clock time in seconds over `repeats` runs.

    time.perf_counter is a high-resolution monotonic timer.  Only the
    algorithm call is timed: reading the file happens before this.
    """
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        result = func(adj, source)
        times.append(time.perf_counter() - start)
    return result, statistics.median(times)


def peak_memory(func, adj, source):
    """Peak extra memory (bytes) allocated during one run.

    Measured in a separate run, because tracemalloc slows Python down and
    would distort the timing.
    """
    tracemalloc.start()
    func(adj, source)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak


def format_dist(d):
    return "inf" if d == float("inf") else str(d)


def main():
    parser = argparse.ArgumentParser(description="Run a single-source shortest-path algorithm on a graph file.")
    parser.add_argument("--algorithm", required=True, choices=sorted(ALGORITHMS))
    parser.add_argument("--input", required=True, help="graph file (format: see src/graph_io.py)")
    parser.add_argument("--source", type=int, default=0, help="source vertex (default 0)")
    parser.add_argument("--repeats", type=int, default=5, help="timed runs; the median is reported (default 5)")
    parser.add_argument("--no-early-exit", action="store_true",
                        help="bellman_ford only: always do all n-1 passes")
    args = parser.parse_args()

    func = ALGORITHMS[args.algorithm]
    if args.algorithm == "bellman_ford" and args.no_early_exit:
        def func(adj, source):
            return bellman_ford(adj, source, early_exit=False)

    adj = read_graph(args.input)
    try:
        result, median_time = time_algorithm(func, adj, args.source, args.repeats)
    except ValueError as error:
        # e.g. Dijkstra meeting a negative edge, or a source outside the graph
        sys.exit(f"error: {args.algorithm} cannot run on {args.input}: {error}")
    peak = peak_memory(func, adj, args.source)

    n = len(adj)
    print(f"Algorithm      : {args.algorithm}")
    print(f"Input          : {args.input}")
    print(f"Vertices (V)   : {n}")
    print(f"Edges (E)      : {count_edges(adj)}")
    print(f"Source         : {args.source}")

    cycle = getattr(result, "negative_cycle", None)
    if cycle is not None:
        print(f"Negative cycle : YES -> {' -> '.join(map(str, cycle + cycle[:1]))}")
        print("                 (shortest paths are undefined)")
    else:
        reachable = sum(1 for d in result.dist if d != float("inf"))
        print("Negative cycle : none")
        print(f"Reachable      : {reachable} of {n} vertices")

    if hasattr(result, "passes"):
        print(f"Passes         : {result.passes}")
        print(f"Relaxations    : {result.relaxations}")
    print(f"Median time    : {median_time * 1000:.4f} ms (over {args.repeats} runs)")
    print(f"Peak memory    : {peak / 1024:.1f} KiB")

    if cycle is None and n <= SHOW_DETAILS_UP_TO:
        print("\nvertex  dist  path")
        for v in range(n):
            path = result.path_to(v) if hasattr(result, "path_to") else None
            path_text = " -> ".join(map(str, path)) if path else "unreachable"
            print(f"{v:>6}  {format_dist(result.dist[v]):>4}  {path_text}")


if __name__ == "__main__":
    main()
