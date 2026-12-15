# CS-251 Semester Project — Group 2 — T3: Single-Source Shortest Paths

Algorithms: Dijkstra (binary heap), Dijkstra (array), Bellman–Ford.

| Member | Contribution |
|---|---|
| Rida Tayyab (coordinator) | Dijkstra (heap); experiment/timing framework; report coordination |
| Noor Fatima | Bellman–Ford; correctness test suite and cross-checking; graph generators |
| Syed Abdul Ahad | Dijkstra (array); campus-navigation case study |

## Setup

Python 3.11 was used. From the project root:

```bash
python3.11 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Graph file format

Directed, weighted. Vertices are `0 … n−1`. Lines after `#` are comments.

```
n m
u v w      # one line per directed edge u -> v with weight w
```

An undirected road is written as two directed edges. In memory, graphs are adjacency lists:
`adj[u] = [(v, w), ...]` (see `src/graph_io.py`).

## Algorithm interface

Each algorithm lives in its own file `src/<name>.py` and exposes one function with the same name:

| File | Function |
|---|---|
| `src/dijkstra_heap.py` | `dijkstra_heap(adj, source)` |
| `src/dijkstra_array.py` | `dijkstra_array(adj, source)` |
| `src/bellman_ford.py` | `bellman_ford(adj, source)` |

Each returns a result object:

- `result.dist[v]`: shortest distance from `source` to `v`, or `math.inf` if `v` is unreachable.
- `result.pred[v]`: the vertex before `v` on a shortest path, or `None` for the source and unreachable vertices.
- `result.path_to(v)`: the vertices from `source` to `v`, or `None` if `v` is unreachable.

The Dijkstra results can also be unpacked as `dist, pred = ...`.

Dijkstra raises `ValueError` when it relaxes a negative-weight edge (edges it never reaches are not checked).
Bellman–Ford reports a reachable negative cycle in `result.negative_cycle`; `dist` and `pred` are then not valid.
Algorithms must not modify `adj`, because the timing harness reuses the same graph for every run and algorithm.

## Running

From the project root, with the virtual environment active:

```bash
python -m pytest                                        # all tests, including the cross-check
python src/dijkstra_heap.py tests/graphs/small.txt 0    # shortest paths from vertex 0
python src/run_algorithm.py --algorithm dijkstra_heap --input tests/graphs/small.txt
python src/experiment.py --quick                        # short timing run -> data/results.csv
python src/experiment.py                                # full timing run  -> data/results.csv
python src/plot_results.py                              # figures from data/results.csv -> results/
```

`run_algorithm.py` runs one algorithm on one graph file and reports its median time and peak memory.

`experiment.py` times every algorithm on the same random graphs from `src/generators.py` and records the
median of 7 runs. Options: `--repeats`, `--seed`, `--algorithms`, `--out`. An algorithm whose file is not
present is skipped, and Bellman–Ford is skipped on graphs where `V * E` exceeds `WORK_LIMIT`.
Bellman–Ford is timed twice: `bellman_ford` stops as soon as a pass changes nothing (usually after a few
passes on random graphs), and `bellman_ford_full` always does all V−1 passes, which shows the O(V·E) bound.
The graph sizes in `FULL` are placeholders until confirmed against the project brief.

To add an algorithm to the cross-check, list it in `NONNEGATIVE_ALGORITHMS` in `tests/test_cross_check.py`.

## Layout

```
src/        source code
tests/      correctness tests and test graphs
data/       raw experiment results
results/    tables and figures
report/     final PDF report
```
