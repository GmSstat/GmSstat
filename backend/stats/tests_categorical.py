"""
Categorical tests: chi-square, Fisher's exact, McNemar, chi-square trend.
All use scipy.stats; no pingouin dependency here.
"""

import numpy as np
import pandas as pd
from scipy import stats


def _contingency(df: pd.DataFrame, row_col: str, col_col: str) -> tuple[np.ndarray, list, list]:
    """Build a contingency table from two categorical columns."""
    ct = pd.crosstab(df[row_col], df[col_col])
    return ct.values, list(ct.index), list(ct.columns)


def run_categorical_test(df: pd.DataFrame, group: str, outcome: str,
                         test_name: str) -> dict:
    """Dispatch based on rule_engine's chosen categorical test."""
    table, rows, cols = _contingency(df, group, outcome)
    n = int(table.sum())

    if test_name in ("fisher_exact", "chi_square"):
        # 2x2 → Fisher if small cells; R×C → chi-square
        if table.shape == (2, 2):
            # scipy: OR for cell (0,0) = (a*d)/(b*c) where
            #   a=table[0,0], b=table[0,1], c=table[1,0], d=table[1,1]
            # "Column 0" vs "Column 1" is which outcome you consider the event.
            odds, p = stats.fisher_exact(table)

            # a/b : odds of col0 vs col1 for row0
            # c/d : odds of col0 vs col1 for row1
            a, b, c, d = int(table[0,0]), int(table[0,1]), int(table[1,0]), int(table[1,1])

            # Odds ratio for "col0" as the event (row0 vs row1):
            #   (a/b) / (c/d) = (a*d) / (b*c)
            or_col0 = (a * d) / (b * c) if (b > 0 and c > 0) else None
            # Odds ratio for "col1" as the event (row0 vs row1):
            #   (b/a) / (d/c) = (b*c) / (a*d)
            or_col1 = (b * c) / (a * d) if (a > 0 and d > 0) else None

            # Report both, with a plain-English direction string.
            direction_parts = []
            if or_col0 is not None:
                direction_parts.append(
                    f"{rows[0]} vs {rows[1]} for '{cols[0]}': OR = {or_col0:.2f}"
                )
            if or_col1 is not None:
                direction_parts.append(
                    f"{rows[0]} vs {rows[1]} for '{cols[1]}': OR = {or_col1:.2f}"
                )
            direction = " | ".join(direction_parts)

            # Primary display: whichever direction has OR >= 1 (so it reads as "X× higher odds")
            primary_or = None
            if or_col0 is not None and or_col1 is not None:
                primary_or = max(or_col0, or_col1)
            elif or_col0 is not None:
                primary_or = or_col0
            elif or_col1 is not None:
                primary_or = or_col1

            return {
                "test_label": "Fisher's exact test",
                "p_value": float(p),
                "effect_size": float(primary_or) if primary_or is not None else None,
                "effect_type": "odds_ratio",
                "effect_direction": direction,
                "odds_ratio_col0": float(or_col0) if or_col0 is not None else None,
                "odds_ratio_col1": float(or_col1) if or_col1 is not None else None,
                "event_labels": {"col0": str(cols[0]), "col1": str(cols[1])},
                "ci_95": None,
                "n": n,
                "table": table.tolist(),
                "row_labels": rows,
                "col_labels": cols,
            }
        chi2, p, dof, _ = stats.chi2_contingency(table, correction=False)
        cramers_v = _cramers_v(table, chi2)
        return {
            "test_label": "Chi-square test",
            "p_value": float(p),
            "effect_size": float(cramers_v),
            "effect_type": "cramers_v",
            "ci_95": None,
            "n": n,
            "table": table.tolist(),
            "row_labels": rows,
            "col_labels": cols,
            "chi2": float(chi2),
            "dof": int(dof),
        }

    if test_name == "mcnemar":
        # Requires a paired 2x2 table
        if table.shape != (2, 2):
            raise ValueError("McNemar requires a 2×2 paired table")
        b, c = int(table[0, 1]), int(table[1, 0])
        # Exact binomial for small discordant pairs, chi-square otherwise
        if b + c < 25:
            p = float(stats.binomtest(b, b + c, 0.5).pvalue)
        else:
            chi2 = (abs(b - c) - 1) ** 2 / (b + c)
            p = float(1 - stats.chi2.cdf(chi2, df=1))
        return {
            "test_label": "McNemar's test",
            "p_value": p,
            "effect_size": float(b - c),
            "effect_type": "mcnemar_diff",
            "ci_95": None,
            "n": n,
            "table": table.tolist(),
            "row_labels": rows,
            "col_labels": cols,
        }

    raise ValueError(f"Unknown categorical test: {test_name}")


def _cramers_v(table: np.ndarray, chi2: float) -> float:
    n = table.sum()
    k = min(table.shape) - 1
    return float(np.sqrt(chi2 / (n * k))) if n > 0 and k > 0 else 0.0
