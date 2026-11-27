"""
Auto-detect data shape from a raw DataFrame, then feed into the rule engine.
User pastes values, we infer: data type, n groups, paired/unpaired,
normality, equal variance.
"""

import pandas as pd
import numpy as np
from scipy import stats


def infer_columns(df: pd.DataFrame) -> dict:
    """
    Look at each column and classify it.
    Returns: {col_name: "numeric" | "categorical" | "id_like"}
    """
    kinds = {}
    for c in df.columns:
        s = df[c]
        if pd.api.types.is_numeric_dtype(s):
            # If it's integer and unique per row, it's probably an ID
            if s.nunique() == len(s) and s.dtype.kind in "iu":
                kinds[c] = "id_like"
            else:
                kinds[c] = "numeric"
        else:
            kinds[c] = "categorical"
    return kinds


def detect_design(df: pd.DataFrame) -> dict:
    """
    Given a long-format dataframe, infer:
        - outcome_col: numeric column with the most variability
        - group_col: categorical column with 2-10 unique values
        - paired: True if there's a repeated-measures pattern
        - n_groups: number of unique group values
        - data_type: "continuous" | "binary"
    """
    kinds = infer_columns(df)
    numeric = [c for c, k in kinds.items() if k == "numeric"]
    categorical = [c for c, k in kinds.items() if k == "categorical"]

    if not categorical:
        # No categorical column — check if there are 2+ numeric columns.
        # If so, fall back to correlation / regression mode.
        if len(numeric) >= 2:
            return {
                "outcome_col": numeric[0],
                "group_col": None,
                "n_groups": 0,
                "paired": False,
                "data_type": "no_group",
                "columns": kinds,
            }
        raise ValueError(
            "Only one numeric column found. GmSSTAT needs either "
            "(1) a categorical group column for group comparisons, "
            "(2) two numeric columns for correlation/regression, "
            "or (3) a time+event column pair for survival. "
            "Available columns: " + str(list(kinds.keys()))
        )

    # ----- CASE 1: binary outcome, both columns categorical -----
    # If there is no numeric outcome AND at least two categorical columns
    # where one has exactly 2 unique values, treat it as categorical analysis.
    if not numeric:
        # All we have are categorical columns. We need at least 2.
        viable = [c for c in categorical if 2 <= df[c].nunique() <= 10]
        if len(viable) < 2:
            raise ValueError(
                "Could not infer binary outcome + group column. "
                f"Columns: {kinds}. Need at least two categorical columns with 2-10 levels."
            )
        # Heuristic: the first viable column is the group (independent variable),
        # the last viable column is the outcome (dependent variable).
        # If exactly one column has 2 levels and others have more, prefer the 2-level one
        # as the outcome (that's the usual clinical setup: treatment vs binary outcome).
        group_col = viable[0]
        outcome_col = viable[-1]

        # If one of them is a 2-level column and the other has more, keep as-is.
        # If both are 2-level, group = first, outcome = last, as set above.

        data_type = "binary"
        n_groups = df[group_col].nunique()
        # Paired design: needs an ID column where each subject appears n_groups times
        # (once per treatment level). A 2-level treatment column is NOT evidence of pairing.
        paired = False
        for c, k in kinds.items():
            if k == "id_like":
                n_unique = df[c].nunique()
                # paired iff each subject contributes more than 1 row,
                # and the count exactly matches the number of groups
                if n_unique < len(df) and n_unique * n_groups == len(df):
                    paired = True
                    break
        return {
            "outcome_col": outcome_col,
            "group_col": group_col,
            "n_groups": n_groups,
            "paired": paired,
            "data_type": data_type,
            "columns": kinds,
        }

    # ----- CASE 2: continuous outcome (original logic) -----
    outcome_col = max(numeric, key=lambda c: df[c].var())
    viable_groups = [c for c in categorical if 2 <= df[c].nunique() <= 10]
    if not viable_groups:
        raise ValueError("No categorical group column with 2-10 levels.")
    group_col = viable_groups[0]

    n_groups = df[group_col].nunique()

    # Detect paired: only an ID column whose repetition count matches n_groups counts.
    paired = False
    for c, k in kinds.items():
        if k == "id_like":
            n_unique = df[c].nunique()
            if n_unique < len(df) and n_unique * n_groups == len(df):
                paired = True
                break

    # Detect binary outcome: numeric with only two unique values
    data_type = "continuous"
    if df[outcome_col].nunique() == 2:
        data_type = "binary"

    # Detect survival by column name heuristic (time + event)
    lower_cols = [c.lower() for c in df.columns]
    if any("time" in c for c in lower_cols) and any(
        ("event" in c or "status" in c or "dead" in c or "censor" in c)
        for c in lower_cols
    ):
        data_type = "survival"

    return {
        "outcome_col": outcome_col,
        "group_col": group_col,
        "n_groups": n_groups,
        "paired": paired,
        "data_type": data_type,
        "columns": kinds,
    }


def check_assumptions(df: pd.DataFrame, outcome_col: str, group_col: str, data_type: str = "continuous") -> dict:
    """
    Run normality and equal-variance checks. Return flags usable by select_test().
    Large sample override: if n > 5000, skip normality test.
    """
    n = len(df)
    groups = df[group_col].unique()

    # Categorical data: normality and equal-variance don't apply
    if data_type == "binary":
        return {
            "n": n,
            "normal": None,
            "equal_var": None,
            "large_sample_override": n > 5000,
        }

    # Normality per group (Shapiro-Wilk) — but only if n is small enough
    normal = None
    if n <= 5000:
        normal = True
        for g in groups:
            sub = df[df[group_col] == g][outcome_col].dropna()
            if len(sub) < 3:
                continue
            try:
                _, p = stats.shapiro(sub)
                if p < 0.05:
                    normal = False
                    break
            except Exception:
                pass

    # Equal variance across groups (Levene)
    equal_var = None
    if len(groups) >= 2:
        samples = [df[df[group_col] == g][outcome_col].dropna().values for g in groups]
        samples = [s for s in samples if len(s) >= 2]
        if len(samples) >= 2:
            try:
                _, p_lev = stats.levene(*samples)
                equal_var = bool(p_lev >= 0.05)
            except Exception:
                pass

    return {
        "n": n,
        "normal": normal,
        "equal_var": equal_var,
        "large_sample_override": n > 5000,
    }
