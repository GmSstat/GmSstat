"""
GmSSTAT-style box + jitter plot for non-parametric comparisons.
Shows median, IQR, whiskers (1.5*IQR), and individual points.
"""

import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_COLORS, GMS_GRAY, LINE_WEIGHT, MARKER_SIZE
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_boxplot(groups, ylabel, p_value=None, save_path="boxplot.png", dpi=300, fmt="png", p_display="both", palette: str = "gms"):
    """
    groups: dict {group_name: [values...]}
    """
    fig, ax = plt.subplots(figsize=(4.5, 4))
    names = list(groups.keys())
    data = [np.asarray(groups[n], dtype=float) for n in names]

    bp = ax.boxplot(
        data, positions=range(len(names)), widths=0.5,
        patch_artist=True, showfliers=False,
        medianprops=dict(color="black", linewidth=LINE_WEIGHT),
        boxprops=dict(linewidth=LINE_WEIGHT, facecolor="white"),
        whiskerprops=dict(linewidth=LINE_WEIGHT),
        capprops=dict(linewidth=LINE_WEIGHT),
    )

    # Apply palette to box fills
    for i, patch in enumerate(bp['boxes']):
        patch.set_facecolor(get_color(palette, i))
        patch.set_alpha(0.35)

    # individual points
    rng = np.random.default_rng(42)
    for i, vals in enumerate(data):
        jitter = rng.uniform(-0.13, 0.13, size=len(vals))
        ax.scatter(
            np.full(len(vals), i) + jitter, vals,
            color=get_color(palette, i),
            s=MARKER_SIZE ** 2, alpha=0.75,
            edgecolor="black", linewidth=0.3, zorder=3,
        )

    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names)
    ax.set_ylabel(ylabel)
    ax.set_title("Error bars: IQR (median)", fontsize=10)

    if p_value is not None and len(names) == 2:
        _add_p_bracket(ax, data, p_value)

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt)
    plt.close(fig)
    return save_path


def _add_p_bracket(ax, data, p_value):
    top = max(np.percentile(v, 75) for v in data)
    span = max(v.max() for v in data) - min(v.min() for v in data)
    y = top + span * 0.12
    tick = span * 0.03
    ax.plot([0, 0, 1, 1], [y - tick, y, y, y - tick],
            color="black", linewidth=LINE_WEIGHT)
    label = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
    ax.text(0.5, y + span * 0.02, label, ha="center", va="bottom", fontsize=10)
    ax.set_ylim(top=top + span * 0.3)
