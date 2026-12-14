"""
Load the campus graph and turn Dijkstra's output into routes a person can follow.

Shared by run_case_study.py, validate_routes.py, plot_campus.py and
build_navigator.py, so every one of them reads the campus the same way.
"""

import csv
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"
RESULTS = ROOT / "results"
sys.path.insert(0, str(ROOT / "src"))

from dijkstra_array import INF, dijkstra_array  # noqa: E402  (needs the path above)
from graph_io import count_edges, read_graph    # noqa: E402

WALKING_SPEED_MPS = 1.4        # about 5 km/h, a typical walking pace
SHORT_LEG_M = 12               # legs shorter than this are folded into the previous one
EARTH_RADIUS_M = 6371008.8


def haversine_m(lat1, lon1, lat2, lon2):
    """Great-circle (straight-line) distance between two points, in meters."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(a))


def minutes(meters):
    return meters / WALKING_SPEED_MPS / 60


class Campus:
    def __init__(self, data_dir=DATA):
        self.adj = read_graph(data_dir / "campus.txt")
        with open(data_dir / "campus_places.csv", newline="") as f:
            self.places = [dict(row, vertex=int(row["vertex"]), lat=float(row["lat"]),
                                lon=float(row["lon"])) for row in csv.DictReader(f)]
        self.geometry = json.load(open(data_dir / "campus_geometry.json"))
        self.place_at = {p["vertex"]: p for p in self.places}
        self.points = [tuple(p) for p in self.geometry["vertices"]]

        # (u, v) -> (weight, label, shape from u to v), keeping the cheapest of parallel paths
        names = self.geometry["names"]
        self.paths = {}
        for u, v, w, name, kind, shape in self.geometry["edges"]:
            label = names[name] if name >= 0 else {"road": "campus road", "footpath": "footpath"}.get(kind)
            pts = list(zip(shape[::2], shape[1::2]))
            for a, b, line in ((u, v, pts), (v, u, pts[::-1])):
                if (a, b) not in self.paths or w < self.paths[(a, b)][0]:
                    self.paths[(a, b)] = (w, label, line)

    @property
    def n(self):
        return len(self.adj)

    @property
    def m(self):
        return count_edges(self.adj)

    def find(self, text):
        """The landmark whose name or short name matches `text` (case ignored)."""
        key = text.strip().lower()
        for p in self.places:
            if key in (p["name"].lower(), p["short"].lower()):
                return p
        matches = [p for p in self.places if key in p["name"].lower()]
        if len(matches) == 1:
            return matches[0]
        options = ", ".join(p["short"] for p in (matches or self.places))
        raise SystemExit(f"no single landmark matches '{text}'; try one of: {options}")

    def shortest_paths(self, source, **kwargs):
        return dijkstra_array(self.adj, source, **kwargs)

    def straight_line_m(self, u, v):
        a, b = self.place_at[u], self.place_at[v]
        return haversine_m(a["lat"], a["lon"], b["lat"], b["lon"])

    def legs(self, path):
        """Group the edges of a path into legs along one named road or footpath.

        Returns [(label, meters, first bearing, last bearing), ...].  Short
        access edges (building door to walkway) are folded into the next leg.
        """
        legs = []
        pending = 0
        for a, b in zip(path, path[1:]):
            w, label, line = self.paths[(a, b)]
            if label is None:                      # access edge
                if legs:
                    legs[-1][1] += w
                else:
                    pending += w
                continue
            start_bearing, end_bearing = bearing(line[0], line[1]), bearing(line[-2], line[-1])
            if legs and legs[-1][0] == label:
                legs[-1][1] += w
                legs[-1][3] = end_bearing
            else:
                legs.append([label, w + pending, start_bearing, end_bearing])
                pending = 0

        # A leg of a few meters is usually just crossing a road: fold it into
        # the leg before, then join neighbours that now share a name.
        merged = []
        for leg in legs:
            if merged and (leg[1] < SHORT_LEG_M or merged[-1][0] == leg[0]):
                merged[-1][1] += leg[1]
                merged[-1][3] = leg[3]
            else:
                merged.append(leg)
        return [tuple(leg) for leg in merged]

    def directions(self, path):
        """Turn-by-turn instructions [(text, meters), ...] for a path between landmarks."""
        legs = self.legs(path)
        start, end = self.place_at[path[0]], self.place_at[path[-1]]
        if not legs:
            return [(f"{start['name']} and {end['name']} are at the same spot", 0)]
        steps = [(f"Start at {start['name']}, head {compass(legs[0][2])} on {the(legs[0][0])}", legs[0][1])]
        for prev, leg in zip(legs, legs[1:]):
            steps.append((f"{turn(prev[3], leg[2])} onto {the(leg[0])}", leg[1]))
        steps.append((f"Arrive at {end['name']}", 0))
        return steps


def bearing(p, q):
    """Compass bearing from p to q in degrees (0 = north, 90 = east)."""
    return math.degrees(math.atan2(q[0] - p[0], q[1] - p[1])) % 360


def compass(degrees):
    names = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]
    return names[int((degrees + 22.5) // 45) % 8]


def turn(incoming, outgoing):
    change = (outgoing - incoming + 180) % 360 - 180      # -180..180, positive = clockwise = right
    side = "right" if change > 0 else "left"
    size = abs(change)
    if size < 25:
        return "Continue straight"
    if size < 60:
        return f"Bear {side}"
    if size < 150:
        return f"Turn {side}"
    return "Make a U-turn"


def the(label):
    return label if label[0].isupper() else f"the {label}"
