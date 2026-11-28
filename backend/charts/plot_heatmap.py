"""
Adaptive numeric heatmap for researcher-provided matrices.
Missing values remain masked; no imputation is performed.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from charts.palettes import get_color


def _palette_cmap(palette):
    if palette == "viridis":
        return plt.get_cmap("viridis")
    if palette == "gray":
        return plt.get_cmap("Greys")
    if palette == "dark":
        return plt.get_cmap("magma")
    colors = [get_color(palette, i) for i in range(5)]
    return LinearSegmentedColormap.from_list(f"gms_{palette}", colors)


def plot_heatmap(
    matrix, row_labels, col_labels, xlabel="", ylabel="", title="",
    fmt="{:.2f}", vmin=None, vmax=None, show_values=True,
    save_path="heatmap.png", palette="gms", dpi=300, file_format="png"
):
    matrix = np.asarray(matrix, dtype=float)
    if matrix.ndim != 2 or not matrix.size:
        raise ValueError("Heatmap requires a non-empty two-dimensional numeric matrix.")
    if not np.isfinite(matrix).any():
        raise ValueError("No finite numeric values are available for the heatmap.")

    n_rows, n_cols = matrix.shape
    finite = matrix[np.isfinite(matrix)]
    if vmin is None:
        vmin = float(np.min(finite))
    if vmax is None:
        vmax = float(np.max(finite))
    if vmin == vmax:
        pad = max(abs(vmin) * 0.05, 0.5)
        vmin, vmax = vmin - pad, vmax + pad

    width = min(24, max(5.0, 0.48 * n_cols + 2.2))
    height = min(24, max(3.8, 0.34 * n_rows + 1.8))
    fig, ax = plt.subplots(figsize=(width, height))
    masked = np.ma.masked_invalid(matrix)
    im = ax.imshow(masked, cmap=_palette_cmap(palette), vmin=vmin,
                   vmax=vmax, aspect="auto", interpolation="nearest")

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels([str(c) for c in col_labels],
                       rotation=60 if n_cols > 8 else 35, ha="right",
                       fontsize=max(6, min(10, 12 - n_cols * 0.15)))
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels([str(r) for r in row_labels],
                       fontsize=max(6, min(10, 11 - n_rows * 0.08)))
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title, fontsize=12, pad=12)

    if show_values and n_rows * n_cols <= 240:
        midpoint = (vmin + vmax) / 2
        for i in range(n_rows):
            for j in range(n_cols):
                value = matrix[i, j]
                if not np.isfinite(value):
                    ax.text(j, i, "NA", ha="center", va="center",
                            fontsize=7, color="#555555")
                else:
                    color = "white" if (value - midpoint) * (vmax - vmin) > 0 else "black"
                    ax.text(j, i, fmt.format(value), ha="center", va="center",
                            fontsize=max(6, min(9, 10 - n_cols * 0.08)), color=color)

    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.025)
    cbar.ax.tick_params(labelsize=8)
    fig.tight_layout()
    fig.savefig(save_path, dpi=dpi, format=file_format,
                bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return save_path
