"""
Kaplan-Meier survival curves with at-risk table.
"""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_COLORS, LINE_WEIGHT
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_kaplan_meier(curves, groups, p_value=None,
                       save_path="kaplan_meier.png",
                       dpi=300, fmt="png", p_display="both", palette: str = "gms"):
    fig, ax = plt.subplots(figsize=(6, 4.5))
    plt.subplots_adjust(left=0.13, right=0.95, top=0.9, bottom=0.2)

    for i, g in enumerate(groups):
        c = curves[g]
        ax.step(c["times"], c["survival"],
                where="post", label=f"{g} (n={c['n']})",
                color=get_color(palette, i),
                linewidth=LINE_WEIGHT)

    ax.set_xlabel("Time", fontsize=11)
    ax.set_ylabel("Survival probability", fontsize=11)
    ax.set_ylim(0, 1.05)
    ax.set_xlim(left=0)
    ax.grid(axis="y", linestyle=":", alpha=0.3)
    ax.legend(frameon=False, loc="upper right")

    if p_value is not None:
        if p_display == "stars":
            label = _stars(p_value)
        elif p_display == "exact":
            label = f"log-rank p = {p_value:.4f}"
        else:
            label = f"log-rank p = {p_value:.4f}  {_stars(p_value)}"
        ax.text(0.02, 0.05, label, transform=ax.transAxes,
                fontsize=10, bbox=dict(boxstyle="round,pad=0.4",
                                       facecolor="white", edgecolor="#e3e7ec"))

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return save_path


def _stars(p):
    if p is None: return ""
    if p < 0.001: return "***"
    if p < 0.01:  return "**"
    if p < 0.05:  return "*"
    return "ns"
