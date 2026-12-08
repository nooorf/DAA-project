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

## Layout

```
src/        source code
tests/      correctness tests and test graphs
data/       raw experiment results
results/    tables and figures
report/     final PDF report
```
