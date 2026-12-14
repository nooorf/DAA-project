"""
Build the NUST H-12 campus walking graph from the saved OpenStreetMap extract.

    python case_study/build_campus_graph.py

Vertices
    0 .. L-1   the landmarks listed in data/landmarks.csv (gates, schools,
               hostels, cafes, ...), in file order
    L .. n-1   walkway junctions and dead ends, numbered west to east
Edges
    One stretch of walkable path between two vertices.  It is written in both
    directions (people can walk either way), weighted by its length in whole
    meters measured along the mapped path, not in a straight line.

How a landmark joins the network: a building is entered from the point on its
outline closest to a walkway (its "door"), and the door is linked to the
nearest point of that walkway by a short straight access edge.  A landmark that
is a single map point, such as a gate, is linked the same way.

Outputs, all in case_study/data/:
    campus.txt            the graph, in the group's graph file format
    campus_places.csv     vertex number, name, kind and position of every landmark
    campus_geometry.json  what the visualizations need to draw the map

Map data (c) OpenStreetMap contributors, ODbL 1.0.
"""

import csv
import json
import math
from collections import defaultdict, deque
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OSM_FILE = DATA / "osm" / "nust_h12.osm.json"
LANDMARKS_FILE = DATA / "landmarks.csv"
GRAPH_FILE = DATA / "campus.txt"
PLACES_FILE = DATA / "campus_places.csv"
GEOMETRY_FILE = DATA / "campus_geometry.json"

CAMPUS_WAY_ID = 407719491          # OSM outline of the NUST H-12 campus
WALKABLE = {
    "footway", "path", "pedestrian", "steps", "corridor", "living_street", "service",
    "residential", "unclassified", "tertiary", "tertiary_link", "secondary_link", "track",
}
FOOTPATHS = {"footway", "path", "pedestrian", "steps", "corridor"}
BOUNDARY_MARGIN_M = 30             # keep paths just outside the outline: gates sit on it
DOOR_SAMPLE_M = 4                  # spacing of candidate door points along an outline
MAX_ACCESS_M = 150                 # warn when a landmark is this far from every walkway
EARTH_RADIUS_M = 6371008.8


# ---------------------------------------------------------------------------
# Plane geometry
# ---------------------------------------------------------------------------

class Projection:
    """Flat x/y coordinates in meters around a centre point (equirectangular).

    Across the 2.5 km campus this distorts distances by less than 0.02 %,
    far below the accuracy of the map itself.
    """

    def __init__(self, lat0, lon0):
        self.lat0, self.lon0 = lat0, lon0
        self.kx = EARTH_RADIUS_M * math.cos(math.radians(lat0)) * math.pi / 180
        self.ky = EARTH_RADIUS_M * math.pi / 180

    def xy(self, lat, lon):
        return ((lon - self.lon0) * self.kx, (lat - self.lat0) * self.ky)

    def latlon(self, x, y):
        return (self.lat0 + y / self.ky, self.lon0 + x / self.kx)


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def closest_on_segment(p, a, b):
    """Point of segment a-b closest to p."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
    return (a[0] + t * dx, a[1] + t * dy)


def inside_polygon(p, ring):
    x, y = p
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def on_campus(p, ring):
    if inside_polygon(p, ring):
        return True
    return min(dist(p, closest_on_segment(p, a, b))
               for a, b in zip(ring, ring[1:] + ring[:1])) <= BOUNDARY_MARGIN_M


def sample_polyline(points, spacing):
    """The polyline's vertices plus extra points every `spacing` meters along it."""
    samples = [points[0]]
    for a, b in zip(points, points[1:]):
        steps = max(1, int(dist(a, b) // spacing))
        samples += [(a[0] + (b[0] - a[0]) * k / steps, a[1] + (b[1] - a[1]) * k / steps)
                    for k in range(1, steps + 1)]
    return samples


def centroid(points):
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))


# ---------------------------------------------------------------------------
# OSM data
# ---------------------------------------------------------------------------

class OsmData:
    def __init__(self, path):
        raw = json.load(open(path))
        self.meta = {k: raw[k] for k in ("source", "downloaded", "license")}
        self.nodes, self.node_tags, self.ways, self.relations = {}, {}, {}, {}
        for e in raw["elements"]:
            if e["type"] == "node":
                self.nodes[e["id"]] = (e["lat"], e["lon"])
                self.node_tags[e["id"]] = e.get("tags", {})
            elif e["type"] == "way":
                self.ways[e["id"]] = e
            else:
                self.relations[e["id"]] = e

    def way_points(self, way_id):
        return [self.nodes[n] for n in self.ways[way_id]["nodes"] if n in self.nodes]

    def outlines(self, ref):
        """Lat/lon polylines describing a node, way or multipolygon relation."""
        kind, osm_id = ref.split("/")
        osm_id = int(osm_id)
        if kind == "node":
            return [[self.nodes[osm_id]]]
        if kind == "way":
            return [self.way_points(osm_id)]
        members = self.relations[osm_id]["members"]
        return [self.way_points(m["ref"]) for m in members
                if m["type"] == "way" and m["role"] in ("outer", "") and m["ref"] in self.ways]


# ---------------------------------------------------------------------------
# Walk network on OSM nodes
# ---------------------------------------------------------------------------

def build_walk_network(osm, proj, campus_ring):
    """adj[a][b] = (length in m, OSM way id) for every walkable segment on campus."""
    adj = defaultdict(dict)
    pos = {}
    for way in osm.ways.values():
        tags = way.get("tags", {})
        if tags.get("highway") not in WALKABLE or tags.get("foot") == "no" or tags.get("area") == "yes":
            continue
        for a, b in zip(way["nodes"], way["nodes"][1:]):
            if a == b or a not in osm.nodes or b not in osm.nodes:
                continue
            pa, pb = proj.xy(*osm.nodes[a]), proj.xy(*osm.nodes[b])
            if not (on_campus(pa, campus_ring) and on_campus(pb, campus_ring)):
                continue
            pos[a], pos[b] = pa, pb
            length = dist(pa, pb)
            if b not in adj[a] or length < adj[a][b][0]:
                adj[a][b] = adj[b][a] = (length, way["id"])
    return adj, pos


def largest_component(adj):
    """Vertices of the biggest connected piece (paths mapped but not joined up are dropped)."""
    seen, best = set(), set()
    for start in adj:
        if start in seen:
            continue
        piece, queue = {start}, deque([start])
        while queue:
            for nxt in adj[queue.popleft()]:
                if nxt not in piece:
                    piece.add(nxt)
                    queue.append(nxt)
        seen |= piece
        if len(piece) > len(best):
            best = piece
    return best


class SegmentGrid:
    """Walkway segments bucketed into square cells, to find the nearest one quickly."""

    CELL = 40.0

    def __init__(self, pos):
        self.pos = pos
        self.cells = defaultdict(set)

    def _cells(self, a, b):
        (ax, ay), (bx, by) = self.pos[a], self.pos[b]
        for i in range(int(min(ax, bx) // self.CELL), int(max(ax, bx) // self.CELL) + 1):
            for j in range(int(min(ay, by) // self.CELL), int(max(ay, by) // self.CELL) + 1):
                yield i, j

    def add(self, a, b):
        for cell in self._cells(a, b):
            self.cells[cell].add((a, b))

    def remove(self, a, b):
        for cell in self._cells(a, b):
            self.cells[cell].discard((a, b))
            self.cells[cell].discard((b, a))

    def nearest(self, p):
        """(distance, a, b, closest point) for the walkway segment nearest to p."""
        ci, cj = int(p[0] // self.CELL), int(p[1] // self.CELL)
        best = None
        for ring in range(0, 200):
            if best is not None and best[0] < (ring - 1) * self.CELL:
                break                      # no cell this far out can hold anything closer
            for i in range(ci - ring, ci + ring + 1):
                for j in range(cj - ring, cj + ring + 1):
                    if max(abs(i - ci), abs(j - cj)) != ring:
                        continue
                    for a, b in self.cells.get((i, j), ()):
                        q = closest_on_segment(p, self.pos[a], self.pos[b])
                        d = dist(p, q)
                        if best is None or d < best[0]:
                            best = (d, a, b, q)
        return best


def attach_landmarks(landmarks, osm, proj, adj, pos):
    """Add one vertex per landmark, joined to the network by a straight access edge."""
    grid = SegmentGrid(pos)
    for a in adj:
        for b in adj[a]:
            if str(a) < str(b):
                grid.add(a, b)

    new_id = -1
    for index, lm in enumerate(landmarks):
        outlines = [[proj.xy(*ll) for ll in line] for line in osm.outlines(lm["osm"]) if line]
        candidates = [p for line in outlines for p in sample_polyline(line, DOOR_SAMPLE_M)]
        door = min(candidates, key=lambda p: grid.nearest(p)[0])
        access, a, b, snap = grid.nearest(door)

        # The snap point becomes a vertex: reuse an end of the segment if it is
        # within a meter, otherwise split the segment there.
        if dist(snap, pos[a]) < 1:
            s = a
        elif dist(snap, pos[b]) < 1:
            s = b
        else:
            s, new_id = new_id, new_id - 1
            pos[s] = snap
            _, way_id = adj[a].pop(b)
            adj[b].pop(a)
            adj[a][s] = adj[s][a] = (dist(pos[a], snap), way_id)
            adj[s][b] = adj[b][s] = (dist(snap, pos[b]), way_id)
            grid.remove(a, b)
            grid.add(a, s)
            grid.add(s, b)

        key = f"landmark{index}"
        pos[key] = door
        adj[key][s] = adj[s][key] = (max(access, 1.0), "access")
        lm.update(key=key, door=door, access_m=access, centre=centroid([p for line in outlines for p in line]))
        if access > MAX_ACCESS_M:
            print(f"warning: {lm['name']} is {access:.0f} m from the nearest walkway")


# ---------------------------------------------------------------------------
# Contract chains of degree-2 nodes into single edges
# ---------------------------------------------------------------------------

def contract(adj, keep):
    """Replace every chain a - x1 - x2 - ... - b of degree-2 nodes by one edge a - b.

    Lengths add up exactly, and the chain's shape is kept for drawing.
    Returns a list of (a, b, length, [nodes along the chain], {way id: meters}).
    """
    keep = set(keep) | {n for n in adj if len(adj[n]) != 2}
    walked = set()
    edges = []
    for start in sorted(keep, key=str):
        for first in sorted(adj[start], key=str):
            if (start, first) in walked:
                continue
            chain = [start, first]
            length, way = adj[start][first]
            ways = defaultdict(float, {way: length})
            prev, cur = start, first
            while cur not in keep:
                nxt = next(n for n in adj[cur] if n != prev)
                seg_length, way = adj[cur][nxt]
                length += seg_length
                ways[way] += seg_length
                chain.append(nxt)
                prev, cur = cur, nxt
            walked.add((start, first))
            walked.add((cur, prev))        # the same chain walked from the other end
            if cur != start:               # a loop back to itself is never on a shortest path
                edges.append((start, cur, length, chain, dict(ways)))
    return edges


# ---------------------------------------------------------------------------
# Everything else drawn on the map
# ---------------------------------------------------------------------------

def map_areas(osm, proj, campus_ring):
    def ring(way_id):
        return [proj.xy(*ll) for ll in osm.way_points(way_id)]

    buildings, water, green = [], [], []
    for way_id, way in osm.ways.items():
        tags = way.get("tags", {})
        nodes = way["nodes"]
        if len(nodes) < 4 or nodes[0] != nodes[-1]:
            continue
        points = ring(way_id)
        if not on_campus(centroid(points), campus_ring):
            continue
        if "building" in tags:
            buildings.append(points)
        elif tags.get("natural") == "water" or "water" in tags:
            water.append(points)
        elif (tags.get("leisure") in ("pitch", "park", "playground", "garden", "golf_course")
              or tags.get("landuse") in ("grass", "meadow", "forest", "recreation_ground")
              or tags.get("natural") in ("wood", "scrub", "grassland")):
            green.append(points)
    return buildings, water, green


def flat(points, digits=1):
    return [round(c, digits) for p in points for c in p]


# ---------------------------------------------------------------------------

def read_landmarks():
    with open(LANDMARKS_FILE, newline="") as f:
        return [dict(row) for row in csv.DictReader(f)]


def main():
    osm = OsmData(OSM_FILE)
    campus_ll = osm.way_points(CAMPUS_WAY_ID)
    proj = Projection(*centroid(campus_ll))
    campus_ring = [proj.xy(*ll) for ll in campus_ll]

    adj, pos = build_walk_network(osm, proj, campus_ring)
    main_piece = largest_component(adj)
    dropped = len(adj) - len(main_piece)
    adj = defaultdict(dict, {a: {b: e for b, e in nbrs.items() if b in main_piece}
                             for a, nbrs in adj.items() if a in main_piece})

    landmarks = read_landmarks()
    attach_landmarks(landmarks, osm, proj, adj, pos)
    landmark_keys = [lm["key"] for lm in landmarks]

    chains = contract(adj, keep=landmark_keys)
    junctions = sorted({n for a, b, *_ in chains for n in (a, b)} - set(landmark_keys),
                       key=lambda n: (pos[n][0], pos[n][1]))
    number = {key: i for i, key in enumerate(landmark_keys + junctions)}
    n = len(number)

    def way_info(ways):
        """Name and kind of the OSM way that covers most of an edge."""
        way = max(ways, key=ways.get)
        if way == "access":
            return None, "access"
        tags = osm.ways[way].get("tags", {})
        kind = "footpath" if tags.get("highway") in FOOTPATHS else "road"
        return tags.get("name:en") or tags.get("name"), kind

    edges = []
    for a, b, length, chain, ways in chains:
        name, kind = way_info(ways)
        edges.append((number[a], number[b], max(1, round(length)), name, kind, [pos[x] for x in chain]))
    edges.sort(key=lambda e: (min(e[0], e[1]), max(e[0], e[1]), e[2]))

    # --- graph file in the shared format -----------------------------------
    with open(GRAPH_FILE, "w") as f:
        f.write("# NUST H-12 campus walking graph: case study for array-based Dijkstra.\n")
        f.write(f"# Built by case_study/build_campus_graph.py from OpenStreetMap data downloaded "
                f"{osm.meta['downloaded']}.\n")
        f.write(f"# {osm.meta['license']}\n")
        f.write(f"# Vertices 0..{len(landmarks) - 1} are landmarks (names in campus_places.csv); "
                f"the rest are walkway junctions.\n")
        f.write("# Weight = walking distance in meters along the mapped path; "
                "every path is listed in both directions.\n")
        f.write(f"{n} {2 * len(edges)}\n")
        for u, v, w, *_ in edges:
            f.write(f"{u} {v} {w}\n{v} {u} {w}\n")

    # --- landmark table ----------------------------------------------------
    with open(PLACES_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["vertex", "name", "short", "kind", "lat", "lon", "access_m", "osm"])
        for lm in landmarks:
            lat, lon = proj.latlon(*lm["door"])
            writer.writerow([number[lm["key"]], lm["name"], lm["short"], lm["kind"],
                             f"{lat:.6f}", f"{lon:.6f}", round(lm["access_m"]), lm["osm"]])

    # --- drawing data ------------------------------------------------------
    buildings, water, green = map_areas(osm, proj, campus_ring)
    names = sorted({e[3] for e in edges if e[3]})
    geometry = {
        "meta": {**osm.meta, "centre": [proj.lat0, proj.lon0], "landmarks": len(landmarks),
                 "vertices": n, "paths": len(edges)},
        "vertices": [[round(c, 1) for c in pos[key]] for key in landmark_keys + junctions],
        "landmarks": [{"vertex": number[lm["key"]], "name": lm["name"], "short": lm["short"],
                       "kind": lm["kind"], "centre": [round(c, 1) for c in lm["centre"]]}
                      for lm in landmarks],
        "names": names,
        "edges": [[u, v, w, names.index(name) if name else -1, kind, flat(shape)]
                  for u, v, w, name, kind, shape in edges],
        "boundary": flat(campus_ring),
        "buildings": [flat(b) for b in buildings],
        "water": [flat(w) for w in water],
        "green": [flat(g) for g in green],
    }
    with open(GEOMETRY_FILE, "w") as f:
        json.dump(geometry, f, separators=(",", ":"))

    total_km = sum(e[2] for e in edges) / 1000
    print(f"campus graph: {n} vertices ({len(landmarks)} landmarks, {len(junctions)} junctions), "
          f"{len(edges)} paths = {2 * len(edges)} directed edges, {total_km:.1f} km of walkway")
    print(f"dropped {dropped} map nodes on walkways not joined to the main network")
    far = sorted(landmarks, key=lambda lm: -lm["access_m"])[:5]
    print("longest access edges: " + ", ".join(f"{lm['short']} {lm['access_m']:.0f} m" for lm in far))
    print(f"wrote {GRAPH_FILE.name}, {PLACES_FILE.name}, {GEOMETRY_FILE.name}")


if __name__ == "__main__":
    main()
