"""
Heatmap for correlation matrices or contingency tables.
Values are printed inside each cell; color scale from blue (low) to red (high).
"""

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from charts.style import GMS_GRAY
from charts.palettes import get_color, DEFAULT_PALETTE

# Custom GmSSTAT-like blue → white → red colormap
_CMAP = LinearSegmentedColormap.from_list(
    "gms_heat",
    ["#2f6fed", "#a8baf2", "#ffffff", "#f2a8a8", "#dc2626"],
)


def plot_heatmap(
    matrix,
    row_labels,
    col_labels,
    xlabel="",
    ylabel="",
    title="",
    fmt="{:.2f}",
    vmin=None,
    vmax=None,
    show_values=True,
    save_path="heatmap.png", palette: str = "gms",
):
    matrix = np.array(matrix, dtype=float)
    n_rows, n_cols = matrix.shape

    fig, ax = plt.subplots(figsize=(max(3.5, 0.55 * n_cols + 1.5),
                                    max(3, 0.5 * n_rows + 1.2)))

    if vmin is None:
        vmin = float(np.nanmin(matrix))
    if vmax is None:
        vmax = float(np.nanmax(matrix))

    im = ax.imshow(matrix, cmap=_CMAP, vmin=vmin, vmax=vmax, aspect="auto")

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels([str(c) for c in col_labels], rotation=45, ha="right")
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels([str(r) for r in row_labels])

    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, fontsize=11)

    if show_values:
        for i in range(n_rows):
            for j in range(n_cols):
                v = matrix[i, j]
                if np.isnan(v):
                    continue
                # white text on dark cells, dark text on light
                mid = (vmin + vmax) / 2
                color = "white" if abs(v - mid) > (vmax - vmin) * 0.25 else "black"
                ax.text(j, i, fmt.format(v), ha="center", va="center",
                        fontsize=9, color=color)

    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(labelsize=9)

    plt.tight_layout()
    plt.savefig(save_path)
    plt.close(fig)
    return save_path
