"""Adaptive mean/error-bar plus individual-observation plot."""
import numpy as np
import matplotlib.pyplot as plt
from charts.style import GMS_GRAY, LINE_WEIGHT, MARKER_SIZE, ERROR_CAP_SIZE
from charts.error_bars import compute_error
from charts.palettes import get_color


def plot_column_scatter(groups, ylabel, error_bar="95ci", p_value=None,
                        save_path="column_scatter.png", dpi=300, fmt="png",
                        p_display="both", palette="gms", yscale="linear", title="", xlabel=""):
    names = list(groups.keys())
    if not names:
        raise ValueError("No groups are available to plot.")
    data = [np.asarray(groups[name], dtype=float) for name in names]
    data = [v[np.isfinite(v)] for v in data]
    means, errors = [], []
    for vals in data:
        if not len(vals):
            means.append(np.nan)
            errors.append(0.0)
        else:
            means.append(float(np.mean(vals)))
            errors.append(float(compute_error(vals, error_bar)))

    width = min(20, max(5.5, 0.62 * len(names) + 2.5))
    fig, ax = plt.subplots(figsize=(width, 5))

    # Y-scale handling
    _yscale_mode = (yscale or "linear").strip().lower()
    if _yscale_mode == "log":
        ax.set_yscale("log")
    elif _yscale_mode == "normalize":
        # normalize all group values to 0-100%
        _max_all = max((max(g) if g else 0) for g in groups_data.values()) if groups_data else 1
        if _max_all > 0:
            groups_data = {k: [v / _max_all * 100 for v in vals] for k, vals in groups_data.items()}
    x = np.arange(len(names))
    for i, vals in enumerate(data):
        if not len(vals):
            continue
        ax.bar(i, means[i], width=0.58, color="white",
               edgecolor="black", linewidth=LINE_WEIGHT, zorder=2)
        rng = np.random.default_rng(42 + i)
        jitter = rng.uniform(-0.13, 0.13, size=len(vals))
        ax.scatter(np.full(len(vals), i) + jitter, vals,
                   color=get_color(palette, i), s=MARKER_SIZE ** 2,
                   alpha=0.75, edgecolor="black", linewidth=0.3, zorder=3)

    ax.errorbar(x, means, yerr=errors, fmt="none", ecolor="black",
                capsize=ERROR_CAP_SIZE, linewidth=LINE_WEIGHT, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=35 if len(names) > 6 else 0,
                       ha="right" if len(names) > 6 else "center")
    ax.set_ylabel(ylabel or "")
    ax.set_xlabel(xlabel or "")
    ax.set_title(title or f"Mean with { _error_label(error_bar) }", fontsize=11, pad=12)

    finite_values = np.concatenate([v for v in data if len(v)]) if any(len(v) for v in data) else np.array([0.0])
    lower = min(float(np.min(finite_values)), min((m-e for m,e in zip(means,errors) if np.isfinite(m)), default=0))
    upper = max(float(np.max(finite_values)), max((m+e for m,e in zip(means,errors) if np.isfinite(m)), default=0))
    span = max(upper - lower, abs(upper) * 0.1, 1.0)
    if p_value is not None and len(names) == 2:
        _add_p_bracket(ax, x, upper, span, p_value, p_display)
        upper += span * 0.30
    ax.set_ylim(lower - span * 0.08, upper + span * 0.08)
    fig.tight_layout()
    fig.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return save_path


def _error_label(error_bar):
    return {"sd": "SD", "sem": "SEM", "95ci": "95% CI", "iqr": "IQR"}.get(error_bar, error_bar)


def _add_p_bracket(ax, x_positions, highest, span, p_value, p_display="both"):
    if p_display == "none":
        return
    y = highest + span * 0.08
    tick = span * 0.025
    ax.plot([x_positions[0], x_positions[0], x_positions[1], x_positions[1]],
            [y, y + tick, y + tick, y], color="black", linewidth=LINE_WEIGHT)
    label = _format_p(p_value)
    if p_display == "stars":
        label = _stars(p_value)
    elif p_display == "both":
        label += "  " + _stars(p_value)
    ax.text(np.mean(x_positions), y + tick * 1.2, label,
            ha="center", va="bottom", fontsize=10)


def _format_p(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def _stars(p):
    if p is None: return ""
    if p < 0.001: return "***"
    if p < 0.01: return "**"
    if p < 0.05: return "*"
    return "ns"
