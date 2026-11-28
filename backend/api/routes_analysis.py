"""
Analyze endpoints with DB persistence.
POST /analyze        — manual column selection
POST /inspect        — data inspector
POST /suggest        — GmS Buddy suggestions
POST /feedback       — AI feedback
Every run is saved to starstat.db.
"""

import uuid
import json
import numpy as np
import pandas as pd
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from core.rule_engine import select_test, TestDecision
from core.auto_detect import detect_design, check_assumptions
from core.file_reader import read_any
from stats.tests_continuous import run_continuous_test
from stats.tests_categorical import run_categorical_test
from charts.style import apply_gms_style
from charts.style_spec import StyleSpec
from charts.dispatcher import dispatch_chart
router = APIRouter()


def _to_bool(v) -> bool:
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() in {"1", "true", "yes", "on", "t"}


def _make_chart(df, outcome_col, group_col, error_bar, p_value, n_groups,
                plot_type="column_scatter", style=None):
    return dispatch_chart(
        df=df,
        outcome_col=outcome_col,
        group_col=group_col,
        plot_type=plot_type,
        p_value=p_value,
        n_groups=n_groups,
        style=style,
    )


# ══════════════════════════════════════════════════════════════
# /analyze
# ══════════════════════════════════════════════════════════════
@router.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    outcome_col: str = Form(...),
    group_col: str = Form(...),
    data_type: str = Form("continuous"),
    n_groups: str = Form(...),
    paired: str = Form("false"),
    error_bar: str = Form(""),
    style_json: str = Form(""),
    test_override: str = Form("auto"),
):
    try:
        n_groups_i = int(n_groups)
    except ValueError:
        raise HTTPException(400, f"n_groups must be int, got {n_groups!r}")
    paired_b = _to_bool(paired)

    try:
        style = StyleSpec(**json.loads(style_json)) if style_json else None
    except Exception as e:
        raise HTTPException(400, f"Invalid style_json: {e}")

    try:
        raw = file.file.read()
        df = read_any(raw, file.filename or "upload.csv")
    except Exception as e:
        raise HTTPException(400, f"File parse error: {e}")

    for col in (outcome_col, group_col):
        if col not in df.columns:
            raise HTTPException(400, f"Column '{col}' not in {list(df.columns)}")

    n = len(df)

    if test_override != "auto":
        decision = TestDecision(
            test=test_override, label=test_override, error_bar="95ci",
            plot="column_scatter", reason="User manually selected this test.",
            effect_size="cohen_d", is_parametric=True
        )
    else:
        decision = select_test(data_type, n_groups_i, paired_b, n)

    try:
        if data_type == "binary":
            result = run_categorical_test(df, group_col, outcome_col, decision.test)
        else:
            result = run_continuous_test(df, outcome_col, group_col, decision.test)
    except Exception as e:
        raise HTTPException(500, f"Analysis failed: {e}")

    chosen_eb = error_bar if error_bar in {"sd", "sem", "95ci", "iqr"} else decision.error_bar

    try:
        chart_url = _make_chart(df, outcome_col, group_col, chosen_eb,
                                result["p_value"], n_groups_i,
                                decision.plot, style)
    except Exception as e:
        raise HTTPException(500, f"CHART CRASH: {e}")

    return {
        "recommendation": {
            "test": decision.test, "label": decision.label,
            "reason": decision.reason, "error_bar": chosen_eb,
            "plot": decision.plot,
        },
        "result": result,
        "chart_url": chart_url,
        "n": n, "n_groups": n_groups_i, "paired": paired_b,
    }


# ══════════════════════════════════════════════════════════════
# /inspect — Data Inspector
# ══════════════════════════════════════════════════════════════
@router.post("/inspect")
async def inspect_data(file: UploadFile = File(...)):
    try:
        raw = file.file.read()
        df = read_any(raw, file.filename or "upload.csv")

        columns = []
        for col in df.columns:
            numeric_series = pd.to_numeric(df[col], errors='coerce')
            is_numeric = numeric_series.notna().sum() > (len(df) * 0.8)

            if is_numeric:
                vals = numeric_series.dropna().tolist()
                columns.append({
                    "name": col, "type": "numeric",
                    "min": float(np.min(vals)) if vals else 0,
                    "max": float(np.max(vals)) if vals else 0,
                    "values": vals[:20]
                })
            else:
                counts = df[col].value_counts().to_dict()
                columns.append({
                    "name": col, "type": "categorical",
                    "unique": list(counts.keys())[:5],
                    "counts": [int(v) for v in counts.values()][:5]
                })

        numeric_cols = [c["name"] for c in columns if c["type"] == "numeric"]
        cat_cols = [c["name"] for c in columns if c["type"] == "categorical"]

        recommendations = []
        if len(numeric_cols) == 2:
            if df[numeric_cols[0]].nunique() < 10 or df[numeric_cols[1]].nunique() < 10:
                recommendations = [
                    {"id": "box", "label": "Box & Whisker Plot", "reason": "Best for comparing numeric data across groups."},
                    {"id": "simple_bar", "label": "Bar Chart (Mean)", "reason": "Shows the average value for each group."},
                ]
            else:
                recommendations = [{"id": "xy", "label": "XY Scatter", "reason": "Checks correlation between two numeric columns."}]
        elif len(cat_cols) >= 1 and len(numeric_cols) >= 1:
            recommendations = [
                {"id": "box", "label": "Box & Whisker Plot", "reason": "Best for comparing numeric data across groups."},
                {"id": "simple_bar", "label": "Bar Chart (Mean)", "reason": "Shows the average value for each group."},
            ]
        elif len(numeric_cols) == 1:
            recommendations = [{"id": "histogram", "label": "Histogram", "reason": "Shows the distribution of a single numeric column."}]

        return {
            "rows": len(df), "columns": columns, "recommendations": recommendations,
            "auto_group_col": cat_cols[0] if cat_cols else None,
            "auto_value_col": numeric_cols[0] if numeric_cols else None
        }
    except Exception as e:
        raise HTTPException(400, str(e))



# ══════════════════════════════════════════════════════════════
# /suggest — GmS Buddy
# ══════════════════════════════════════════════════════════════
@router.post("/suggest")
async def suggest(
    file: UploadFile = File(...),
    outcome_col: str = Form("value"),
    group_col: str = Form("group"),
):
    try:
        raw = file.file.read()
        df = read_any(raw, file.filename or "upload.csv")
    except Exception as e:
        raise HTTPException(400, f"File parse error: {e}")

    cols_lower = [c.lower() for c in df.columns]

    # --- 1. FOREST PLOT DETECTION (Must be first) ---
    has_effect = any("effect" in c for c in cols_lower)
    has_ci_low = any("ci low" in c or "ci_low" in c or "lower" in c for c in cols_lower)
    has_ci_high = any("ci high" in c or "ci_high" in c or "upper" in c for c in cols_lower)

    if has_effect and has_ci_low and has_ci_high:
        return {
            "recommended": {
                "label": "Forest Plot", 
                "test": "forest", 
                "reason": "I detected columns for Effect Size and Confidence Intervals. This is meta-analysis data, so a Forest Plot is the correct visual.", 
                "methods_text": "A forest plot was generated to visualize the pooled effect sizes and 95% confidence intervals across studies."
            },
            "all_tests": [{"id": "forest", "label": "Forest Plot"}]
        }

    # --- 2. Identify and exclude identifier columns ---
    import re

    identifier_pattern = re.compile(
        r"(^id$|(^|[_\s-])id($|[_\s-])|patient|subject|sample|"
        r"record|case|participant|accession|barcode)",
        re.IGNORECASE
    )

    identifier_cols = {
        col for col in df.columns
        if identifier_pattern.search(str(col))
    }

    # Numeric outcomes must not be patient/sample identifiers.
    numeric_cols = [
        c for c in df.select_dtypes(include="number").columns
        if c not in identifier_cols
    ]

    # Categorical variables with a manageable number of levels.
    categorical_cols = [
        c for c in df.columns
        if (
            c not in identifier_cols
            and df[c].dtype == "object"
            and 2 <= df[c].nunique(dropna=True) <= 20
            and df[c].nunique(dropna=True) / max(len(df), 1) < 0.80
        )
    ]

    # --- 3. Numeric outcome compared across categorical groups ---
    group_cols = [
        c for c in categorical_cols
        if 2 <= df[c].nunique(dropna=True) <= 10
    ]

    if numeric_cols and group_cols:
        outcome_col = numeric_cols[0]
        group_col = group_cols[0]
        n_groups = df[group_col].nunique(dropna=True)

        normal = True
        for group in df[group_col].dropna().unique():
            vals = pd.to_numeric(
                df.loc[df[group_col] == group, outcome_col],
                errors="coerce"
            ).dropna()

            if len(vals) >= 3:
                from scipy import stats as _st
                try:
                    _, p = _st.shapiro(vals)
                    if p < 0.05:
                        normal = False
                        break
                except Exception:
                    normal = False
                    break

        if n_groups == 2:
            if normal:
                return {
                    "recommended": {
                        "label": "Welch's t-test",
                        "test": "welch_ttest",
                        "reason": (
                            f"I identified '{outcome_col}' as a numeric "
                            f"outcome and '{group_col}' as a two-group "
                            "categorical variable. Welch's t-test compares "
                            "the group means without assuming equal variances."
                        ),
                        "methods_text": (
                            "An independent-samples Welch's t-test was used "
                            "to compare the numeric outcome between two "
                            "independent groups."
                        )
                    },
                    "all_tests": [
                        {"id": "welch_ttest", "label": "Welch's t-test"},
                        {"id": "mann_whitney", "label": "Mann-Whitney U"}
                    ]
                }
            return {
                "recommended": {
                    "label": "Mann-Whitney U test",
                    "test": "mann_whitney",
                    "reason": (
                        f"I identified '{outcome_col}' as a numeric outcome "
                        "with two independent groups. The observed values "
                        "did not meet the normality check; Mann-Whitney U "
                        "is a rank-based alternative."
                    ),
                    "methods_text": (
                        "A Mann-Whitney U test was used to compare the "
                        "numeric outcome between two independent groups."
                    )
                },
                "all_tests": [
                    {"id": "mann_whitney", "label": "Mann-Whitney U"},
                    {"id": "welch_ttest", "label": "Welch's t-test"}
                ]
            }

        if n_groups >= 3:
            return {
                "recommended": {
                    "label": "One-way ANOVA",
                    "test": "one_way_anova",
                    "reason": (
                        f"I identified '{outcome_col}' as a numeric outcome "
                        f"and '{group_col}' as a grouping variable with "
                        f"{n_groups} groups."
                    ),
                    "methods_text": (
                        "A one-way analysis of variance (ANOVA) was used "
                        "to compare the numeric outcome across independent "
                        "groups. Appropriate post-hoc comparisons should "
                        "be considered if the overall test is significant."
                    )
                },
                "all_tests": [
                    {"id": "one_way_anova", "label": "One-way ANOVA"},
                    {"id": "kruskal_wallis", "label": "Kruskal-Wallis"}
                ]
            }

    # --- 4. Two categorical variables: association analysis ---
    if len(categorical_cols) >= 2:
        first, second = categorical_cols[:2]
        return {
            "recommended": {
                "label": "Chi-square test of independence",
                "test": "chi_square",
                "reason": (
                    f"I identified '{first}' and '{second}' as categorical "
                    "variables. A Chi-square test can assess whether they "
                    "are associated. Check expected cell counts; Fisher's "
                    "exact test is preferable for a sparse 2×2 table."
                ),
                "methods_text": (
                    "An association between the two categorical variables "
                    "was assessed using Pearson's chi-square test of "
                    "independence. Fisher's exact test was considered for "
                    "a sparse 2×2 contingency table."
                )
            },
            "all_tests": [
                {"id": "chi_square", "label": "Chi-square"},
                {"id": "fisher_exact", "label": "Fisher's Exact"}
            ]
        }

    return {"recommended": {"label": "Descriptive Statistics", "test": "none", "reason": "I could not detect distinct groups.", "methods_text": ""}, "all_tests": []}
