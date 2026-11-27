"""
Flexible XY scatter plot. Optionally color by group, add regression line.
"""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_COLORS, LINE_WEIGHT, MARKER_SIZE
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_scatter_xy(x, y, groups=None, xlabel="x", ylabel="y",
                    title="", fit_line=False, r_squared=None,
                    save_path="scatter.png",
                    dpi=300, fmt="png", palette: str = "gms"):
    fig, ax = plt.subplots(figsize=(5.5, 4.5))
    plt.subplots_adjust(left=0.15, right=0.95, top=0.9, bottom=0.15)

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    if groups is not None:
        groups = np.asarray(groups)
        for i, g in enumerate(sorted(set(groups))):
            mask = groups == g
            ax.scatter(x[mask], y[mask],
                       color=get_color(palette, i),
                       s=MARKER_SIZE ** 2, alpha=0.75,
                       edgecolor="black", linewidth=0.4,
                       zorder=3, label=str(g))
        ax.legend(frameon=False)
    else:
        ax.scatter(x, y, color=get_color(palette, 0),
                   s=MARKER_SIZE ** 2, alpha=0.75,
                   edgecolor="black", linewidth=0.4, zorder=3)

    if fit_line:
        order = np.argsort(x)
        coefs = np.polyfit(x, y, 1)
        ax.plot(x[order], np.polyval(coefs, x[order]),
                color=get_color(palette, 1), linewidth=LINE_WEIGHT, zorder=2)

    if r_squared is not None:
        ax.text(0.04, 0.96, f"R² = {r_squared:.3f}", transform=ax.transAxes,
                ha="left", va="top", fontsize=10,
                bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                          edgecolor="#e3e7ec"))

    ax.set_xlabel(xlabel, fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    if title:
        ax.set_title(title, fontsize=11)

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return save_path
