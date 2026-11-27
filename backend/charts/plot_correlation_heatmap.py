"""
Correlation matrix heatmap — blue (negative) to white (zero) to red (positive).
Values and stars printed inside each cell.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from charts.style import GMS_GRAY
from charts.palettes import get_color, DEFAULT_PALETTE


_CMAP = LinearSegmentedColormap.from_list(
    "corr", ["#2f6fed", "#ffffff", "#dc2626"]
)


def plot_correlation_heatmap(matrix, columns, p_values=None,
                              title="Correlation matrix",
                              save_path="correlation_heatmap.png",
                              dpi=300, fmt="png", palette: str = "gms"):
    m = np.array(matrix, dtype=float)
    n = m.shape[0]

    fig, ax = plt.subplots(figsize=(max(4, 0.6 * n + 1.5),
                                     max(3.5, 0.55 * n + 1.2)))
    im = ax.imshow(m, cmap=_CMAP, vmin=-1, vmax=1, aspect="auto")

    ax.set_xticks(np.arange(n))
    ax.set_xticklabels(columns, rotation=45, ha="right", fontsize=10)
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels(columns, fontsize=10)
    ax.set_title(title, fontsize=11)

    for i in range(n):
        for j in range(n):
            v = m[i, j]
            if np.isnan(v):
                continue
            star = ""
            if p_values is not None and i != j:
                p = p_values[i][j]
                if p is not None and not np.isnan(p):
                    if p < 0.001: star = "***"
                    elif p < 0.01: star = "**"
                    elif p < 0.05: star = "*"
            color = "white" if abs(v) > 0.6 else "black"
            label = f"{v:.2f}{star}" if i != j else "1.00"
            ax.text(j, i, label, ha="center", va="center",
                    fontsize=9, color=color, fontweight="bold" if i == j else "normal")

    cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(labelsize=9)

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt)
    plt.close(fig)
    return save_path
