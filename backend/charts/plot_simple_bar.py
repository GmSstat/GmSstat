"""
Simple bar chart: mean per group with SD or SEM error bars.
Supports custom title, xlabel, ylabel, error bars, and p-value display.
"""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_GRAY, LINE_WEIGHT, ERROR_CAP_SIZE
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_simple_bar(
    groups,
    ylabel="",
    error_type="sem",
    p_value=None,
    save_path="simple_bar.png",
    dpi=300,
    fmt="png",
    p_display="both",
    ymin=None,
    ymax=None,
    title=None,
    xlabel=None,
    palette="gms",
):
    """
    Draw a mean ± SEM/SD/CI bar chart.

    Args:
        groups: dict {"GroupName": [values...]}
        ylabel: Y-axis label (falls back to "")
        error_type: "sd" | "sem" | "95ci"
        p_value: p-value for the significance bracket (optional)
        save_path: file path to save
        dpi: 72–1200
        fmt: "png" | "pdf" | "svg" | "tiff" | "eps"
        p_display: "both" | "stars" | "exact" | "none"
        ymin, ymax: force axis limits (optional)
        title: chart title (optional)
        xlabel: X-axis label (optional)
    """
    fig, ax = plt.subplots(figsize=(5, 4))
    plt.subplots_adjust(left=0.15, right=0.95, top=0.88, bottom=0.18)

    labels = list(groups.keys())
    means, errs = [], []
    for g in labels:
        vals = np.asarray(groups[g], dtype=float)
        vals = vals[~np.isnan(vals)]
        n = len(vals)
        m = float(np.mean(vals)) if n else 0
        sd = float(np.std(vals, ddof=1)) if n > 1 else 0
        sem = sd / np.sqrt(n) if n > 0 else 0
        if error_type == "sd":
            err = sd
        elif error_type == "95ci":
            err = sem * 1.96 if n > 1 else 0
        else:
            err = sem
        means.append(m)
        errs.append(err)

    x = np.arange(len(labels))
    for i, (m, e) in enumerate(zip(means, errs)):
        ax.bar(
            i, m, width=0.6,
            color=_palette_color(palette, i),
            edgecolor="black", linewidth=0.8, alpha=0.85,
        )
        ax.errorbar(
            i, m, yerr=e, fmt="none", ecolor="black",
            capsize=ERROR_CAP_SIZE, linewidth=LINE_WEIGHT,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylabel(ylabel if ylabel else "", fontsize=11)

    if xlabel:
        ax.set_xlabel(xlabel, fontsize=11)

    if ymin is not None:
        ax.set_ylim(bottom=ymin, top=ymax if ymax is not None else max(means) * 1.25)
    else:
        ax.set_ylim(bottom=0, top=max(means) * 1.25 if means else 1)

    ax.set_title(
        title if title else f"Mean ± {error_type.upper()}",
        fontsize=11,
    )

    # Draw full box (GmSSTAT style)
    ax.spines["top"].set_visible(True)
    ax.spines["right"].set_visible(True)
    ax.spines["top"].set_linewidth(1.2)
    ax.spines["right"].set_linewidth(1.2)

    # Significance bracket
    if p_value is not None and len(labels) == 2:
        top = max(m + e for m, e in zip(means, errs))
        span = max(means) if max(means) > 0 else 1
        # Place the bracket ABOVE the tallest bar, with margin
        y_bracket = top + span * 0.08
        y_text = y_bracket + span * 0.02
        
        ax.plot([0, 0, 1, 1], [y_bracket, y_bracket, y_bracket, y_bracket],
                color="black", linewidth=1.2)
        ax.plot([0, 0], [y_bracket - span * 0.02, y_bracket],
                color="black", linewidth=1.2)
        ax.plot([1, 1], [y_bracket - span * 0.02, y_bracket],
                color="black", linewidth=1.2)
        
        if p_display == "stars":
            label = _stars(p_value)
        elif p_display == "exact":
            label = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
        elif p_display == "none":
            label = ""
        else:
            base = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
            label = base + "  " + _stars(p_value)
        if label:
            ax.text(0.5, y_text, label, ha="center", va="bottom", fontsize=10)
        
        # Extend ylim to make room so bracket isn't clipped by title
        ax.set_ylim(top=y_bracket + span * 0.15)

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    return save_path


def _stars(p):
    if p is None: return ""
    if p < 0.001: return "***"
    if p < 0.01: return "**"
    if p < 0.05: return "*"
    return "ns"


# ── Palette support ──────────────────────────────────────────




_PALETTES = {
    "gms":        ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3"],
    "viridis":    ["#440154", "#31688E", "#35B779", "#FDE725", "#90D743"],
    "colorblind": ["#0173B2", "#DE8F05", "#029E73", "#D55E00", "#CC78BC"],
    "gray":       ["#222222", "#555555", "#777777", "#999999", "#BBBBBB"],
    "dark":       ["#00D9FF", "#FF6B6B", "#4ECDC4", "#FFE66D", "#A8E6CF"],
}

def _palette_color(palette, i):
    colors = _PALETTES.get(palette or "gms", _PALETTES["gms"])
    return colors[i % len(colors)]
