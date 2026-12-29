"""GmS Grouped Bars + Individual Points + Error Bars — linear / log / normalize."""
import numpy as np
import matplotlib.pyplot as plt
from scipy import stats


def _safe_colors(palette: str, n_cols: int):
    p = (palette or "gray").strip().lower()
    if p in ("gms", "gray", "grayscale", "prism", "dark", "colorblind", "auto", "none"):
        if p == "gms":
            base = ["#a94e76", "#30263b", "#c87898", "#668f83", "#f8dfe9", "#806d7c", "#bd3e55", "#b77936"]
        elif p == "dark":
            base = ["#1f2937", "#374151", "#4b5563", "#6b7280", "#9ca3af", "#d1d5db", "#111827", "#030712"]
        elif p == "colorblind":
            base = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]
        else:
            base = ["#000000", "#ffffff", "#555555", "#d9d9d9", "#8c8c8c", "#b3b3b3"]
        return [base[i % len(base)] for i in range(n_cols)]
    try:
        cmap = plt.get_cmap(p)
        return [cmap(i / max(n_cols - 1, 1)) for i in range(n_cols)]
    except Exception:
        base = ["#000000", "#ffffff", "#555555", "#d9d9d9", "#8c8c8c", "#b3b3b3"]
        return [base[i % len(base)] for i in range(n_cols)]


def plot_grouped_bar(row_labels=None, col_labels=None, table=None,
                     error_bar="sd", raw_groups=None,
                     ylabel="", xlabel="", title="",
                     save_path="grouped_bar.png", dpi=300, fmt="png",
                     palette="gray", bar_width=None, yscale="linear", ymin=None, ymax=None, ytick=None,
                     **kwargs):
    if row_labels is None:
        row_labels = ["Wk -1", "Wk 0", "Wk 1", "Wk 2"]
    if col_labels is None:
        col_labels = ["Control", "5%"]
    if table is None:
        table = np.array([[700, 13.0], [810, 8.25]])

    table = np.asarray(table, dtype=float)
    n_rows, n_cols = table.shape
    x = np.arange(n_rows)

    # ---- Y-scale handling ----
    yscale_mode = (yscale or "linear").strip().lower()
    if yscale_mode == "normalize":
        col_max = np.nanmax(np.abs(table), axis=0, keepdims=True)
        col_max[col_max == 0] = 1.0
        table = table / col_max * 100.0
        ylabel = ylabel or "% of max"
        yscale_mode = "linear"

    errs = np.zeros_like(table)
    eb_mode = (error_bar or "none").strip().lower()
    if raw_groups is not None and eb_mode in ("sd", "sem", "95ci"):
        for r in range(n_rows):
            for c in range(n_cols):
                vals = np.asarray(raw_groups[r][c], dtype=float)
                vals = vals[np.isfinite(vals)]
                if len(vals) > 1:
                    sd = np.std(vals, ddof=1)
                    sem = sd / np.sqrt(len(vals))
                    if eb_mode == "sd":
                        errs[r, c] = sd
                    elif eb_mode == "sem":
                        errs[r, c] = sem
                    elif eb_mode == "95ci":
                        t = stats.t.ppf(0.975, len(vals) - 1)
                        errs[r, c] = sem * t
        if yscale_mode == "normalize" and 'col_max' in locals():
            # table was already scaled to 0-100, so scale errs by the original column max
            # (col_max is original max; table was divided by col_max*100)
            errs = errs / col_max * 100.0

    if bar_width is None:
        bar_width = 0.85 / max(n_cols, 1)

    fig_w = 14.0
    fig_h = 8.0
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))

    colors = _safe_colors(palette, n_cols)

    for c in range(n_cols):
        offset = (c - (n_cols - 1) / 2) * bar_width
        xpos = x + offset
        ax.bar(xpos, table[:, c], width=bar_width,
               color=colors[c], edgecolor="black", linewidth=1.1,
               label=str(col_labels[c]), zorder=2)

        if eb_mode in ("sd", "sem", "95ci") and np.any(errs[:, c] > 0):
            ax.errorbar(xpos, table[:, c], yerr=errs[:, c],
                        fmt="none", ecolor="black", elinewidth=1.3,
                        capsize=4, capthick=1.3, zorder=3)

        if raw_groups is not None:
            for r in range(n_rows):
                vals = np.asarray(raw_groups[r][c], dtype=float)
                vals = vals[np.isfinite(vals)]
                if not len(vals):
                    continue
                if yscale == "normalize":
                    vals = vals / col_max[0, c] * 100.0
                jit = np.linspace(-bar_width * 0.18, bar_width * 0.18, len(vals))
                ax.scatter(xpos[r] + jit, vals, s=26, color="black", alpha=0.75,
                           edgecolor="white", linewidth=0.5, zorder=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.2)
    ax.spines["bottom"].set_linewidth(2.2)
    ax.tick_params(axis="both", width=2.0, length=6, labelsize=13)

    ax.set_xticks(x)
    ax.set_xticklabels([str(v) for v in row_labels], rotation=45, ha="right", fontsize=12)
    ax.set_ylabel(ylabel or "", fontsize=14)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=14)

    if yscale_mode == "log":
        positive = table[table > 0]
        if positive.size:
            ax.set_yscale("log")
            ax.set_ylim(max(positive.min() * 0.5, 0.0001), positive.max() * 1.5)
        else:
            ax.set_yscale("log")
    else:
        # Determine Y-axis range: user override or auto
        finite_vals = (table + errs)[np.isfinite(table + errs)]
        auto_top = float(np.max(finite_vals)) if finite_vals.size else 1.0
        if auto_top <= 0:
            auto_top = 1.0
        y_lo = float(ymin) if ymin is not None else 0.0
        y_hi = float(ymax) if ymax is not None else auto_top * 1.18
        ax.set_ylim(y_lo, y_hi)
        # Tick interval
        if ytick is not None and float(ytick) > 0:
            from matplotlib.ticker import MultipleLocator
            ax.yaxis.set_major_locator(MultipleLocator(float(ytick)))
        else:
            from matplotlib.ticker import MaxNLocator
            ax.yaxis.set_major_locator(MaxNLocator(nbins=8, steps=[1, 2, 5, 10]))

    if n_cols <= 12:
        ax.legend(loc="upper right", frameon=False, fontsize=13, handlelength=1.6)
    else:
        ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5),
                  frameon=False, fontsize=8, ncol=1)

    if title:
        ax.set_title(title, fontsize=16, pad=14)

    fig.tight_layout()
    fig.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)
    return save_path
