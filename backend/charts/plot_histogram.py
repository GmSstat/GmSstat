"""
Histogram + optional distribution curve for ungrouped data.
"""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_COLORS, LINE_WEIGHT
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_histogram(values, xlabel="value", title="Distribution",
                   bins=15, save_path="histogram.png",
                   dpi=300, fmt="png", palette: str = "gms"):
    vals = np.asarray(values, dtype=float)
    vals = vals[~np.isnan(vals)]

    fig, ax = plt.subplots(figsize=(5.5, 4))
    plt.subplots_adjust(left=0.13, right=0.95, top=0.9, bottom=0.18)

    ax.hist(vals, bins=min(bins, max(3, len(vals)//2)),
            color=get_color(palette, 0), edgecolor="black", linewidth=0.8, alpha=0.75)

    ax.set_xlabel(xlabel, fontsize=11)
    ax.set_ylabel("Frequency", fontsize=11)
    if title:
        ax.set_title(title, fontsize=11)

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return save_path
