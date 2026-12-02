"""
Contingency-table analysis for raw categorical observations
and summarized frequency counts.
"""
import numpy as np
import pandas as pd
from scipy import stats


def analyze_contingency_data(df, test_override="auto"):
    if df.shape[1] not in (2, 3):
        raise ValueError(
            "Use two categorical columns for raw observations, "
            "or three columns (Row, Column, Count) for summarized counts."
        )

    data = df.copy().dropna(how="all")

    if data.empty:
        raise ValueError("No contingency data were supplied.")

    if data.shape[1] == 2:
        data.columns = ["row", "column"]
        data["row"] = data["row"].astype("string").str.strip()
        data["column"] = data["column"].astype("string").str.strip()
        data = data.replace({"": pd.NA}).dropna(subset=["row", "column"])

        if data.empty:
            raise ValueError("No complete categorical observations were found.")

        table_df = pd.crosstab(data["row"], data["column"])
        input_format = "raw_observations"

    else:
        data.columns = ["row", "column", "count"]
        data["row"] = data["row"].astype("string").str.strip()
        data["column"] = data["column"].astype("string").str.strip()
        data["count"] = pd.to_numeric(data["count"], errors="coerce")

        blank_rows = data["row"].isna() | data["row"].eq("")
        blank_cols = data["column"].isna() | data["column"].eq("")
        blank_counts = data["count"].isna()
        completely_blank = blank_rows & blank_cols & blank_counts
        data = data.loc[~completely_blank].copy()

        if data.empty:
            raise ValueError("No contingency counts were supplied.")
        if data["row"].isna().any() or data["row"].eq("").any():
            raise ValueError("Every non-empty row needs a Row category.")
        if data["column"].isna().any() or data["column"].eq("").any():
            raise ValueError("Every non-empty row needs a Column category.")
        if data["count"].isna().any():
            raise ValueError("Count must contain valid numeric values.")
        if not np.isfinite(data["count"]).all():
            raise ValueError("Count values must be finite.")
        if (data["count"] < 0).any():
            raise ValueError("Count values cannot be negative.")
        if not np.allclose(data["count"], np.round(data["count"])):
            raise ValueError("Count values must be whole numbers, not percentages.")

        table_df = data.pivot_table(
            index="row",
            columns="column",
            values="count",
            aggfunc="sum",
            fill_value=0,
        )
        input_format = "summarized_counts"

    table_df = table_df.loc[
        table_df.sum(axis=1) > 0,
        table_df.sum(axis=0) > 0
    ]

    if table_df.shape[0] < 2 or table_df.shape[1] < 2:
        raise ValueError(
            "At least two non-empty Row categories and two non-empty "
            "Column categories are required."
        )

    table = table_df.to_numpy(dtype=np.int64)
    n = int(table.sum())

    if n <= 0:
        raise ValueError("The total count must be greater than zero.")

    rows = [str(x) for x in table_df.index]
    cols = [str(x) for x in table_df.columns]

    # Expected frequencies are calculated under independence.
    expected = stats.contingency.expected_freq(table)

    sparse_cells = int(np.sum(expected < 5))
    sparse_fraction = sparse_cells / expected.size
    has_expected_below_one = bool(np.any(expected < 1))
    chi_square_assumption_warning = (
        has_expected_below_one or sparse_fraction > 0.20
    )

    choice = (test_override or "auto").strip().lower()
    if choice in ("", "none", "auto"):
        selected = (
            "fisher_exact"
            if table.shape == (2, 2) and chi_square_assumption_warning
            else "chi_square"
        )
    elif choice in ("fisher", "fisher_exact"):
        selected = "fisher_exact"
    elif choice in ("chi_square", "chisquare"):
        selected = "chi_square"
    else:
        raise ValueError(
            "Choose Automatic, Chi-square, or Fisher's exact test."
        )

    if selected == "fisher_exact":
        if table.shape != (2, 2):
            raise ValueError("Fisher's exact test requires a 2×2 table.")

        odds_ratio, p_value = stats.fisher_exact(table)
        odds_ratio = float(odds_ratio) if np.isfinite(odds_ratio) else None

        # Cramer's V is supplied as a descriptive association measure,
        # separately from Fisher's odds ratio.
        chi2_for_effect = stats.chi2_contingency(
            table, correction=False
        ).statistic
        cramers_v = float(np.sqrt(chi2_for_effect / n))

        test_label = "Fisher's exact test"
        test_statistic = None
        statistic_label = None
        degrees_freedom = None
        effect_size = odds_ratio
        effect_type = "odds_ratio"

    else:
        chi2, p_value, dof, expected_from_test = stats.chi2_contingency(
            table,
            correction=(table.shape == (2, 2))
        )
        test_label = "Chi-square test of independence"
        test_statistic = float(chi2)
        statistic_label = "Chi-square statistic"
        degrees_freedom = int(dof)
        cramers_v = float(
            np.sqrt(chi2 / (n * (min(table.shape) - 1)))
        )
        effect_size = cramers_v
        effect_type = "cramers_v"
        odds_ratio = None

    warnings = []
    if chi_square_assumption_warning:
        warnings.append(
            f"{sparse_cells} of {expected.size} expected cells "
            f"({sparse_fraction:.1%}) are below 5"
            + ("; at least one expected cell is below 1." if has_expected_below_one else ".")
            + " The conventional Chi-square approximation may be unreliable. "
              "For a 2×2 table, Fisher's exact test is an available alternative."
        )

    if selected == "fisher_exact":
        warnings.append(
            "Fisher's exact test was used. Its reported effect measure is "
            "the odds ratio; no Chi-square statistic or Chi-square degrees "
            "of freedom are reported for this test."
        )

    return {
        "test_label": test_label,
        "test_used": selected,
        "input_format": input_format,
        "p_value": float(p_value),
        "effect_size": effect_size,
        "effect_type": effect_type,
        "cramers_v": cramers_v,
        "odds_ratio": odds_ratio,
        "test_statistic": test_statistic,
        "statistic_label": statistic_label,
        "degrees_freedom": degrees_freedom,
        "n": n,
        "table": table.tolist(),
        "row_labels": rows,
        "col_labels": cols,
        "expected_counts": expected.tolist(),
        "sparse_cells": sparse_cells,
        "expected_cells_total": int(expected.size),
        "sparse_fraction": float(sparse_fraction),
        "chi_square_assumption_warning": chi_square_assumption_warning,
        "warnings": warnings,
    }
