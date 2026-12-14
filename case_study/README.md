# Case study: walking routes on the NUST H-12 campus

Owner: Syed Abdul Ahad.

The NUST H-12 campus in Islamabad is modelled as a weighted graph of its walkways. The group's array-based Dijkstra ([`src/dijkstra_array.py`](../src/dijkstra_array.py)) then finds the shortest walk from a starting point to every place on campus. The routes are checked against an independent walking router and drawn two ways:

- a static figure for the report;
- an interactive page that replays the algorithm round by round.

![Shortest-path tree from Gate 1, route to SEECS highlighted](../results/campus_shortest_path_tree.png)

## Quick start

From the project root, with the venv active (see the main README):

```bash
python case_study/run_case_study.py                        # routes from Gate 1, directions, validation
python case_study/run_case_study.py --source SEECS --directions Rumi
python case_study/plot_campus.py                           # results/campus_shortest_path_tree*.png
python case_study/build_navigator.py                       # results/campus_navigator.html
```

Then open `results/campus_navigator.html` in a browser. It is one self-contained file that works offline.

All of these work from the saved data in `case_study/data/`. Only `fetch_osm.py` and `validate_routes.py` need the internet, and the case study does not need to run either of them again.

## Pipeline

| Step | Script | Output |
|---|---|---|
| 1. Download the map once | `fetch_osm.py` | `data/osm/nust_h12.osm.json` (trimmed OpenStreetMap extract, 14 Dec 2026) |
| 2. Choose the places | (hand-written) | `data/landmarks.csv`: 52 landmarks with their OSM ids |
| 3. Build the graph | `build_campus_graph.py` | `data/campus.txt` (group graph format), `data/campus_places.csv`, `data/campus_geometry.json` |
| 4. Run and report | `run_case_study.py` | Printed routes and directions, `results/campus_routes.csv` |
| 5. Validate | `validate_routes.py` | `data/validation.csv` |
| 6. Visualize | `plot_campus.py`, `build_navigator.py` | `results/campus_shortest_path_tree.png`, `_light.png`, `results/campus_navigator.html` |

`campus.py` is the shared loader. It reads the graph once and turns a Dijkstra path into legs and turn-by-turn directions, so every script sees the campus the same way.

## The graph

### Locations

The 52 landmarks are:

- the 4 gates;
- 16 schools and institutes;
- 7 facilities: Library, Main Office, Auditorium, Medical Center, Exam Center, HBL Bank, NSTP;
- 5 cafés;
- 13 hostels;
- a mosque;
- 4 sports grounds;
- 2 open spaces.

The full list, with OSM ids, is in [`data/landmarks.csv`](data/landmarks.csv). Two mosques are left out because the map has no walkway within 200 m of them: Masjid-e-Quba is 515 m from one and Peer Mehr Ali Shah Masjid is 232 m.

### Vertices and edges

**Vertices** (864 in total):

- `0–51`: the landmarks, in CSV order.
- `52–863`: walkway junctions and dead ends, numbered west to east.

**Edges** are stretches of walkable path between two vertices. There are 1,210 of them, written in both directions, so 2,420 directed edges and 64.5 km of walkway.

### Edge weights

An edge weighs its length in whole meters, measured along the mapped path (not in a straight line). Lengths come from a flat (equirectangular) projection of a spherical Earth, centred on the campus. Over 2.5 km the projection adds less than 0.02% error and the spherical Earth about 0.2%. Both are far below the accuracy of the map itself.

Walking times assume 1.4 m/s, about 5 km/h.

### What counts as walkable

Footways, paths, pedestrian areas, steps, and campus roads (service, residential, tertiary and similar) count as walkable. Ways tagged `foot=no` are left out.

### Joining landmarks to the walkways

A building is entered at its **door**: the point on its outline closest to a walkway. A straight **access edge** then joins the door to that walkway. The longest access edge is the Swimming Pool's at 39 m; all others are 34 m or shorter.

### Simplification

- Map nodes that only continue a path, with no junction, are merged into a single edge, keeping the edge's shape for drawing.
- 87 map nodes on walkways that do not connect to the main network are dropped. Every landmark can reach every other.

## Results from Gate 1 (Main Entrance)

| Destination | Walk | Time | Straight line | Detour |
|---|---:|---:|---:|---:|
| SEECS | 1,487 m | 17.7 min | 1,085 m | 1.37× |
| Library | 1,234 m | 14.7 min | 959 m | 1.29× |
| Medical Center | 1,093 m | 13.0 min | 538 m | 2.03× |
| C1 | 955 m | 11.4 min | 836 m | 1.14× |
| NBS | 1,222 m | 14.5 min | 942 m | 1.30× |
| Sports Complex | 1,913 m | 22.8 min | 989 m | 1.93× |
| Rumi Hostels | 1,638 m | 19.5 min | 1,363 m | 1.20× |
| SMME | 2,369 m | 28.2 min | 1,648 m | 1.44× |

The full table is in [`results/campus_routes.csv`](../results/campus_routes.csv).

One run of `dijkstra_array` from Gate 1:

- finalizes all 864 vertices;
- reads 746,496 array entries, which is exactly V²;
- makes 996 relaxations;
- takes about 17 ms in Python.

### Gate 1 → SEECS, turn by turn

1. Start at Gate 1 (Main Entrance), head south-west on the footpath (527 m).
2. Turn right onto Luqman Avenue (131 m).
3. Bear left onto the campus road (409 m).
4. Turn left onto the footpath (164 m).
5. Turn left onto Scholar Avenue (102 m).
6. Turn right onto the footpath (154 m).
7. Arrive at SEECS: 527 + 131 + 409 + 164 + 102 + 154 = **1,487 m**.

## Validation

Each route below was also sent to **OSRM**, the public walking router at `routing.openstreetmap.de` (run by FOSSGIS). OSRM builds its own routing graph and runs its own search.

| Route | Ours | OSRM | Difference | Straight line |
|---|---:|---:|---:|---:|
| Gate 1 → SEECS | 1,487 m | 1,534 m | −3.1% | 1,085 m |
| Gate 1 → Library | 1,234 m | 1,223 m | +0.9% | 959 m |
| SEECS → C1 | 799 m | 809 m | −1.2% | 516 m |
| SEECS → Rumi | 822 m | 830 m | −1.0% | 461 m |
| Gate 2 → NBS | 1,065 m | 1,078 m | −1.2% | 1,011 m |
| Library → Sports Complex | 1,478 m | 1,464 m | +0.9% | 233 m |
| Fatima → Medical Center | 1,517 m | 1,514 m | +0.2% | 1,062 m |
| Attar → SMME | 638 m | 630 m | +1.3% | 405 m |

All 8 routes agree within 3.1% (mean 1.2%). The small differences come from where each router places the start and end points on the path network: our door points versus OSRM's nearest-road snapping.

Gate 1 → SEECS is also checked by hand: its 33 edge weights add up to 1,487 m, which is the sum of the six legs above. [`tests/test_campus_case_study.py`](../tests/test_campus_case_study.py) checks:

- the hand sum and the OSRM agreement;
- that every vertex is reachable;
- that the distances from all four gates equal networkx's.

### Limits

- **OSRM reads the same OpenStreetMap data.** It confirms our graph building and our Dijkstra, but it cannot catch a path that is missing or wrong on the map itself. The `manual_m` column of `data/validation.csv` is there for a distance paced out on campus or measured on satellite imagery. `test_hand_measurements_when_recorded` then checks it, allowing 10% for pacing error.
- **Library → Sports Complex** is 233 m in a straight line but 1,478 m on foot. Both routers agree, so the map has no mapped path between the two. If people do walk across there, the map is missing a path. This is the kind of case a hand measurement would settle.

## Visualizations

**`plot_campus.py`** draws the report figure in two versions: dark, and light for print. It shows:

- the whole walkway network;
- the shortest-path tree from the source, colored by walking distance;
- the highlighted route to one destination.

```bash
python case_study/plot_campus.py --source SEECS --to Rumi
```

**`build_navigator.py`** runs `dijkstra_array` from all 52 landmarks with `record_steps=True` and builds `results/campus_navigator.html` from them. The page's template is [`navigator/template.html`](navigator/template.html). Everything the page shows was computed by the Python code; the JavaScript only draws it.

The page offers:

- **Route planning.** Pick a start and a destination from the panel, by clicking the map, or with the ⌘K / Ctrl+K search. The page shows the route, distance, walking time and directions.
- **Watch Dijkstra.** This replays the rounds the Python run actually performed, at five speeds from 2 to 400 rounds per second. Each round shows the scan over `dist[ ]`, the vertex picked and the edges relaxed. The `dist[ ]` strip at the bottom is the array itself. Step through it with ← and →, or scrub.
- **Shortest-path tree** (press T): every vertex's best route from the start, colored by distance.
- **Validation** and **About** panels.
- **Shareable links**, for example `campus_navigator.html#from=Gate%202&to=NBS&mode=replay`.

## Data and license

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License (ODbL 1.0). It was downloaded on 14 Dec 2026 through the OpenStreetMap API, and the saved extract keeps the case study reproducible if the map changes. Route checks used the FOSSGIS OSRM service on the same date.
