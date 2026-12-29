"""Adaptive mean bar chart: error bars (SD/SEM/95CI), Y-scale (linear/log/normalize),
Y-axis min/max/tick, p-value bracket placed safely above the tallest bar+error."""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator, MaxNLocator

from charts.style import LINE_WEIGHT, ERROR_CAP_SIZE
from charts.error_bars import compute_error
from charts.palettes import get_color


def plot_simple_bar(groups, ylabel="", error_type="sem", p_value=None,
                    save_path="simple_bar.png", dpi=300, fmt="png",
                    p_display="both", ymin=None, ymax=None, ytick=None,
                    title=None, xlabel=None, palette="gms",
                    yscale="linear"):
    labels = list(groups.keys())
    if not labels:
        raise ValueError("No groups are available to plot.")

    values = [np.asarray(groups[g], dtype=float) for g in labels]
    values = [v[np.isfinite(v)] for v in values]
    means = [float(np.mean(v)) if len(v) else np.nan for v in values]
    errs = [float(compute_error(v, error_type)) if len(v) else 0.0 for v in values]

    width = min(20, max(5.5, 0.62 * len(labels) + 2.5))
    fig, ax = plt.subplots(figsize=(width, 5.6))
    x = np.arange(len(labels))

    # ---- Y-axis scale: normalize BEFORE drawing bars ----
    yscale_mode = (yscale or "linear").strip().lower()
    if yscale_mode == "normalize":
        col_max = np.nanmax(np.abs(np.array(means, dtype=float)))
        if not np.isfinite(col_max) or col_max == 0:
            col_max = 1.0
        means = [m / col_max * 100.0 if np.isfinite(m) else np.nan for m in means]
        errs = [e / col_max * 100.0 for e in errs]
        ylabel = ylabel or "% of max"
        yscale_mode = "linear"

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
    ax.set_title(title or f"Mean ± {error_type.upper()}", fontsize=13, pad=14)

    # ---- Y-axis scale ----


    # Compute low/high strictly from the (possibly normalized) means and errs
    lows = [m - e for m, e in zip(means, errs) if np.isfinite(m)]
    highs = [m + e for m, e in zip(means, errs) if np.isfinite(m)]
    data_low = min(lows + [0.0]) if lows else 0.0
    data_high = max(highs + [0.0]) if highs else 1.0
    span = max(data_high - data_low, abs(data_high) * 0.1, 1.0)

    all_positive = all(float(np.min(v)) >= 0 for v in values if len(v))
    if all_positive:
        lower = 0.0
    else:
        lower = data_low - span * 0.08
    upper = data_high + span * 0.12

    if yscale_mode == "log":
        ax.set_yscale("log")
        positive = [h for h in highs if h > 0]
        if positive:
            ax.set_ylim(max(min(positive) * 0.5, 0.0001), max(positive) * 2.0)
    else:
        if ymin is not None:
            lower = float(ymin)
        if ymax is not None:
            upper = float(ymax)

        # Reserve headroom for p-value bracket + text
        if p_value is not None and len(labels) == 2 and p_display != "none":
            upper = max(upper, data_high * 1.28 if data_high > 0 else 1.28)

        ax.set_ylim(lower, upper)

        if ytick is not None and float(ytick) > 0:
            ax.yaxis.set_major_locator(MultipleLocator(float(ytick)))
        else:
            ax.yaxis.set_major_locator(MaxNLocator(nbins=8, steps=[1, 2, 5, 10]))

    # ---- p-value bracket above the tallest bar + error bar ----
    if p_value is not None and len(labels) == 2 and p_display != "none":
        y_lo, y_hi = ax.get_ylim()
        vis_span = y_hi - y_lo
        top_val = max(highs) if highs else data_high

        if yscale_mode == "log":
            y_base = top_val * 1.2
        else:
            # Bracket at 78% of visible range, never lower than tallest bar + 6%
            min_base = top_val + vis_span * 0.06
            target_base = y_lo + vis_span * 0.78
            y_base = max(min_base, target_base)
            y_base = min(y_base, y_lo + vis_span * 0.86)

        tick = vis_span * 0.03
        bracket_top = y_base + tick

        ax.plot([0, 0, 1, 1], [y_base, bracket_top, bracket_top, y_base],
                color="black", linewidth=1.2)

        if p_display == "stars":
            lab = _stars(p_value)
        elif p_display == "exact":
            lab = "p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}"
        else:
            lab = ("p < 0.001" if p_value < 0.001 else f"p = {p_value:.3f}")
            if p_display == "both":
                lab += "  " + _stars(p_value)

        ax.text(0.5, bracket_top + vis_span * 0.015, lab,
                ha="center", va="bottom", fontsize=12)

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
