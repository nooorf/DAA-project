# Dijkstra, array version

Owner: Syed Abdul Ahad. Code: [`src/dijkstra_array.py`](../src/dijkstra_array.py). Tests: [`tests/test_dijkstra_array.py`](../tests/test_dijkstra_array.py).

This is Dijkstra's single-source shortest-path algorithm with no priority queue. The tentative distances are kept in a plain list. Each round scans that whole list for the unfinalized vertex with the smallest distance.

## Interface

```python
from dijkstra_array import dijkstra_array

result = dijkstra_array(adj, source)        # adj[u] = [(v, w), ...], as read by graph_io.read_graph
result.dist[v]        # shortest distance source -> v, float("inf") if unreachable
result.pred[v]        # vertex before v on that path, None for the source and unreachable vertices
result.path_to(v)     # [source, ..., v], or None if v is unreachable
dist, pred = result   # also unpacks as a (dist, pred) pair
```

The function follows the shared shape: graph plus source in, distances plus predecessors out. The return value is a `DijkstraResult` object, so the following all work:

- Noor's runner and cross-check, which read `.dist`, `.pred` and `.path_to()`.
- Code that expects a `(dist, pred)` tuple: the object unpacks as one, and `result[0]` and `result[1]` also work.

It carries three extras for the experiments:

| Field | Meaning |
|---|---|
| `order` | Vertices in the order they were finalized |
| `scans` | Array entries read while searching for the minimum: exactly V² when every vertex is reachable |
| `relaxations` | Edge relaxations that lowered some `dist[v]` |

Two keyword options:

- `allow_negative=False`: a negative edge raises `ValueError` when the algorithm reaches it. With `True`, the textbook algorithm runs anyway. That exists only to show the wrong answer it then gives.
- `record_steps=False`: with `True`, `result.steps` lists `(u, [vertices u lowered])` for every round. The campus navigator replays these rounds.

## How it works

1. **Set up.** `dist` is ∞ everywhere except `dist[source] = 0`. `done` is all `False`. `pred` is all `None`.
2. **Repeat at most V times:**
   1. *Scan.* Read every entry of `dist` and pick the unfinalized vertex `u` with the smallest value. If none is left, or the smallest is ∞, stop: the remaining vertices are unreachable.
   2. *Finalize.* Set `done[u] = True`; `dist[u]` can no longer change.
   3. *Relax.* For each edge `u → v` of weight `w`, if `v` is not done and `dist[u] + w < dist[v]`, set `dist[v] = dist[u] + w` and `pred[v] = u`.

**Why it is correct.** This is the standard greedy argument. When `u` is picked, every other unfinalized vertex has a tentative distance ≥ `dist[u]`. With nonnegative weights, no path that leaves the finalized set later can come back cheaper. A negative edge breaks exactly this step, which is why the function rejects one.

## Cost

| | Array (this file) | Binary heap |
|---|---|---|
| Find the minimum | O(V) scan, V times: **O(V²)** | O(log V) pop |
| Relax the edges | O(1) each, at most E: **O(E)** | O(log V) push each |
| Total time | **O(V² + E) = O(V²)** | O((V + E) log V) |
| Extra space | O(V) | O(V + E) |

The array version wins on **dense** graphs (E close to V²), because each relaxation is O(1). It loses on **sparse** graphs, because the V² scans dominate.

The campus graph shows the sparse case: V = 864 and E = 2,420, about 2.8 edges per vertex. There the array version reads 746,496 entries and takes about 17 ms. Bellman–Ford with early exit finishes in about 5 ms after 46 passes on the same graph. (Both timed with `src/run_algorithm.py`, median of 7 runs.)

## Ties are deterministic

There are two rules, and both use a strict `<`:

1. **Scan rule.** Among equal smallest distances, the scan keeps the first one it meets, which is the lowest vertex number.
2. **Relax rule.** A vertex is updated only by a *strictly* shorter distance, so it keeps the first shortest path that reached it.

The same graph therefore gives the same paths every run, whatever order its edges are listed in. A test shuffles the edge lists and checks this.

## Running it

```bash
python src/dijkstra_array.py tests/graphs/dijkstra_array_baseline.txt 0
python src/dijkstra_array.py tests/graphs/dijkstra_array_baseline.txt 0 --target 6
python src/run_algorithm.py --algorithm dijkstra_array --input case_study/data/campus.txt --source 0
```

## Self-tests

The three test graphs written for this algorithm each contain the full hand computation, round by round, in their comment header.

| Plan check | Graph | Expected (from vertex 0) |
|---|---|---|
| Small nonnegative graph, checked by hand | [`dijkstra_array_baseline.txt`](../tests/graphs/dijkstra_array_baseline.txt), 7 vertices, 12 edges | dist `[0, 3, 2, 8, 10, 12, 13]`, finalize order `0 2 1 3 4 5 6` |
| Equal-weight ties give consistent paths | [`dijkstra_array_ties.txt`](../tests/graphs/dijkstra_array_ties.txt), 6 vertices, 8 edges | dist `[0, 2, 2, 5, 4, 6]`, pred `[–, 0, 0, 1, 2, 4]`; the same for any edge order |
| Disconnected graph reports ∞, no crash | [`dijkstra_array_disconnected.txt`](../tests/graphs/dijkstra_array_disconnected.txt), 7 vertices, 6 edges | dist `[0, 5, 6, 8, ∞, ∞, ∞]` |
| One campus route checked by hand or map | Campus graph | Gate 1 → SEECS = 1,487 m. The 33 edges add up to it, and OSRM gives 1,534 m (−3.1%). See [`tests/test_campus_case_study.py`](../tests/test_campus_case_study.py) |

[`tests/test_dijkstra_array.py`](../tests/test_dijkstra_array.py) also checks:

- The group's shared hand-checked graphs in `tests/graphs/`.
- That negative edges are rejected.
- That `allow_negative=True` reproduces Dijkstra's wrong answer on `11_dijkstra_counterexample.txt`: `[0, 2, 3, 3]` where Bellman–Ford gives `[0, 1, 3, 2]`.
- That an invalid source is rejected.
- That the input graph is not modified.
- That `scans == V²`.
- 80 random graphs against both networkx and Bellman–Ford: distances, path weights, and finalization in nondecreasing order.

```bash
python -m pytest tests/test_dijkstra_array.py tests/test_campus_case_study.py -q
```
