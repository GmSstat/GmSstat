"""
Global chart style. Every chart function imports from here.
Change once, all charts update.
"""

import matplotlib.pyplot as plt

# Color palette (GmSSTAT-like default: clean, muted)
GMS_COLORS = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B3"]
GMS_GRAY = "#333333"

def apply_gms_style():
    """Call once at app startup."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
        "font.size": 11,
        "axes.titlesize": 12,
        "axes.labelsize": 11,
        "axes.linewidth": 1.2,
        "axes.edgecolor": GMS_GRAY,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.major.width": 1.2,
        "ytick.major.width": 1.2,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "legend.frameon": False,
        "figure.dpi": 100,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "savefig.facecolor": "white",
    })

# Line weights used consistently everywhere
LINE_WEIGHT = 1.5
MARKER_SIZE = 5
ERROR_CAP_SIZE = 6
