"""
Download the OpenStreetMap data for the NUST H-12 campus and save a trimmed copy.

Needs internet, and only has to be run once: build_campus_graph.py works
offline from the saved file, so the case study gives the same graph every time
even if the map is edited later.

    python case_study/fetch_osm.py                      # download and trim
    python case_study/fetch_osm.py --from-file raw.json # trim a saved download

Map data (c) OpenStreetMap contributors, available under the Open Database
License (ODbL 1.0): https://www.openstreetmap.org/copyright
"""

import argparse
import datetime
import json
import urllib.request
from pathlib import Path

# Campus bounding box with a small margin: min lon, min lat, max lon, max lat.
BBOX = (72.9790, 33.6332, 73.0055, 33.6552)
API_URL = "https://api.openstreetmap.org/api/0.6/map.json?bbox={},{},{},{}"
OUT_FILE = Path(__file__).resolve().parent / "data" / "osm" / "nust_h12.osm.json"

# Only these tags are needed to build and draw the graph.
KEEP_TAGS = {
    "name", "name:en", "description", "highway", "foot", "access", "area",
    "building", "amenity", "leisure", "natural", "water", "landuse", "tourism",
    "sport", "barrier", "type",
}
DRAWN_AREAS = {"building", "natural", "leisure", "landuse"}


def download():
    url = API_URL.format(*BBOX)
    request = urllib.request.Request(url, headers={"User-Agent": "campus-sssp-case-study/1.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)


def wanted_way(tags):
    """Walkways, areas worth drawing, and anything named (a possible landmark)."""
    return "highway" in tags or "name" in tags or any(k in tags for k in DRAWN_AREAS)


def trim(raw):
    """Keep walkways, areas worth drawing, and named places; drop everything else."""
    elements = raw["elements"]
    ways = [e for e in elements if e["type"] == "way" and wanted_way(e.get("tags", {}))]
    relations = [e for e in elements
                 if e["type"] == "relation" and e.get("tags", {}).get("type") == "multipolygon"]

    way_ids = {w["id"] for w in ways}
    all_ways = {e["id"]: e for e in elements if e["type"] == "way"}
    for r in relations:                       # member ways of multipolygons (building outlines)
        for member in r["members"]:
            if member["type"] == "way" and member["ref"] in all_ways and member["ref"] not in way_ids:
                ways.append(all_ways[member["ref"]])
                way_ids.add(member["ref"])

    needed_nodes = {n for w in ways for n in w["nodes"]}

    def clean(e):
        out = {"type": e["type"], "id": e["id"]}
        tags = {k: v for k, v in e.get("tags", {}).items() if k in KEEP_TAGS}
        if tags:
            out["tags"] = tags
        if e["type"] == "node":
            out["lat"], out["lon"] = e["lat"], e["lon"]
        elif e["type"] == "way":
            out["nodes"] = e["nodes"]
        else:
            out["members"] = [{"type": m["type"], "ref": m["ref"], "role": m["role"]} for m in e["members"]]
        return out

    nodes = [e for e in elements if e["type"] == "node"
             and (e["id"] in needed_nodes or "name" in e.get("tags", {}))]
    kept = nodes + sorted(ways, key=lambda w: w["id"]) + relations
    return {
        "source": API_URL.format(*BBOX),
        "downloaded": datetime.date.today().isoformat(),
        "license": "Map data (c) OpenStreetMap contributors, ODbL 1.0",
        "elements": [clean(e) for e in kept],
    }


def main():
    parser = argparse.ArgumentParser(description="Download and trim OSM data for the campus.")
    parser.add_argument("--from-file", help="trim this saved API response instead of downloading")
    args = parser.parse_args()

    raw = json.load(open(args.from_file)) if args.from_file else download()
    data = trim(raw)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_FILE, "w") as f:
        json.dump(data, f, separators=(",", ":"))
    counts = {t: sum(e["type"] == t for e in data["elements"]) for t in ("node", "way", "relation")}
    print(f"wrote {OUT_FILE} ({OUT_FILE.stat().st_size // 1024} KiB): {counts}")


if __name__ == "__main__":
    main()
