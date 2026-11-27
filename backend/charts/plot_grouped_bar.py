"""
GmSSTAT-style grouped bar chart for categorical data, with significance brackets.
"""

import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_COLORS, GMS_GRAY, LINE_WEIGHT
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_grouped_bar(
    table,
    row_labels,
    col_labels,
    ylabel="Count",
    title="",
    p_value=None,
    save_path="grouped_bar.png",
    dpi: int = 300,
    fmt: str = "png",
    p_display: str = "both", palette: str = "gms",
):
    table = np.array(table, dtype=float)
    n_rows, n_cols = table.shape

    fig, ax = plt.subplots(figsize=(5.5, 4))
    x = np.arange(n_rows)
    width = 0.8 / n_cols

    max_bar = 0
    for j, col_label in enumerate(col_labels):
        counts = table[:, j]
        offset = (j - (n_cols - 1) / 2) * width
        ax.bar(
            x + offset, counts, width=width,
            color=get_color(palette, j),
            edgecolor="black", linewidth=0.6,
            label=str(col_label),
        )
        max_bar = max(max_bar, float(counts.max()))
        for xi, yi in zip(x + offset, counts):
            ax.text(xi, yi + max_bar * 0.02, str(int(yi)),
                    ha="center", va="bottom", fontsize=9, color=GMS_GRAY)

    ax.set_xticks(x)
    ax.set_xticklabels([str(r) for r in row_labels])
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, fontsize=11)
    ax.legend(frameon=False, loc="best")

    if p_value is not None:
        _add_p_bracket(ax, n_rows, max_bar, p_value, p_display)
        ax.set_ylim(0, max_bar * 1.25)

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt)
    plt.close(fig)
    return save_path


def _add_p_bracket(ax, n_rows, max_bar, p_value, p_display="both"):
    """Draw a horizontal bracket spanning all groups + p label above."""
    if n_rows < 2:
        return
    y = max_bar * 1.10
    x_left = 0
    x_right = n_rows - 1
    tick_len = max_bar * 0.03

    ax.plot([x_left, x_left, x_right, x_right],
            [y - tick_len, y, y, y - tick_len],
            color="black", linewidth=LINE_WEIGHT)
    if p_display == "none":
        return
    label = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
    stars = _stars(p_value) if p_display in ("stars", "both") else ""
    if p_display == "stars":
        text = stars
    elif p_display == "exact":
        text = label
    else:
        text = f"{label}  {stars}" if stars else label
    ax.text((x_left + x_right) / 2, y + max_bar * 0.02, text,
            ha="center", va="bottom", fontsize=10)


def _stars(p):
    if p < 0.001: return "***"
    if p < 0.01:  return "**"
    if p < 0.05:  return "*"
    return "ns"
