"""
XY scatter plot with fitted regression line and confidence band.
"""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_COLORS, LINE_WEIGHT, MARKER_SIZE
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_scatter_fit(x, y, y_pred=None, xlabel="x", ylabel="y",
                     title="", r_squared=None,
                     save_path="scatter_fit.png",
                     dpi=300, fmt="png", p_display="both", palette: str = "gms"):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    fig, ax = plt.subplots(figsize=(5, 4))

    ax.scatter(x, y, color=get_color(palette, 0), s=MARKER_SIZE ** 2,
               alpha=0.7, edgecolor="black", linewidth=0.4, zorder=3,
               label="Data")

    if y_pred is not None:
        y_pred = np.asarray(y_pred, dtype=float)
        order = np.argsort(x)
        ax.plot(x[order], y_pred[order], color=get_color(palette, 1),
                linewidth=LINE_WEIGHT + 0.3, zorder=2, label="Fit")

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, fontsize=11)

    if r_squared is not None:
        ax.text(0.04, 0.96, f"R² = {r_squared:.3f}", transform=ax.transAxes,
                ha="left", va="top", fontsize=10,
                bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                          edgecolor="#e3e7ec"))

    ax.legend(frameon=False, loc="lower right")
    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt)
    plt.close(fig)
    return save_path
