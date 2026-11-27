"""
Correlation matrix — Pearson (parametric) or Spearman (non-parametric).
"""
import numpy as np
import pandas as pd
from scipy import stats


def correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> dict:
    """
    Compute correlation matrix between all numeric columns.
    method: "pearson" or "spearman"
    """
    # Keep only numeric columns
    numeric = df.select_dtypes(include=[np.number]).columns.tolist()
    if len(numeric) < 2:
        raise ValueError("Need at least 2 numeric columns for correlation")

    cols = numeric
    n = len(cols)
    corr = np.zeros((n, n))
    pvals = np.zeros((n, n))

    for i in range(n):
        for j in range(n):
            if i == j:
                corr[i, j] = 1.0
                pvals[i, j] = 0.0
            else:
                x = df[cols[i]].dropna()
                y = df[cols[j]].dropna()
                # align
                common = df[[cols[i], cols[j]]].dropna()
                if len(common) < 3:
                    corr[i, j] = np.nan
                    pvals[i, j] = np.nan
                    continue
                if method == "spearman":
                    r, p = stats.spearmanr(common[cols[i]], common[cols[j]])
                else:
                    r, p = stats.pearsonr(common[cols[i]], common[cols[j]])
                corr[i, j] = r
                pvals[i, j] = p

    return {
        "method": method,
        "columns": cols,
        "matrix": corr.tolist(),
        "p_values": pvals.tolist(),
        "n": int(len(df)),
    }
