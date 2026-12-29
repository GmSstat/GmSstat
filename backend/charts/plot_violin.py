"""Violin plot with p-value and optional ymin/ymax/ytick/yscale."""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from scipy import stats

from charts.style import LINE_WEIGHT
from charts.palettes import get_color


def plot_violin(groups, ylabel="", p_value=None, save_path="violin.png",
                dpi=300, fmt="png", p_display="both", palette="gms",
                title="", xlabel="", ymin=None, ymax=None, ytick=None,
                yscale="linear"):
    names = list(groups.keys())
    if not names:
        raise ValueError("No groups are available to plot.")

    data = [np.asarray(groups[n], dtype=float) for n in names]
    data = [v[np.isfinite(v)] for v in data]

    fig, ax = plt.subplots(figsize=(max(6.0, 0.9 * len(names) + 3.5), 5.6))

    # Draw violin bodies
    parts = ax.violinplot([d if len(d) else [0] for d in data],
                          showmeans=True, showmedians=False, showextrema=False)
    for i, body in enumerate(parts["bodies"]):
        body.set_facecolor(get_color(palette, i))
        body.set_edgecolor("black")
        body.set_alpha(0.75)

    # Means as black lines
    if "cmeans" in parts:
        parts["cmeans"].set_color("black")
        parts["cmeans"].set_linewidth(LINE_WEIGHT)

    ax.set_xticks(range(1, len(names) + 1))
    ax.set_xticklabels(names, rotation=35 if len(names) > 6 else 0,
                       ha="right" if len(names) > 6 else "center")
    ax.set_ylabel(ylabel or "")
    if xlabel:
        ax.set_xlabel(xlabel)
    ax.set_title(title or "Violin plot", fontsize=13, pad=14)

    # ---- Y-scale ----
    yscale_mode = (yscale or "linear").strip().lower()

    if yscale_mode == "normalize":
        all_vals = np.concatenate([d for d in data if len(d)]) if any(len(d) for d in data) else np.array([0.0])
        mx = np.nanmax(np.abs(all_vals))
        if not np.isfinite(mx) or mx == 0:
            mx = 1.0
        ax.set_ylim(0, 100)
        yscale_mode = "linear"
    elif yscale_mode == "log":
        ax.set_yscale("log")

    # ---- Y-axis: force 0 for positive data + honor ymin/ymax/ytick ----
    all_vals = []
    for d in data:
        all_vals.extend(d.tolist())
    all_pos = bool(all_vals) and all(v >= 0 for v in all_vals)

    if yscale_mode == "log":
        positive = [v for v in all_vals if v > 0]
        if positive:
            lo = max(min(positive) * 0.5, 0.0001)
            hi = max(positive) * 2.0
            if ymin is not None:
                lo = float(ymin)
            if ymax is not None:
                hi = float(ymax)
            ax.set_ylim(lo, hi)
    else:
        lo, hi = ax.get_ylim()
        if all_pos:
            lo = 0.0
        if ymin is not None:
            lo = float(ymin)
        if ymax is not None:
            hi = float(ymax)
        elif all_pos:
            hi = hi * 1.12
        ax.set_ylim(lo, hi)

    if ytick is not None and float(ytick) > 0:
        ax.yaxis.set_major_locator(MultipleLocator(float(ytick)))

    # ---- p-value bracket ----
    if p_value is not None and len(names) == 2 and p_display != "none":
        y_lo, y_hi = ax.get_ylim()
        vis_span = y_hi - y_lo
        top_val = max([max(d) for d in data if len(d)] or [0])
        if yscale_mode == "log":
            y_base = top_val * 1.2
        else:
            y_base = top_val + vis_span * 0.06
            y_base = min(y_base, y_lo + vis_span * 0.86)
        tick = vis_span * 0.025
        bracket_top = y_base + tick

        ax.plot([1, 1, 2, 2], [y_base, bracket_top, bracket_top, y_base],
                color="black", linewidth=1.2)

        if p_display == "stars":
            lab = _stars(p_value)
        elif p_display == "exact":
            lab = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
        else:
            lab = ("p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}")
            if p_display == "both":
                lab += "  " + _stars(p_value)

        ax.text(1.5, bracket_top + vis_span * 0.015, lab,
                ha="center", va="bottom", fontsize=12)

    fig.tight_layout()
    fig.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return save_path


def _stars(p):
    if p is None:
        return ""
    if p < 0.001:
        return "***"
    if p < 0.01:
        return "**"
    if p < 0.05:
        return "*"
    return "ns"
