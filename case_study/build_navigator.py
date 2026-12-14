"""
Build the interactive campus navigator: results/campus_navigator.html.

The page is a single self-contained file (no internet needed, opens with a
double click).  Everything it shows comes from the Python implementation:
this script runs dijkstra_array from every landmark with record_steps=True and
embeds the results, so the in-browser animation is a replay of the rounds the
Python code actually performed, not a re-implementation in JavaScript.

    python case_study/build_navigator.py
"""

import csv
import json
import statistics
import time
from datetime import date

from campus import DATA, HERE, INF, RESULTS, SHORT_LEG_M, WALKING_SPEED_MPS, Campus

TEMPLATE = HERE / "navigator" / "template.html"
OUT_FILE = RESULTS / "campus_navigator.html"
KIND_CODES = {"road": 0, "footpath": 1, "access": 2}
FEATURED = ("Gate 1", "SEECS")       # route shown when the page opens


def timed_run(campus, source, repeats=5):
    """Run once with steps recorded (for the replay) and time plain runs separately."""
    result = campus.shortest_paths(source, record_steps=True)
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        campus.shortest_paths(source)
        times.append(time.perf_counter() - start)
    return result, statistics.median(times) * 1000


def encode_run(result, ms):
    return {
        "dist": [-1 if d == INF else d for d in result.dist],
        "pred": [-1 if p is None else p for p in result.pred],
        "order": result.order,
        "low": [v for _, lowered in result.steps for v in lowered],
        "lowN": [len(lowered) for _, lowered in result.steps],
        "scans": result.scans,
        "relax": result.relaxations,
        "ms": round(ms, 2),
    }


def main():
    campus = Campus()
    geo = campus.geometry

    runs = {}
    for place in campus.places:
        result, ms = timed_run(campus, place["vertex"])
        runs[str(place["vertex"])] = encode_run(result, ms)
    print(f"ran array Dijkstra from all {len(runs)} landmarks "
          f"(median {statistics.median(r['ms'] for r in runs.values()):.1f} ms per run)")

    validation = []
    if (DATA / "validation.csv").exists():
        with open(DATA / "validation.csv", newline="") as f:
            validation = list(csv.DictReader(f))

    data = {
        "meta": {
            "downloaded": geo["meta"]["downloaded"], "license": geo["meta"]["license"],
            "vertices": campus.n, "edges": campus.m, "paths": len(geo["edges"]),
            "landmarks": len(campus.places), "walkingSpeed": WALKING_SPEED_MPS,
            "shortLegM": SHORT_LEG_M, "built": date.today().isoformat(),
        },
        "pts": [c for p in geo["vertices"] for c in p],
        "names": geo["names"],
        "edges": [[u, v, w, name, KIND_CODES[kind], shape] for u, v, w, name, kind, shape in geo["edges"]],
        "places": [{"v": p["vertex"], "name": p["name"], "short": p["short"], "kind": p["kind"],
                    "c": next(l["centre"] for l in geo["landmarks"] if l["vertex"] == p["vertex"])}
                   for p in campus.places],
        "areas": {k: geo[k] for k in ("boundary", "buildings", "water", "green")},
        "runs": runs,
        "validation": validation,
        "featured": [campus.find(name)["vertex"] for name in FEATURED],
    }
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("__CAMPUS_DATA__", payload)
    RESULTS.mkdir(exist_ok=True)
    OUT_FILE.write_text(html, encoding="utf-8")
    print(f"wrote {OUT_FILE.relative_to(RESULTS.parent)} ({OUT_FILE.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
