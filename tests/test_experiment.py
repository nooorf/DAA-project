import csv

from dijkstra_heap import dijkstra_heap
from experiment import CSV_COLUMNS, load_algorithms, run_experiments, time_algorithm, write_csv

TINY = {"sparse": [10, 20], "dense": [10], "sweep_n": 10, "densities": [0.3]}


def test_load_algorithms_skips_missing_modules():
    algorithms = load_algorithms(["dijkstra_heap", "no_such_algorithm"])
    assert list(algorithms) == ["dijkstra_heap"]
    assert algorithms["dijkstra_heap"].func is dijkstra_heap


def test_bellman_ford_full_variant_always_runs_all_passes():
    algorithms = load_algorithms(["bellman_ford", "bellman_ford_full"])
    adj = [[(1, 1)], [(2, 1)], []]  # settles after one pass, so early exit stops at pass 2
    assert algorithms["bellman_ford"](adj, 0).passes == 2
    assert algorithms["bellman_ford_full"](adj, 0).passes == 2  # n - 1 = 2 passes, no early stop
    adj = [[(i + 1, 1)] for i in range(9)] + [[]]
    assert algorithms["bellman_ford"](adj, 0).passes == 2
    assert algorithms["bellman_ford_full"](adj, 0).passes == 9


def test_time_algorithm_returns_one_time_per_repeat():
    calls = []
    times = time_algorithm(lambda adj, s: calls.append(s), [[]], 0, repeats=3)
    assert len(times) == 3 and all(t >= 0 for t in times)
    assert len(calls) == 4  # one warm-up run plus three timed runs


def test_run_experiments_and_write_csv(tmp_path):
    rows = run_experiments({"dijkstra_heap": dijkstra_heap}, TINY, repeats=2, base_seed=0)
    assert [(r["kind"], r["n"], r["m"]) for r in rows] == [
        ("sparse", 10, 40), ("sparse", 20, 80), ("dense", 10, 45), ("sweep", 10, 27)]
    assert all(r["min_s"] <= r["median_s"] <= r["max_s"] for r in rows)

    out = tmp_path / "results.csv"
    write_csv(rows, out)
    with open(out) as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == CSV_COLUMNS
        assert len(list(reader)) == 4


def test_same_seed_gives_same_graphs():
    first = run_experiments({"dijkstra_heap": dijkstra_heap}, TINY, repeats=1, base_seed=5)
    second = run_experiments({"dijkstra_heap": dijkstra_heap}, TINY, repeats=1, base_seed=5)
    assert [(r["seed"], r["m"]) for r in first] == [(r["seed"], r["m"]) for r in second]
