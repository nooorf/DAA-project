import argparse
import csv
import math
from collections import defaultdict
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Colour and marker follow the algorithm, never its position in the data, so an
# algorithm looks the same in every figure even when another one is missing.
STYLE = {
    "dijkstra_heap":  {"label": "Dijkstra (heap)",  "color": "#257de0", "marker": "o"},
    "dijkstra_array": {"label": "Dijkstra (array)", "color": "#f47230", "marker": "s"},
    "bellman_ford":   {"label": "Bellman–Ford (early exit)", "color": "#00b894", "marker": "^"},
    "bellman_ford_full": {"label": "Bellman–Ford (all V−1 passes)", "color": "#8e44ad", "marker": "D"},
}
TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e5e5e5"

FIGURES = [
    # (kind, x column, x label, title, file name)
    ("sparse", "n", "vertices V", "Runtime vs. V — sparse graphs (E = 4V)", "runtime_vs_n_sparse.png"),
    ("dense", "n", "vertices V", "Runtime vs. V — dense graphs (E ≈ V²/2)", "runtime_vs_n_dense.png"),
    ("sweep", "density", "density E / (V(V−1))", "Runtime vs. density — V = {n}", "runtime_vs_density.png"),
]


def read_rows(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def spread_labels(ys, min_gap):
    """Nudge label positions (in log10 units) apart so end labels do not overlap."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    placed = list(ys)
    for prev, cur in zip(order, order[1:]):
        if placed[cur] - placed[prev] < min_gap:
            placed[cur] = placed[prev] + min_gap
    return placed


def plot_kind(rows, kind, x_col, x_label, title, out_path):
    series = defaultdict(list)
    for row in rows:
        if row["kind"] == kind:
            series[row["algorithm"]].append((float(row[x_col]), float(row["median_s"])))
    if not series:
        return False

    fig, ax = plt.subplots(figsize=(7, 4.5), dpi=150)
    ends = []
    for name in STYLE:
        if name not in series:
            continue
        points = sorted(series[name])
        xs, ys = zip(*points)
        style = STYLE[name]
        ax.plot(xs, ys, color=style["color"], marker=style["marker"], markersize=6,
                linewidth=1.5, label=style["label"],
                markeredgecolor="white", markeredgewidth=1)
        ends.append((name, xs[-1], ys[-1]))

    ax.set_xscale("log")
    ax.set_yscale("log")

    # Tick only the x values that were measured, written as plain numbers.
    x_values = sorted({x for points in series.values() for x, _ in points})
    ax.set_xticks(x_values, [f"{x:g}" for x in x_values])
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())

    # Direct labels. Lines that reach the largest x are labelled just past the right
    # edge of the plot, nudged apart if they collide.
    full = [end for end in ends if end[1] == x_values[-1]]
    label_ys = spread_labels([math.log10(y) for _, _, y in full], min_gap=0.12)
    for (name, _, _), log_y in zip(full, label_ys):
        ax.annotate(STYLE[name]["label"], xy=(1, 10 ** log_y), xycoords=("axes fraction", "data"),
                    xytext=(6, 0), textcoords="offset points", va="center",
                    fontsize=9, color=TEXT, annotation_clip=False)
    # A line that stops early (algorithm skipped on larger graphs) is labelled
    # above its own last point, so the label stays with its line.
    for name, x, y in ends:
        if x < x_values[-1]:
            ax.annotate(STYLE[name]["label"], xy=(x, y), xytext=(0, 7), textcoords="offset points",
                        ha="center", va="bottom", fontsize=9, color=TEXT)

    n_values = {row["n"] for row in rows if row["kind"] == kind}
    ax.set_title(title.format(n=", ".join(sorted(n_values))), color=TEXT, fontsize=11, loc="left")
    ax.set_xlabel(x_label, color=TEXT_MUTED)
    ax.set_ylabel("median runtime (s)", color=TEXT_MUTED)
    ax.grid(True, which="major", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(TEXT_MUTED)
    ax.tick_params(colors=TEXT_MUTED, labelsize=9)
    ax.legend(frameon=False, fontsize=9, loc="best", labelcolor=TEXT)
    ax.margins(x=0.05, y=0.12)  # headroom for a label above an early-ending line

    fig.tight_layout()
    # bbox_inches="tight" widens the image to include the end labels.
    fig.savefig(out_path, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return True


def main():
    parser = argparse.ArgumentParser(description="Plot runtime figures from experiment CSV.")
    parser.add_argument("csv", nargs="?", default="data/results.csv")
    parser.add_argument("--out-dir", default="results")
    args = parser.parse_args()

    rows = read_rows(args.csv)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for kind, x_col, x_label, title, file_name in FIGURES:
        if plot_kind(rows, kind, x_col, x_label, title, out_dir / file_name):
            print(f"wrote {out_dir / file_name}")


if __name__ == "__main__":
    main()
