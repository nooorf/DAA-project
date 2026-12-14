"""
Check computed campus routes against an independent map estimate.

For each route below this script asks the public OSRM walking router
(routing.openstreetmap.de, run by FOSSGIS) for its walking distance between the
same two points, and stores the answers in data/validation.csv next to ours and
the straight-line distance.  run_case_study.py prints that table.

What this does and does not show: OSRM builds its own routing graph and runs its
own search, so close agreement shows our graph building and our Dijkstra are
right.  It reads the same OpenStreetMap data, though, so it cannot catch a path
that is wrong on the map itself.  For that, add a hand measurement (paced out,
or measured on satellite imagery) in the manual_m column.

    python case_study/validate_routes.py           # needs internet, about 10 s
"""

import csv
import json
import time
import urllib.request
from datetime import date

from campus import DATA, Campus

ROUTES = [
    ("Gate 1", "SEECS"),
    ("Gate 1", "Library"),
    ("SEECS", "C1"),
    ("SEECS", "Rumi"),
    ("Gate 2", "NBS"),
    ("Library", "Sports Complex"),
    ("Fatima", "Medical Center"),
    ("Attar", "SMME"),
]
OSRM_URL = ("https://routing.openstreetmap.de/routed-foot/route/v1/foot/"
            "{:.6f},{:.6f};{:.6f},{:.6f}?overview=false&alternatives=false")
OUT_FILE = DATA / "validation.csv"


def osrm_distance(a, b):
    url = OSRM_URL.format(a["lon"], a["lat"], b["lon"], b["lat"])
    request = urllib.request.Request(url, headers={"User-Agent": "campus-sssp-case-study/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("code") != "Ok":
        raise RuntimeError(f"OSRM answered {answer.get('code')} for {a['short']} -> {b['short']}")
    return answer["routes"][0]["distance"]


def main():
    campus = Campus()
    old = {}
    if OUT_FILE.exists():                         # keep any hand measurements already entered
        with open(OUT_FILE, newline="") as f:
            old = {(r["from"], r["to"]): r.get("manual_m", "") for r in csv.DictReader(f)}

    rows = []
    for from_name, to_name in ROUTES:
        a, b = campus.find(from_name), campus.find(to_name)
        ours = campus.shortest_paths(a["vertex"]).dist[b["vertex"]]
        theirs = osrm_distance(a, b)
        rows.append({
            "from": a["short"], "to": b["short"], "ours_m": ours, "osrm_m": round(theirs),
            "difference_pct": round(100 * (ours - theirs) / theirs, 1),
            "straight_m": round(campus.straight_line_m(a["vertex"], b["vertex"])),
            "manual_m": old.get((a["short"], b["short"]), ""),
            "checked": date.today().isoformat(),
        })
        print(f"{a['short']:>10} -> {b['short']:<15} ours {ours:>5} m   OSRM {theirs:>7.0f} m   "
              f"{rows[-1]['difference_pct']:+.1f}%")
        time.sleep(1)                             # be polite to the free public server

    with open(OUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {OUT_FILE}")


if __name__ == "__main__":
    main()
