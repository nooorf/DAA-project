"""
Static figure of the campus case study, for the report.

Draws the whole walkway network, then the shortest-path tree that array-based
Dijkstra builds from one source, coloured by walking distance, and highlights
the route to one destination.

    python case_study/plot_campus.py                          # Gate 1 -> SEECS
    python case_study/plot_campus.py --source SEECS --to Rumi

Writes results/campus_shortest_path_tree.png (dark) and
results/campus_shortest_path_tree_light.png (for printing).
"""

import argparse

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
import matplotlib.patheffects as pe                                # noqa: E402
from matplotlib.collections import LineCollection, PolyCollection  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, Normalize   # noqa: E402

from campus import INF, RESULTS, Campus, minutes                   # noqa: E402

THEMES = {
    "dark": {
        "background": "#060912", "text": "#E7ECF7", "muted": "#7D88A6",
        "network": "#1C2642", "building": "#121A2C", "building_edge": "#1D2945",
        "green": "#0C2420", "water": "#0A3346", "boundary": "#2B3658",
        "route": "#FFFFFF", "halo": "#060912",
        "ramp": ["#00F5D4", "#00BBF9", "#9B5DE5", "#F15BB5", "#FEE440"],
    },
    "light": {
        "background": "#FFFFFF", "text": "#0F172A", "muted": "#64748B",
        "network": "#D5DBE6", "building": "#EEF1F6", "building_edge": "#DCE1EA",
        "green": "#E7F5EE", "water": "#D7ECF7", "boundary": "#AAB4C6",
        "route": "#0F172A", "halo": "#FFFFFF",
        "ramp": ["#0891B2", "#2563EB", "#7C3AED", "#DB2777", "#EA580C"],
    },
}
KIND_COLOURS = {
    "gate": "#FBBF24", "academic": "#22D3EE", "facility": "#A78BFA", "food": "#F472B6",
    "hostel": "#818CF8", "sports": "#34D399", "mosque": "#2DD4BF", "nature": "#38BDF8",
}
LABELLED = ["Gate 1", "Gate 2", "Gate 4", "Gate 10", "SEECS", "Library", "NBS", "SMME", "SCME",
            "Medical Center", "C1", "Rumi", "Fatima", "Sports Complex", "NUST Lake", "NICE", "S3H"]


def polygons(flat_lists):
    return [list(zip(f[::2], f[1::2])) for f in flat_lists]


def gradient_segments(line, d_start, d_end):
    """Split a polyline into segments, each with the distance at its midpoint."""
    lengths = [((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in zip(line, line[1:])]
    total = sum(lengths) or 1.0
    segments, values, run = [], [], 0.0
    for (a, b), length in zip(zip(line, line[1:]), lengths):
        segments.append([a, b])
        values.append(d_start + (d_end - d_start) * (run + length / 2) / total)
        run += length
    return segments, values


def draw(campus, source, target, theme_name, out_path):
    t = THEMES[theme_name]
    result = campus.shortest_paths(source["vertex"])
    route = result.path_to(target["vertex"])
    geo = campus.geometry

    xs = [p[0] for p in campus.points]
    ys = [p[1] for p in campus.points]
    pad = 60
    width, height = max(xs) - min(xs) + 2 * pad, max(ys) - min(ys) + 2 * pad
    fig = plt.figure(figsize=(12, 12 * height / width + 1.6), facecolor=t["background"])
    ax = fig.add_axes([0.02, 0.09, 0.96, 0.80])
    ax.set_facecolor(t["background"])
    ax.set_aspect("equal")
    ax.set_xlim(min(xs) - pad, max(xs) + pad)
    ax.set_ylim(min(ys) - pad, max(ys) + pad)
    ax.axis("off")

    # base map
    ax.add_collection(PolyCollection(polygons(geo["green"]), facecolors=t["green"], edgecolors="none", zorder=1))
    ax.add_collection(PolyCollection(polygons(geo["water"]), facecolors=t["water"], edgecolors="none", zorder=1))
    ax.add_collection(PolyCollection(polygons(geo["buildings"]), facecolors=t["building"],
                                     edgecolors=t["building_edge"], linewidths=0.4, zorder=2))
    boundary = polygons([geo["boundary"]])[0]
    ax.plot(*zip(*(boundary + boundary[:1])), color=t["boundary"], lw=0.8, ls=(0, (4, 3)), zorder=2)
    network = [list(zip(e[5][::2], e[5][1::2])) for e in geo["edges"]]
    ax.add_collection(LineCollection(network, colors=t["network"], linewidths=0.7, zorder=3))

    # shortest-path tree, coloured by distance from the source
    cmap = LinearSegmentedColormap.from_list("ramp", t["ramp"])
    finite = [d for d in result.dist if d != INF]
    norm = Normalize(0, max(finite))
    segments, values = [], []
    for v, u in enumerate(result.pred):
        if u is None:
            continue
        _, _, line = campus.paths[(u, v)]
        s, vals = gradient_segments(line, result.dist[u], result.dist[v])
        segments += s
        values += vals
    for lw, alpha in ((5.0, 0.10), (2.6, 0.22), (1.15, 1.0)):     # soft glow under a sharp line
        tree = LineCollection(segments, cmap=cmap, norm=norm, linewidths=lw, alpha=alpha,
                              capstyle="round", zorder=4)
        tree.set_array(values)
        ax.add_collection(tree)

    # highlighted route
    route_line = [p for a, b in zip(route, route[1:]) for p in campus.paths[(a, b)][2]]
    ax.plot(*zip(*route_line), color=t["route"], lw=3.0, solid_capstyle="round", zorder=6,
            path_effects=[pe.Stroke(linewidth=8, foreground=t["ramp"][3], alpha=0.35), pe.Normal()])

    # landmarks
    for place in campus.places:
        x, y = campus.points[place["vertex"]]
        colour = KIND_COLOURS[place["kind"]]
        ax.scatter([x], [y], s=26, color=colour, edgecolors=t["background"], linewidths=0.8, zorder=7)
        if place["short"] in LABELLED or place["vertex"] in (source["vertex"], target["vertex"]):
            ax.annotate(place["short"], (x, y), xytext=(5, 4), textcoords="offset points",
                        fontsize=8.5, color=t["text"], zorder=8, fontweight="normal",
                        path_effects=[pe.withStroke(linewidth=3, foreground=t["halo"])])
    for place, colour in ((source, t["ramp"][0]), (target, t["ramp"][3])):
        x, y = campus.points[place["vertex"]]
        for size, alpha in ((900, 0.10), (380, 0.22)):
            ax.scatter([x], [y], s=size, color=colour, alpha=alpha, linewidths=0, zorder=7)
        ax.scatter([x], [y], s=70, color=colour, edgecolors=t["route"], linewidths=1.4, zorder=9)

    # titles, colour bar, credits
    d = result.dist[target["vertex"]]
    fig.text(0.04, 0.955, f"Shortest-path tree from {source['name']}", fontsize=19, fontweight="bold",
             color=t["text"])
    fig.text(0.04, 0.925,
             f"NUST H-12 campus, array-based Dijkstra  ·  {campus.n} vertices, {campus.m} directed edges  ·  "
             f"{result.scans:,} array reads (V²)  ·  {result.relaxations} relaxations",
             fontsize=10.5, color=t["muted"])
    fig.text(0.04, 0.902, f"Highlighted: {source['short']} → {target['name']}, {d} m "
             f"(about {minutes(d):.0f} min on foot)", fontsize=10.5, color=t["text"])

    cax = fig.add_axes([0.25, 0.05, 0.5, 0.012])
    bar = fig.colorbar(plt.cm.ScalarMappable(norm=norm, cmap=cmap), cax=cax, orientation="horizontal")
    bar.outline.set_visible(False)
    bar.ax.tick_params(colors=t["muted"], labelsize=8.5, length=0)
    bar.set_label(f"walking distance from {source['short']} (m)", color=t["muted"], fontsize=9.5)
    fig.text(0.96, 0.015, "Map data © OpenStreetMap contributors (ODbL)", fontsize=7.5,
             color=t["muted"], ha="right")

    fig.savefig(out_path, dpi=220, facecolor=t["background"])
    plt.close(fig)
    print(f"saved {out_path.relative_to(RESULTS.parent)}")


def main():
    parser = argparse.ArgumentParser(description="Plot the campus shortest-path tree.")
    parser.add_argument("--source", default="Gate 1")
    parser.add_argument("--to", default="SEECS", help="destination whose route is highlighted")
    args = parser.parse_args()

    campus = Campus()
    source, target = campus.find(args.source), campus.find(args.to)
    RESULTS.mkdir(exist_ok=True)
    draw(campus, source, target, "dark", RESULTS / "campus_shortest_path_tree.png")
    draw(campus, source, target, "light", RESULTS / "campus_shortest_path_tree_light.png")


if __name__ == "__main__":
    main()
