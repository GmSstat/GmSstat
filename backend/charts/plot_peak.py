"""
Peak plot for spectra (wavelength vs absorbance) or any 1D signal.
Detects local maxima with scipy.find_peaks, marks them with labels,
optionally shades the area under the curve.
"""
import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks
from charts.style import GMS_COLORS, LINE_WEIGHT, MARKER_SIZE
from charts.palettes import get_color, DEFAULT_PALETTE


def plot_peak(x, y, xlabel="x", ylabel="y", title="",
              peak_prominence=None,        # None = auto (10% of range, palette: str = "gms")
              peak_distance=None,          # None = auto (2% of range)
              mark_peaks=True,
              shade_area=False,
              save_path="peak.png",
              dpi=300, fmt="png"):
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    plt.subplots_adjust(left=0.12, right=0.95, top=0.9, bottom=0.15)

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    order = np.argsort(x)
    x, y = x[order], y[order]

    # main curve
    ax.plot(x, y, color=get_color(palette, 0), linewidth=LINE_WEIGHT, zorder=2)

    # auto parameters
    y_range = y.max() - y.min()
    if peak_prominence is None:
        peak_prominence = y_range * 0.10
    if peak_distance is None:
        peak_distance = max(1, int(len(x) * 0.02))

    # peak detection
    peaks, props = find_peaks(y, prominence=peak_prominence, distance=peak_distance)
    peak_x = x[peaks]
    peak_y = y[peaks]

    if mark_peaks and len(peaks) > 0:
        ax.scatter(peak_x, peak_y, color=get_color(palette, 2),
                   s=(MARKER_SIZE + 3) ** 2, zorder=4,
                   edgecolor="black", linewidth=0.8,
                   label=f"{len(peaks)} peak(s)")
        # annotate each peak
        for px, py in zip(peak_x, peak_y):
            ax.annotate(f"({px:.0f}, {py:.2f})",
                        xy=(px, py), xytext=(0, 8),
                        textcoords="offset points",
                        ha="center", fontsize=8,
                        bbox=dict(boxstyle="round,pad=0.25",
                                  facecolor="white", edgecolor="#cbd5e1",
                                  alpha=0.9))

    if shade_area:
        ax.fill_between(x, y, y.min(), color=get_color(palette, 0), alpha=0.15)

    ax.set_xlabel(xlabel, fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    if title:
        ax.set_title(title, fontsize=11)
    ax.grid(axis="y", linestyle=":", alpha=0.3)

    if mark_peaks and len(peaks) > 0:
        ax.legend(frameon=False, loc="best")

    plt.tight_layout()
    plt.savefig(save_path, dpi=dpi, format=fmt, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)

    return {
        "peaks_x": peak_x.tolist(),
        "peaks_y": peak_y.tolist(),
        "n_peaks": int(len(peaks)),
    }
