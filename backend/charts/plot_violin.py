"""
GmSSTAT-style violin plot — shows the full distribution shape.
"""
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats as st
from charts.style import GMS_COLORS, GMS_GRAY, LINE_WEIGHT
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_violin(groups, ylabel, p_value=None, save_path="violin.png",
                dpi=300, fmt="png", p_display="both", palette: str = "gms"):
    fig, ax = plt.subplots(figsize=(4.5, 4))
    names = list(groups.keys())
    data = [np.asarray(groups[n], dtype=float) for n in names]

    parts = ax.violinplot(
        data, positions=range(len(names)), widths=0.7,
        showmeans=False, showmedians=True, showextrema=False,
    )
    for i, pc in enumerate(parts["bodies"]):
        pc.set_facecolor(get_color(palette, i))
        pc.set_alpha(0.5)
        pc.set_edgecolor("black")
        pc.set_linewidth(0.8)

    parts["cmedians"].set_color("black")
    parts["cmedians"].set_linewidth(LINE_WEIGHT)

    rng = np.random.default_rng(42)
    for i, vals in enumerate(data):
        jitter = rng.uniform(-0.08, 0.08, size=len(vals))
        ax.scatter(np.full(len(vals), i) + jitter, vals,
                   color="black", s=8, alpha=0.5, zorder=3)

    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names)
    ax.set_ylabel(ylabel)

    if p_value is not None and len(names) == 2:
        _add_p_bracket(ax, data, p_value, p_display)

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt)
    plt.close(fig)
    return save_path


def _add_p_bracket(ax, data, p_value, p_display="both"):
    top = max(np.percentile(v, 95) for v in data)
    span = max(v.max() for v in data) - min(v.min() for v in data)
    y = top + span * 0.1
    tick = span * 0.02
    ax.plot([0, 0, 1, 1], [y - tick, y, y, y - tick], color="black", linewidth=LINE_WEIGHT)

    if p_display == "none": return
    if p_display == "stars": label = _stars(p_value)
    elif p_display == "exact": label = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
    else: label = ("p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}") + "  " + _stars(p_value)

    ax.text(0.5, y + span * 0.02, label, ha="center", va="bottom", fontsize=10)
    ax.set_ylim(top=top + span * 0.3)


def _stars(p):
    if p is None: return ""
    if p < 0.001: return "***"
    if p < 0.01: return "**"
    if p < 0.05: return "*"
    return "ns"
