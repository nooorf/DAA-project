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

Every function returns `(dist, pred)`, two lists of length `n`:

- `dist[v]`: shortest distance from `source` to `v`, or `math.inf` if `v` is unreachable.
- `pred[v]`: the vertex before `v` on a shortest path, or `None` for the source and unreachable vertices.

Dijkstra raises `ValueError` when it relaxes a negative-weight edge (edges it never reaches are not checked).
Bellman–Ford reports a negative cycle by raising an exception (exact name to be agreed).
Algorithms must not modify `adj`: the harness reuses the same graph object for every run and every algorithm.
The experiment harness and cross-check find the algorithms by this naming rule, so a new file is picked up automatically.

## Running

```bash
python src/dijkstra_heap.py tests/graphs/small.txt 0        # shortest paths from vertex 0
python -m pytest                                             # all tests
python src/experiment.py --quick                             # timing run, small sizes -> data/results.csv
python src/experiment.py                                     # full timing run
python src/plot_results.py                                   # figures -> results/
python src/cross_check.py                                    # check all algorithms agree
```

The experiment sizes in `src/experiment.py` (`FULL`) are placeholders until confirmed against the project brief.
Bellman–Ford is skipped on graphs where `V * E` exceeds `WORK_LIMIT`.

## Layout

```
src/        source code
tests/      correctness tests and test graphs
data/       raw experiment results
results/    tables and figures
report/     final PDF report
```
