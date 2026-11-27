"""
Forest plot for odds ratios, hazard ratios, or regression coefficients.
Each row = one comparison; dot = point estimate; horizontal bar = 95% CI;
dashed vertical line = null value (OR=1 or β=0).
"""

import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_COLORS, GMS_GRAY, LINE_WEIGHT
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_forest(
    labels,              # list[str] — one per row
    effects,             # list[float] — point estimates
    ci_low,              # list[float] — lower CI
    ci_high,             # list[float] — upper CI
    null_value=1.0,      # 1 for OR/HR, 0 for β
    log_scale=True,      # True for OR/HR, False for coefficients
    xlabel="Odds ratio",
    title="",
    save_path="forest.png", palette: str = "gms",
):
    n = len(labels)
    y_pos = np.arange(n)[::-1]  # top row first

    fig, ax = plt.subplots(figsize=(5.5, max(2.5, 0.45 * n + 1)))

    for i, (lab, eff, lo, hi) in enumerate(zip(labels, effects, ci_low, ci_high)):
        y = y_pos[i]
        ax.plot([lo, hi], [y, y], color="black", linewidth=LINE_WEIGHT, zorder=2)
        ax.plot([lo, lo], [y - 0.1, y + 0.1], color="black", linewidth=LINE_WEIGHT)
        ax.plot([hi, hi], [y - 0.1, y + 0.1], color="black", linewidth=LINE_WEIGHT)
        marker_size = 60
        color=get_color(palette, 0) if (lo > null_value or hi < null_value) else get_color("gray", i) if palette != "gray" else "#94a3b8"
        ax.scatter([eff], [y], s=marker_size, color=color,
                   edgecolor="black", linewidth=0.8, zorder=3)

    ax.axvline(null_value, color=GMS_GRAY, linestyle="--", linewidth=1)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels)
    ax.set_xlabel(xlabel)
    if title:
        ax.set_title(title, fontsize=11)

    if log_scale:
        ax.set_xscale("log")

    ax.set_ylim(-0.5, n - 0.5)
    ax.grid(axis="x", linestyle=":", color="#e2e8f0", linewidth=0.6)

    plt.tight_layout()
    plt.savefig(save_path)
    plt.close(fig)
    return save_path
