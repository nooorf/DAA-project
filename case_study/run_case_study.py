"""
Campus-navigation case study: shortest walking routes on the NUST H-12 campus,
computed with the array-based Dijkstra in src/dijkstra_array.py.

    python case_study/run_case_study.py                       # from Gate 1
    python case_study/run_case_study.py --source SEECS
    python case_study/run_case_study.py --directions Library  # turn-by-turn to one place

Prints the routes to the key destinations, turn-by-turn directions for one of
them, and the validation table (data/validation.csv), and saves the routes to
results/campus_routes.csv for the report.
"""

import argparse
import csv
import time

from campus import DATA, RESULTS, WALKING_SPEED_MPS, Campus, minutes

KEY_DESTINATIONS = [
    "SEECS", "Library", "Main Office", "Medical Center", "C1", "Sports Complex",
    "Rumi", "Fatima", "Masjid-e-Rehmat", "NBS", "SMME", "Gate 2",
]


def print_routes(campus, source, result, destinations):
    print(f"\nShortest walking routes from {source['name']} "
          f"(walking time at {WALKING_SPEED_MPS} m/s, about 5 km/h):\n")
    print(f"  {'destination':<34}{'walk':>8}{'time':>9}{'straight':>11}{'detour':>8}{'edges':>7}")
    rows = []
    for place in destinations:
        v = place["vertex"]
        d = result.dist[v]
        path = result.path_to(v)
        straight = campus.straight_line_m(source["vertex"], v)
        detour = d / straight if straight else 1.0
        print(f"  {place['name']:<34}{d:>6} m{minutes(d):>6.1f} min{straight:>9.0f} m{detour:>7.2f}x"
              f"{len(path) - 1:>7}")
        rows.append({"from": source["name"], "to": place["name"], "distance_m": d,
                     "walk_min": round(minutes(d), 1), "straight_m": round(straight),
                     "detour": round(detour, 2), "edges": len(path) - 1,
                     "path": " ".join(map(str, path))})
    return rows


def print_directions(campus, result, target):
    path = result.path_to(target["vertex"])
    d = result.dist[target["vertex"]]
    print(f"\nTurn-by-turn: {campus.place_at[path[0]]['name']} -> {target['name']} "
          f"({d} m, about {minutes(d):.0f} min)\n")
    for i, (text, meters) in enumerate(campus.directions(path), 1):
        print(f"  {i:>2}. {text}" + (f"  ({meters} m)" if meters else ""))


def print_validation():
    path = DATA / "validation.csv"
    if not path.exists():
        print("\n(no validation table yet: run case_study/validate_routes.py)")
        return
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    print(f"\nValidation against the OSRM walking router (independent search on the same map, "
          f"checked {rows[0]['checked']}):\n")
    print(f"  {'route':<30}{'ours':>8}{'OSRM':>8}{'diff':>8}{'straight':>10}{'measured':>10}")
    for r in rows:
        manual = f"{r['manual_m']} m" if r["manual_m"] else "-"
        print(f"  {r['from'] + ' -> ' + r['to']:<30}{r['ours_m']:>6} m{r['osrm_m']:>6} m"
              f"{float(r['difference_pct']):>+7.1f}%{r['straight_m']:>8} m{manual:>10}")
    worst = max(abs(float(r["difference_pct"])) for r in rows)
    print(f"\n  all {len(rows)} routes agree within {worst:.1f}%")


def main():
    parser = argparse.ArgumentParser(description="Campus-navigation case study.")
    parser.add_argument("--source", default="Gate 1", help="landmark to start from (default: Gate 1)")
    parser.add_argument("--to", nargs="+", help="destinations (default: the key destinations)")
    parser.add_argument("--directions", help="destination for turn-by-turn directions "
                                             "(default: the first destination)")
    args = parser.parse_args()

    campus = Campus()
    source = campus.find(args.source)
    destinations = [campus.find(name) for name in (args.to or KEY_DESTINATIONS)]
    destinations = [p for p in destinations if p["vertex"] != source["vertex"]]

    start = time.perf_counter()
    result = campus.shortest_paths(source["vertex"])
    elapsed_ms = (time.perf_counter() - start) * 1000

    print(f"NUST H-12 campus graph: {campus.n} vertices ({len(campus.places)} landmarks), "
          f"{campus.m} directed edges")
    print(f"Array Dijkstra from {source['name']}: {len(result.order)} vertices finalized, "
          f"{result.scans:,} array entries scanned (= V^2 = {campus.n ** 2:,}), "
          f"{result.relaxations} relaxations, {elapsed_ms:.1f} ms")

    rows = print_routes(campus, source, result, destinations)
    target = campus.find(args.directions) if args.directions else destinations[0]
    print_directions(campus, result, target)
    print_validation()

    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / "campus_routes.csv"
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nsaved {out.relative_to(RESULTS.parent)}")


if __name__ == "__main__":
    main()
