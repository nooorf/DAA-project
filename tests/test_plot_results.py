import plot_results


def row(algorithm, n, median_s):
    return {"algorithm": algorithm, "kind": "dense", "n": str(n), "median_s": str(median_s)}


def test_label_of_a_line_that_stops_early_stays_at_its_last_point(tmp_path, monkeypatch):
    figures = []
    monkeypatch.setattr(plot_results.plt, "close", figures.append)  # keep the figure to inspect
    rows = [
        row("dijkstra_heap", 100, 0.001), row("dijkstra_heap", 200, 0.004),
        row("dijkstra_heap", 400, 0.02),
        row("bellman_ford", 100, 0.01), row("bellman_ford", 200, 0.02),
    ]
    out = tmp_path / "plot.png"
    assert plot_results.plot_kind(rows, "dense", "n", "vertices V", "title", out)

    labels = {text.get_text(): text for text in figures[0].axes[0].texts}
    assert labels["Bellman–Ford (early exit)"].xy == (200, 0.02)
    assert labels["Bellman–Ford (early exit)"].xycoords == "data"
    assert labels["Dijkstra (heap)"].xy[0] == 1  # right edge of the plot
    assert out.exists()

    monkeypatch.undo()
    plot_results.plt.close(figures[0])
