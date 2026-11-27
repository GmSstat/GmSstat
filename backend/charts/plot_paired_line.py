"""
GmSSTAT-style paired before-after plot.
Each subject is a thin gray line connecting their before and after value.
Mean + error bar on top.
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from charts.style import GMS_COLORS, LINE_WEIGHT, ERROR_CAP_SIZE
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_paired_line(pairs, labels, ylabel, p_value=None,
                     save_path="paired_line.png",
                     dpi=300, fmt="png", p_display="both", palette: str = "gms"):
    """
    pairs: list of (before_value, after_value) tuples
    labels: ['Before', 'After']
    """
    pairs = np.array(pairs, dtype=float)
    if pairs.ndim != 2 or pairs.shape[1] != 2:
        raise ValueError("pairs must be a list of (before, after) tuples")

    fig, ax = plt.subplots(figsize=(4.5, 4))

    # individual subject lines
    for before, after in pairs:
        ax.plot([0, 1], [before, after], color="#b8c2cf",
                linewidth=0.8, alpha=0.7, zorder=1)

    # individual points
    ax.scatter(np.zeros(len(pairs)), pairs[:, 0],
               color=get_color(palette, 0), s=25, alpha=0.8,
               edgecolor="black", linewidth=0.3, zorder=3)
    ax.scatter(np.ones(len(pairs)), pairs[:, 1],
               color=get_color(palette, 1), s=25, alpha=0.8,
               edgecolor="black", linewidth=0.3, zorder=3)

    # mean + 95% CI per timepoint
    means = pairs.mean(axis=0)
    cis = []
    for col in pairs.T:
        n = len(col)
        se = stats.sem(col)
        cis.append(se * stats.t.ppf(0.975, n - 1))
    ax.errorbar([0, 1], means, yerr=cis, fmt='none',
                ecolor="black", capsize=ERROR_CAP_SIZE,
                linewidth=LINE_WEIGHT, zorder=4)

    ax.set_xticks([0, 1])
    ax.set_xticklabels(labels)
    ax.set_ylabel(ylabel)
    ax.set_xlim(-0.4, 1.4)

    if p_value is not None:
        _add_p_bracket(ax, pairs, p_value)

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt)
    plt.close(fig)
    return save_path


def _add_p_bracket(ax, pairs, p_value):
    top = pairs.max() * 1.08 if pairs.max() > 0 else 1.0
    bottom = top * 0.98
    ax.plot([0, 0, 1, 1], [bottom, top, top, bottom],
            color="black", linewidth=LINE_WEIGHT)
    label = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
    ax.text(0.5, top + abs(top - bottom) * 0.05, label,
            ha="center", va="bottom", fontsize=10)
