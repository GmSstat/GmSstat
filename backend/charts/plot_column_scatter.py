"""
GmSSTAT-style column scatter plot with better margins and no clipping.
Supports PNG, PDF, SVG.
"""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import (
    GMS_COLORS, GMS_GRAY, LINE_WEIGHT, MARKER_SIZE, ERROR_CAP_SIZE
)
from charts.error_bars import compute_error
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_column_scatter(
    groups: dict,
    ylabel: str,
    error_bar: str = "95ci",
    p_value: float = None,
    save_path: str = "column_scatter.png",
    dpi: int = 300,
    fmt: str = "png",
    p_display: str = "both", palette: str = "gms",
):
    fig, ax = plt.subplots(figsize=(5.5, 5))
    plt.subplots_adjust(left=0.18, right=0.95, top=0.88, bottom=0.18)

    group_names = list(groups.keys())
    x_positions = np.arange(len(group_names))

    means = []
    errors = []
    all_max_points = []  # track the highest point of scatter data

    for i, name in enumerate(group_names):
        vals = np.asarray(groups[name], dtype=float)
        mean_val = float(np.mean(vals))
        err_val = compute_error(vals, error_bar)
        means.append(mean_val)
        errors.append(err_val)
        if len(vals) > 0:
            all_max_points.append(float(np.max(vals)))

        # Bar
        ax.bar(
            i, mean_val, width=0.55,
            color="white", edgecolor="black", linewidth=LINE_WEIGHT,
            zorder=2,
        )

        # Individual points with jitter
        jitter = np.random.uniform(-0.13, 0.13, size=len(vals))
        ax.scatter(
            np.full(len(vals), i) + jitter, vals,
            color=get_color(palette, i),
            s=MARKER_SIZE ** 2, alpha=0.75,
            edgecolor="black", linewidth=0.3,
            zorder=3,
        )

    # Error bars
    ax.errorbar(
        x_positions, means, yerr=errors,
        fmt="none", ecolor="black",
        capsize=ERROR_CAP_SIZE, linewidth=LINE_WEIGHT, zorder=4,
    )

    ax.set_xticks(x_positions)
    ax.set_xticklabels(group_names, fontsize=12)
    ax.set_ylabel(ylabel, fontsize=12)
    ax.set_title(f"Error bars: {_error_label(error_bar)}", fontsize=11, pad=15)

    # Find the highest visible data point (scatter or mean+error)
    highest = max(
        max(np.array(means) + np.array(errors)) if len(means) else 0,
        max(all_max_points) if all_max_points else 0
    )
    span = highest if highest > 0 else 1.0

    # Significance bracket
    if p_value is not None and len(group_names) == 2:
        _add_p_bracket(ax, x_positions, highest, span, p_value, p_display)

    # Set y-limit with generous headroom
    ax.set_ylim(bottom=0, top=highest + span * 0.30)

    plt.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return save_path


def _error_label(error_bar: str) -> str:
    return {
        "sd": "SD",
        "sem": "SEM",
        "95ci": "95% CI",
        "iqr": "IQR",
    }.get(error_bar, error_bar)


def _add_p_bracket(ax, x_positions, highest, span, p_value, p_display="both"):
    if p_display == "none":
        return

    # Place bracket clearly above the highest scatter point
    y_bracket = highest + span * 0.10
    y_text = highest + span * 0.16

    x1, x2 = x_positions[0], x_positions[1]
    bracket_height = span * 0.03
    ax.plot(
        [x1, x1, x2, x2],
        [y_bracket, y_bracket + bracket_height, y_bracket + bracket_height, y_bracket],
        color="black", linewidth=LINE_WEIGHT,
    )

    if p_display == "stars":
        label = _stars(p_value)
    elif p_display == "exact":
        label = _format_p(p_value)
    else:
        label = f"{_format_p(p_value)}  {_stars(p_value)}"

    ax.text(
        (x1 + x2) / 2, y_text, label,
        ha="center", va="bottom", fontsize=11, fontweight="bold"
    )


def _format_p(p: float) -> str:
    if p < 0.001:
        return "p < 0.001"
    elif p < 0.01:
        return f"p = {p:.3f}"
    else:
        return f"p = {p:.2f}"


def _stars(p):
    if p is None: return ""
    if p < 0.001: return "***"
    if p < 0.01:  return "**"
    if p < 0.05:  return "*"
    return "ns"
