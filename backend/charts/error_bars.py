"""
Compute error bar values: SD, SEM, 95% CI, IQR.
"""

import numpy as np
from scipy import stats


def compute_error(values: np.ndarray, error_type: str) -> float:
    """
    values: 1D array of numeric data for one group.
    error_type: "sd" | "sem" | "95ci" | "iqr"
    Returns the half-width to draw as an error bar.
    """
    n = len(values)
    if n < 2:
        return 0.0

    if error_type == "sd":
        if n < 3:
            return float(stats.sem(values))
        return float(np.std(values, ddof=1))
    elif error_type == "sem":
        return float(stats.sem(values))
    elif error_type == "95ci":
        if n < 3:
            return float(stats.sem(values))
        se = stats.sem(values)
        t_crit = stats.t.ppf(0.975, df=n - 1)
        return float(se * t_crit)
    elif error_type == "iqr":
        q1, q3 = np.percentile(values, [25, 75])
        return float((q3 - q1) / 2)
    else:
        raise ValueError(f"Unknown error type: {error_type}")


def compute_error_from_summary(mean, std, n, error_type: str) -> float:
    """Same as above but from summary stats (useful when raw data unavailable)."""
    if n < 2:
        return 0.0
    if error_type == "sd":
        if n < 3:
            return float(std / np.sqrt(n))
        return float(std)
    elif error_type == "sem":
        return float(std / np.sqrt(n))
    elif error_type == "95ci":
        if n < 3:
            return float(std / np.sqrt(n))
        t_crit = stats.t.ppf(0.975, df=n - 1)
        return float((std / np.sqrt(n)) * t_crit)
    else:
        raise ValueError(f"Cannot compute {error_type} from summary stats.")
