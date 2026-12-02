from pathlib import Path

import pandas as pd

import charts.dispatcher as dispatcher
import charts.temp_store as temp_store
from charts.style_spec import StyleSpec


def test_grouped_bar_scatter_routes_to_individual_points_renderer(
    tmp_path, monkeypatch
):
    captured = {}

    def fake_plot_column_scatter(**kwargs):
        captured.update(kwargs)
        Path(kwargs["save_path"]).write_bytes(b"test-chart")

    monkeypatch.setattr(dispatcher, "plot_column_scatter", fake_plot_column_scatter)
    monkeypatch.setattr(dispatcher, "CHART_DIR", tmp_path)
    monkeypatch.setattr(temp_store, "CHART_DIR", tmp_path)

    frame = pd.DataFrame({
        "group": ["Control", "Control", "LPS", "LPS", "Treatment", "Treatment"],
        "value": [1.0, 1.2, 2.0, 2.2, 1.4, 1.6],
    })

    style = StyleSpec(
        chart_type="grouped_bar_scatter",
        error_bar="sd",
        fmt="png",
    )

    chart_url = dispatcher.dispatch_chart(
        df=frame,
        outcome_col="value",
        group_col="group",
        plot_type="grouped_bar_scatter",
        p_value=0.01,
        n_groups=3,
        style=style,
        error_bar="95ci",
    )

    assert chart_url.startswith("/temporary-charts/")
    assert captured["error_bar"] == "95ci"
    assert list(captured["groups"]) == ["Control", "LPS", "Treatment"]
    assert all(captured["groups"].values())
    assert list(tmp_path.iterdir())


def test_style_spec_accepts_grouped_bar_scatter():
    style = StyleSpec(chart_type="grouped_bar_scatter")
    assert style.chart_type == "grouped_bar_scatter"
