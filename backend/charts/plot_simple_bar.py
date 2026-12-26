"""Adaptive mean chart with researcher-selected error bars."""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import LINE_WEIGHT, ERROR_CAP_SIZE
from charts.error_bars import compute_error
from charts.palettes import get_color


def plot_simple_bar(groups, ylabel="", error_type="sem", p_value=None,
                   save_path="simple_bar.png", dpi=300, fmt="png",
                   p_display="both", ymin=None, ymax=None, title=None,
                   xlabel=None, palette="gms"):
    labels = list(groups.keys())
    if not labels:
        raise ValueError("No groups are available to plot.")
    values = [np.asarray(groups[g], dtype=float) for g in labels]
    values = [v[np.isfinite(v)] for v in values]
    means = [float(np.mean(v)) if len(v) else np.nan for v in values]
    errs = [float(compute_error(v, error_type)) if len(v) else 0.0 for v in values]
    width = min(20, max(5.5, 0.62 * len(labels) + 2.5))
    fig, ax = plt.subplots(figsize=(width, 4.8))
    x = np.arange(len(labels))
    for i, (mean, err) in enumerate(zip(means, errs)):
        if not np.isfinite(mean):
            continue
        ax.bar(i, mean, width=0.62, color=get_color(palette, i),
               edgecolor="black", linewidth=0.8, alpha=0.88)
        ax.errorbar(i, mean, yerr=err, fmt="none", ecolor="black",
                    capsize=ERROR_CAP_SIZE, linewidth=LINE_WEIGHT, zorder=3)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=35 if len(labels) > 6 else 0,
                       ha="right" if len(labels) > 6 else "center")
    ax.set_ylabel(ylabel or "")
    if xlabel:
        ax.set_xlabel(xlabel)
    ax.set_title(title or f"Mean ± {error_type.upper()}", fontsize=11, pad=12)

    lows = [m - e for m, e in zip(means, errs) if np.isfinite(m)]
    highs = [m + e for m, e in zip(means, errs) if np.isfinite(m)]
    raw = (np.concatenate([v for v in values if len(v)])
           if any(len(v) for v in values) else np.array([0.0]))
    data_low = min(float(np.min(raw)), min(lows, default=0.0))
    data_high = max(float(np.max(raw)), max(highs, default=0.0))
    span = max(data_high - data_low, abs(data_high) * 0.1, 1.0)

    lower = data_low - span * 0.08
    upper = data_high + span * 0.12
    if ymin is not None:
        lower = min(float(ymin), lower)
    if ymax is not None:
        upper = max(float(ymax), upper)
    all_positive = all(float(np.min(v)) >= 0 for v in values if len(v))
    if all_positive and lower < 0:
        lower = 0.0

    if p_value is not None and len(labels) == 2 and p_display != "none":
        y = data_high + span * 0.08
        tick = span * 0.025
        ax.plot([0, 0, 1, 1], [y, y + tick, y + tick, y],
                color="black", linewidth=1.2)
        if p_display == "stars":
            lab = _stars(p_value)
        elif p_display == "exact":
            lab = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
        else:
            lab = ("p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}")
            if p_display == "both":
                lab += "  " + _stars(p_value)
        ax.text(0.5, y + tick * 1.2, lab, ha="center", va="bottom", fontsize=10)
        upper = max(upper, y + tick * 3)

    ax.set_ylim(lower, upper)
    ax.spines["top"].set_visible(True)
    ax.spines["right"].set_visible(True)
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
