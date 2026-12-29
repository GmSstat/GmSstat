"""
Analyze endpoints.
POST /analyze        — manual column selection + chart
POST /inspect        — data inspector
POST /suggest        — GmS Buddy suggestions
POST /posthoc        — post-hoc comparisons
"""

import uuid
import json
import math
import numpy as np
import pandas as pd
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, Form, HTTPException

from core.rule_engine import TestDecision, select_test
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
        re.IGNORECASE,
    )
    return [col for col in df.columns if pattern.search(str(col))]


def _subject_level_wide_profile(df):
    """Detect subject-level wide table: identifier + >=2 numeric measurements."""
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


def _sanitize_json(obj):
    """Replace NaN/Inf floats with None so JSON serialization never fails."""
    if isinstance(obj, dict):
        return {k: _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_json(v) for v in obj]
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
    return obj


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

    # Normalize column names and coerce numeric columns
    df.columns = [str(c).strip() for c in df.columns]
    df = _coerce_numeric_columns(df)

    is_grouped_bar = (
        style is not None and getattr(style, "chart_type", "") == "grouped_bar"
    )

    # ---------- GROUPED BAR branch ----------
    if is_grouped_bar:
        import numpy as np
        from scipy import stats as _st

        xcol = str(df.columns[0])
        first_var = None
        for c in df.columns[1:]:
            num = pd.to_numeric(df[c], errors="coerce")
            if num.notna().any():
                first_var = str(c)
                break

        groups_for_anova = []
        if first_var:
            df2 = df.copy()
            df2[first_var] = pd.to_numeric(df2[first_var], errors="coerce")
            df2 = df2.dropna(subset=[xcol, first_var])
            for label, sub in df2.groupby(xcol):
                vals = sub[first_var].astype(float).tolist()
                if len(vals) >= 1:
                    groups_for_anova.append(vals)

        p_val = None
        f_stat = None
        if len(groups_for_anova) >= 2 and sum(len(g) for g in groups_for_anova) > len(groups_for_anova):
            try:
                f_stat, p_val = _st.f_oneway(*groups_for_anova)
                if not np.isfinite(p_val):
                    p_val = None
                if not np.isfinite(f_stat):
                    f_stat = None
            except Exception:
                p_val = None
                f_stat = None

        # Per-variable summary
        import numpy as _np
        per_variable = []
        for c in df.columns[1:]:
            col = pd.to_numeric(df[c], errors="coerce")
            vals = col.dropna().astype(float).tolist()
            if not vals:
                continue
            arr = _np.asarray(vals, dtype=float)
            per_variable.append({
                "variable": str(c),
                "n": int(arr.size),
                "mean": float(_np.mean(arr)),
                "sd": float(_np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
                "sem": float(_np.std(arr, ddof=1) / _np.sqrt(arr.size)) if arr.size > 1 else 0.0,
                "min": float(_np.min(arr)),
                "max": float(_np.max(arr)),
            })

        # ANOVA across X groups for the first numeric variable
        # (as before)
        anova_var = first_var if first_var else ""

        result = {
            "test_label": "One-way ANOVA (grouped)",
            "p_value": float(p_val) if p_val is not None else None,
            "effect_size": float(f_stat) if f_stat is not None else None,
            "effect_type": "F",
            "ci_95": None,
            "n": int(len(df)),
            "anova_variable": anova_var,
            "per_variable": per_variable,
        }

        decision = TestDecision(
            test="grouped_bar",
            label="Grouped Interleaved Bars",
            error_bar="none",
            plot="grouped_bar",
            reason="Grouped multi-variable bar chart with ANOVA across X groups.",
            effect_size="F",
            is_parametric=True,
        )

        eb_form = (error_bar or "").strip().lower()
        eb_style = (getattr(style, "error_bar", "") or "").strip().lower()
        if eb_form in {"sd", "sem", "95ci", "iqr"}:
            chosen_eb = eb_form
        elif eb_style in {"sd", "sem", "95ci", "iqr"}:
            chosen_eb = eb_style
        else:
            chosen_eb = "sd"

        try:
            chart_url = _make_chart(
                df, outcome_col, group_col, chosen_eb,
                result["p_value"], n_groups_i, "grouped_bar", style,
            )
        except Exception as e:
            raise HTTPException(500, f"CHART CRASH: {e}")

        return _sanitize_json({
            "recommendation": {
                "test": decision.test,
                "label": decision.label,
                "reason": decision.reason,
                "error_bar": chosen_eb,
                "plot": decision.plot,
            },
            "result": result,
            "chart_url": chart_url,
            "n": len(df),
            "n_groups": n_groups_i,
            "paired": paired_b,
        })

    # ---------- STANDARD branches ----------
    for col in (outcome_col, group_col):
        if col not in df.columns:
            raise HTTPException(400, f"Column '{col}' not in {list(df.columns)}")

    n = len(df)
    valid_rows = df[group_col].notna()
    if data_type == "binary":
        valid_rows &= df[outcome_col].notna()
    else:
        valid_rows &= pd.to_numeric(df[outcome_col], errors="coerce").notna()
    n_groups_i = int(df.loc[valid_rows, group_col].nunique(dropna=True))

    if n_groups_i < 2:
        raise HTTPException(
            400,
            "At least two groups with usable outcome values are required.",
        )

    if test_override != "auto":
        decision = TestDecision(
            test=test_override,
            label=test_override,
            error_bar="95ci",
            plot="column_scatter",
            reason="User manually selected this test.",
            effect_size="cohen_d",
            is_parametric=True,
        )
    else:
        decision = select_test(data_type, n_groups_i, paired_b, n)

    if not decision.test or decision.test == "none":
        raise HTTPException(
            400,
            "Could not detect a valid statistical test from the current data. "
            "Please check that the grid has at least two named groups with numeric values.",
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
        chart_url = _make_chart(
            df, outcome_col, group_col, chosen_eb,
            result.get("p_value"), n_groups_i, plot_type, style,
        )
    except Exception as e:
        raise HTTPException(500, f"CHART CRASH: {e}")

    return _sanitize_json({
        "recommendation": {
            "test": decision.test,
            "label": decision.label,
            "reason": decision.reason,
            "error_bar": chosen_eb,
            "plot": decision.plot,
        },
        "result": result,
        "chart_url": chart_url,
        "n": n,
        "n_groups": n_groups_i,
        "paired": paired_b,
    })


# ══════════════════════════════════════════════════════════════
# /posthoc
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
        return _sanitize_json({"result": result})
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(500, f"Post-hoc analysis failed: {exc}")


# ══════════════════════════════════════════════════════════════
# /inspect
# ══════════════════════════════════════════════════════════════
@router.post("/inspect")
async def inspect_data(file: UploadFile = File(...)):
    try:
        raw = file.file.read()
        df = read_any(raw, file.filename or "upload.csv")

        columns = []
        identifier_cols = set(_identifier_columns(df))
        for col in df.columns:
            numeric_series = pd.to_numeric(df[col], errors="coerce")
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
                    "values": vals[:20],
                })
            elif is_numeric:
                vals = numeric_series.dropna().tolist()
                columns.append({
                    "name": col, "type": "numeric",
                    "min": float(np.min(vals)) if vals else 0,
                    "max": float(np.max(vals)) if vals else 0,
                    "values": vals[:20],
                })
            else:
                counts = df[col].value_counts().to_dict()
                columns.append({
                    "name": col, "type": "categorical",
                    "unique": list(counts.keys())[:5],
                    "counts": [int(v) for v in counts.values()][:5],
                })

        numeric_cols = [c["name"] for c in columns if c["type"] == "numeric"]
        cat_cols = [c["name"] for c in columns if c["type"] == "categorical"]
        subject_profile = _subject_level_wide_profile(df)

        recommendations = []
        if subject_profile and len(numeric_cols) >= 2:
            recommendations = [
                {"id": "correlation", "label": "Correlation analysis",
                 "reason": "Explore relationships between separate numeric measurements using Pearson or Spearman correlation."},
                {"id": "regression", "label": "Multiple linear regression",
                 "reason": "Model a selected continuous outcome using other measurements as predictors."},
            ]
        elif len(numeric_cols) == 2:
            if df[numeric_cols[0]].nunique() < 10 or df[numeric_cols[1]].nunique() < 10:
                recommendations = [
                    {"id": "box", "label": "Box & Whisker Plot", "reason": "Best for comparing numeric data across groups."},
                    {"id": "simple_bar", "label": "Bar Chart (Mean)", "reason": "Shows the average value for each group."},
                ]
            else:
                recommendations = [
                    {"id": "xy", "label": "XY Scatter", "reason": "Checks correlation between two numeric columns."}
                ]
        elif len(cat_cols) >= 1 and len(numeric_cols) >= 1:
            recommendations = [
                {"id": "box", "label": "Box & Whisker Plot", "reason": "Best for comparing numeric data across groups."},
                {"id": "simple_bar", "label": "Bar Chart (Mean)", "reason": "Shows the average value for each group."},
            ]
        elif len(numeric_cols) == 1:
            recommendations = [
                {"id": "histogram", "label": "Histogram", "reason": "Shows the distribution of a single numeric column."}
            ]

        return _sanitize_json({
            "rows": len(df),
            "columns": columns,
            "recommendations": recommendations,
            "auto_group_col": cat_cols[0] if cat_cols else None,
            "auto_value_col": numeric_cols[0] if numeric_cols else None,
            "dataset_structure": (
                subject_profile["structure"] if subject_profile else "group_columns_or_other"
            ),
            "identifier_columns": (
                subject_profile["identifier_columns"] if subject_profile else [str(c) for c in identifier_cols]
            ),
            "measurement_columns": (
                subject_profile["measurement_columns"] if subject_profile else numeric_cols
            ),
        })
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

    # Normalize column names
    df.columns = [str(c).strip() for c in df.columns]
    col_map = {c.lower(): c for c in df.columns}

    # Coerce numeric-looking strings
    for c in df.columns:
        if df[c].dtype == "object" or str(df[c].dtype).startswith("str"):
            coerced = pd.to_numeric(df[c], errors="coerce")
            if coerced.notna().sum() >= 0.8 * len(df):
                df[c] = coerced

    # Wide format (two numeric columns, no group/value) -> long format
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
