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
from stats.posthoc import run_posthoc
from charts.style import apply_gms_style
from charts.style_spec import StyleSpec
from charts.dispatcher import dispatch_chart
router = APIRouter()



def _identifier_columns(df):
    """Return columns whose names strongly indicate record/sample identifiers."""
    import re
    pattern = re.compile(
        r"(^id$|(^|[_\\s-])id($|[_\\s-])|"
        r"^(patient|subject|sample|record|case|participant|accession)"
        r"([_\\s-]?(id|no|number))?$|barcode)",
        re.IGNORECASE
    )
    return [col for col in df.columns if pattern.search(str(col))]



def _subject_level_wide_profile(df):
    """
    Detect a subject-level wide table: one row per subject, an identifier,
    and at least two numeric measurement columns, without a categorical
    grouping column. Do not mistake independent group columns for this layout.
    """
    if df is None or df.empty:
        return None

    identifiers = _identifier_columns(df)
    if not identifiers:
        return None

    measurements = []
    categorical = []

    for col in df.columns:
        if col in identifiers:
            continue

        converted = pd.to_numeric(df[col], errors="coerce")
        non_missing = df[col].notna().sum()

        if non_missing and converted.notna().sum() / non_missing >= 0.80:
            measurements.append(str(col))
        elif df[col].nunique(dropna=True) >= 2:
            categorical.append(str(col))

    # A genuine categorical grouping column should remain eligible for
    # ordinary group-comparison recommendations.
    if categorical or len(measurements) < 2:
        return None

    return {
        "structure": "subject_level_wide",
        "identifier_columns": [str(c) for c in identifiers],
        "measurement_columns": measurements,
        "n_subjects": int(len(df)),
        "n_measurements": int(len(measurements)),
    }



def _coerce_numeric_columns(df):
    """Convert object columns that look numeric into numeric dtype."""
    import pandas as pd
    for c in df.columns:
        if df[c].dtype == "object":
            coerced = pd.to_numeric(df[c], errors="coerce")
            if coerced.notna().sum() >= 0.8 * len(df):
                df[c] = coerced
    return df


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
        error_bar=error_bar,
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
    # Derive the actual number of usable groups from the uploaded data.
    # Do not trust the frontend's n_groups value for statistical decisions.
    valid_rows = df[group_col].notna()
    if data_type == "binary":
        valid_rows &= df[outcome_col].notna()
    else:
        valid_rows &= pd.to_numeric(df[outcome_col], errors="coerce").notna()
    n_groups_i = int(df.loc[valid_rows, group_col].nunique(dropna=True))
    if n_groups_i < 2:
        raise HTTPException(
            400,
            "At least two groups with usable outcome values are required."
        )

    if test_override != "auto":
        decision = TestDecision(
            test=test_override, label=test_override, error_bar="95ci",
            plot="column_scatter", reason="User manually selected this test.",
            effect_size="cohen_d", is_parametric=True
        )
    else:
        decision = select_test(data_type, n_groups_i, paired_b, n)

    if not decision.test or decision.test == "none":
        raise HTTPException(
            400,
            "Could not detect a valid statistical test from the current data. "
            "Please check that the grid has at least two named groups with numeric values."
        )

    try:
        if data_type == "binary":
            result = run_categorical_test(df, group_col, outcome_col, decision.test)
        else:
            result = run_continuous_test(df, outcome_col, group_col, decision.test)
    except Exception as e:
        raise HTTPException(500, f"Analysis failed: {e}")

    eb_form = (error_bar or "").strip().lower()
    eb_style = (getattr(style, "error_bar", "") or "").strip().lower()
    if eb_form in {"sd", "sem", "95ci", "iqr"}:
        chosen_eb = eb_form
    elif eb_style in {"sd", "sem", "95ci", "iqr"}:
        chosen_eb = eb_style
    else:
        chosen_eb = decision.error_bar

    try:
        plot_type = decision.plot
        if style is not None and getattr(style, "chart_type", "auto") not in ("auto", None):
            plot_type = style.chart_type
        chart_url = _make_chart(df, outcome_col, group_col, chosen_eb,
                                result["p_value"], n_groups_i,
                                plot_type, style)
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


@router.post("/posthoc")
async def posthoc_analysis(
    file: UploadFile = File(...),
    outcome_col: str = Form(...),
    group_col: str = Form(...),
    main_test: str = Form(...),
    method: str = Form("auto"),
    correction: str = Form("holm"),
):
    """Run justified pairwise post-hoc comparisons on the uploaded dataset."""
    try:
        raw = file.file.read()
        df = read_any(raw, file.filename or "upload.csv")
        result = run_posthoc(
            df=df,
            outcome=outcome_col,
            group=group_col,
            main_test=main_test,
            method=method,
            correction=correction,
        )
        return {"result": result}
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(500, f"Post-hoc analysis failed: {exc}")


@router.post("/inspect")
async def inspect_data(file: UploadFile = File(...)):
    try:
        raw = file.file.read()
        df = read_any(raw, file.filename or "upload.csv")

        columns = []
        identifier_cols = set(_identifier_columns(df))
        for col in df.columns:
            numeric_series = pd.to_numeric(df[col], errors='coerce')
            is_identifier = col in identifier_cols
            is_numeric = (
                not is_identifier
                and numeric_series.notna().sum() > (len(df) * 0.8)
            )

            if is_identifier:
                vals = df[col].dropna().astype(str).tolist()
                columns.append({
                    "name": col, "type": "identifier",
                    "unique_count": int(df[col].nunique(dropna=True)),
                    "values": vals[:20]
                })
            elif is_numeric:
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
        subject_profile = _subject_level_wide_profile(df)

        recommendations = []
        if subject_profile and len(numeric_cols) >= 2:
            recommendations = [
                {
                    "id": "correlation",
                    "label": "Correlation analysis",
                    "reason": (
                        "Explore relationships between separate numeric "
                        "measurements using Pearson or Spearman correlation."
                    )
                },
                {
                    "id": "regression",
                    "label": "Multiple linear regression",
                    "reason": (
                        "Model a selected continuous outcome using other "
                        "measurements as predictors."
                    )
                }
            ]
        elif len(numeric_cols) == 2:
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
            "rows": len(df),
            "columns": columns,
            "recommendations": recommendations,
            "auto_group_col": cat_cols[0] if cat_cols else None,
            "auto_value_col": numeric_cols[0] if numeric_cols else None,
            "dataset_structure": (
                subject_profile["structure"] if subject_profile
                else "group_columns_or_other"
            ),
            "identifier_columns": (
                subject_profile["identifier_columns"] if subject_profile
                else [str(c) for c in identifier_cols]
            ),
            "measurement_columns": (
                subject_profile["measurement_columns"] if subject_profile
                else numeric_cols
            )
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

    import pandas as pd

    # Normalize column names
    df.columns = [str(c).strip() for c in df.columns]
    col_map = {c.lower(): c for c in df.columns}

    # Coerce numeric-looking strings to numeric
    for c in df.columns:
        if df[c].dtype == "object":
            coerced = pd.to_numeric(df[c], errors="coerce")
            if coerced.notna().sum() >= 0.8 * len(df):
                df[c] = coerced

    # If the table is wide (e.g. Group A / Group B columns), convert to long format
    if "group" not in col_map or "value" not in col_map:
        if len(df.columns) == 2:
            c1, c2 = df.columns[0], df.columns[1]
            n1 = pd.to_numeric(df[c1], errors="coerce").notna().sum()
            n2 = pd.to_numeric(df[c2], errors="coerce").notna().sum()
            if n1 > 0 and n2 > 0:
                rows = []
                for _, r in df.iterrows():
                    v1 = pd.to_numeric(r[c1], errors="coerce")
                    v2 = pd.to_numeric(r[c2], errors="coerce")
                    if pd.notna(v1):
                        rows.append({"group": str(c1), "value": float(v1)})
                    if pd.notna(v2):
                        rows.append({"group": str(c2), "value": float(v2)})
                df = pd.DataFrame(rows)
                col_map = {"group": "group", "value": "value"}

    # Find the actual group and value column names
    gcol = col_map.get(group_col.lower(), group_col)
    vcol = col_map.get(outcome_col.lower(), outcome_col)

    if gcol not in df.columns or vcol not in df.columns:
        return {
            "recommended": {
                "label": "Descriptive Statistics",
                "test": "none",
                "reason": "Could not find group and value columns in the data.",
                "methods_text": "",
            },
            "all_tests": [],
        }

    # Count distinct groups
    groups = df[gcol].dropna().astype(str).unique()
    n_groups = len(groups)

    if n_groups < 2:
        return {
            "recommended": {
                "label": "Descriptive Statistics",
                "test": "none",
                "reason": "I could not detect distinct groups. Please make sure the group column has at least two different labels.",
                "methods_text": "",
            },
            "all_tests": [],
        }

    # Welch's t-test for 2 groups
    if n_groups == 2:
        return {
            "recommended": {
                "label": "Welch's t-test",
                "test": "welch_ttest",
                "reason": "You have two independent groups with continuous data. Welch's t-test compares the group means without assuming equal variances.",
                "methods_text": "An independent-samples Welch's t-test was used to compare the numeric outcome between two independent groups.",
            },
            "all_tests": [
                {"id": "welch_ttest", "label": "Welch's t-test"},
                {"id": "student_ttest", "label": "Student's t-test"},
                {"id": "mann_whitney", "label": "Mann–Whitney U test"},
            ],
        }

    # 3+ groups
    return {
        "recommended": {
            "label": "One-way ANOVA",
            "test": "one_way_anova",
            "reason": "You have three or more independent groups with continuous data. One-way ANOVA compares the group means.",
            "methods_text": "A one-way analysis of variance (ANOVA) was used to compare the numeric outcome across independent groups.",
        },
        "all_tests": [
            {"id": "one_way_anova", "label": "One-way ANOVA"},
            {"id": "kruskal_wallis", "label": "Kruskal–Wallis test"},
        ],
    }


