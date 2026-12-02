import json
import re
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from stats.contingency_counts import analyze_contingency_data

from core.file_reader import read_any
from charts.style_spec import StyleSpec
from charts.plot_scatter_fit import plot_scatter_fit
from charts.plot_kaplan_meier import plot_kaplan_meier
from charts.plot_histogram import plot_histogram
from stats.tests_regression import linear_regression, logistic_regression
from stats.tests_correlation import correlation_matrix
from charts.plot_correlation_heatmap import plot_correlation_heatmap
from stats.tests_survival import survival_analysis

router = APIRouter()

from charts.temp_store import CHART_DIR, register_chart




def make_json_safe(value):
    import math

    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [make_json_safe(v) for v in value]

    if isinstance(value, np.ndarray):
        return make_json_safe(value.tolist())

    if isinstance(value, np.generic):
        return make_json_safe(value.item())

    if isinstance(value, float):
        return value if math.isfinite(value) else None

    return value


def load_style(style_json):
    try:
        return StyleSpec(**json.loads(style_json)) if style_json else StyleSpec()
    except Exception as e:
        raise HTTPException(400, f"Invalid chart settings: {e}")


def save_name(style):
    return CHART_DIR / f"{uuid.uuid4().hex[:12]}.{style.fmt}"


def read_uploaded(file):
    try:
        raw = file.file.read()
        return read_any(raw, file.filename or "upload.csv")
    except Exception as e:
        raise HTTPException(400, f"File reading failed: {e}")


def chart_url(path):
    return register_chart(path)


@router.post("/regression")
async def regression(
    file: UploadFile = File(...),
    y_col: str = Form(...),
    x_cols: str = Form(...),
    method: str = Form("linear"),
    style_json: str = Form("")
):
    df = read_uploaded(file)
    style = load_style(style_json)

    predictors = [x.strip() for x in x_cols.split(",") if x.strip()]

    required = [y_col] + predictors
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise HTTPException(400, f"Missing columns: {missing}")

    identifier_pattern = re.compile(
        r"(^id$|(^|[_\\s-])id($|[_\\s-])|"
        r"^(patient|subject|sample|record|case|participant|accession)"
        r"([_\\s-]?(id|no|number))?$|barcode)",
        re.IGNORECASE
    )
    if any(identifier_pattern.search(str(col)) for col in required):
        raise HTTPException(
            400,
            "Identifier columns cannot be used as regression measurements."
        )

    if not predictors or len(set(predictors)) != len(predictors):
        raise HTTPException(400, "Select one or more distinct predictor columns.")
    if y_col in predictors:
        raise HTTPException(400, "The outcome cannot also be a predictor.")

    try:
        analysis_df = df.copy()
        for col in required:
            analysis_df[col] = pd.to_numeric(analysis_df[col], errors="coerce")
            analysis_df[col] = analysis_df[col].replace([np.inf, -np.inf], np.nan)

        complete = analysis_df[required].dropna()
        if len(complete) <= len(predictors) + 1:
            raise HTTPException(
                400,
                "Insufficient complete observations for this regression model."
            )

        if method.lower() != "logistic":
            for col in required:
                if complete[col].nunique() < 2:
                    raise HTTPException(
                        400,
                        f"Column '{col}' has no variation and cannot be used."
                    )

            design = np.column_stack([
                np.ones(len(complete)),
                complete[predictors].to_numpy(dtype=float)
            ])
            if np.linalg.matrix_rank(design) < design.shape[1]:
                raise HTTPException(
                    400,
                    "The selected predictors are perfectly collinear. "
                    "Remove redundant predictors and try again."
                )

        if method.lower() == "logistic":
            result = logistic_regression(analysis_df, y_col, predictors)
            chart = None
        else:
            result = linear_regression(analysis_df, y_col, predictors)
            chart = None

            if len(predictors) == 1:
                predictions = result["predictions"]
                path = save_name(style)

                plot_scatter_fit(
                    x=predictions["x"],
                    y=predictions["y"],
                    y_pred=predictions["y_pred"],
                    xlabel=style.xlabel or predictors[0],
                    ylabel=style.ylabel or y_col,
                    title=style.title or "Linear Regression",
                    r_squared=result["r_squared"],
                    save_path=str(path),
                    dpi=style.dpi,
                    fmt=style.fmt,
                    palette=style.palette
                )
                chart = chart_url(path)

        return {
            "test_label": result["test_label"],
            "recommendation": {
                "label": result["test_label"],
                "reason": "Regression analysis completed."
            },
            "result": result,
            "p_value": result["p_value"],
            "effect_size": result["effect_size"],
            "n": result["n"],
            "chart_url": chart
        }

    except Exception as e:
        raise HTTPException(400, f"Regression failed: {e}")


@router.post("/survival")
async def survival(
    file: UploadFile = File(...),
    time_col: str = Form(...),
    event_col: str = Form(...),
    group_col: str = Form(...),
    style_json: str = Form("")
):
    df = read_uploaded(file)
    style = load_style(style_json)

    required = [time_col, event_col, group_col]
    missing = [c for c in required if c not in df.columns]

    if missing:
        raise HTTPException(400, f"Missing columns: {missing}")

    try:
        result = survival_analysis(
            df,
            time_col=time_col,
            event_col=event_col,
            group_col=group_col
        )

        path = save_name(style)

        plot_kaplan_meier(
            curves=result["curves"],
            groups=result["groups"],
            p_value=result["p_value"],
            save_path=str(path),
            dpi=style.dpi,
            fmt=style.fmt,
            p_display=style.p_display,
            palette=style.palette
        )

        safe_result = make_json_safe(result)

        return {
            "test_label": safe_result["test_label"],
            "recommendation": {
                "label": safe_result["test_label"],
                "reason": "Kaplan-Meier survival analysis completed."
            },
            "result": safe_result,
            "p_value": safe_result.get("p_value"),
            "effect_size": safe_result.get("effect_size"),
            "n": safe_result["n"],
            "chart_url": chart_url(path)
        }

    except Exception as e:
        raise HTTPException(400, f"Survival analysis failed: {e}")


@router.post("/ungrouped")
async def ungrouped(
    file: UploadFile = File(...),
    value_col: str = Form(...),
    style_json: str = Form("")
):
    df = read_uploaded(file)
    style = load_style(style_json)

    if value_col not in df.columns:
        raise HTTPException(400, f"Column '{value_col}' not found.")

    values = pd.to_numeric(df[value_col], errors="coerce").dropna()

    if len(values) == 0:
        raise HTTPException(400, "No valid numeric observations found.")

    try:
        path = save_name(style)

        plot_histogram(
            values=values.to_numpy(),
            xlabel=style.xlabel or value_col,
            title=style.title or "Distribution",
            save_path=str(path),
            dpi=style.dpi,
            fmt=style.fmt,
            palette=style.palette
        )

        result = {
            "test_label": "Descriptive statistics",
            "n": int(values.count()),
            "mean": float(values.mean()),
            "median": float(values.median()),
            "standard_deviation": (
                float(values.std(ddof=1)) if len(values) > 1 else None
            ),
            "minimum": float(values.min()),
            "maximum": float(values.max()),
            "q1": float(values.quantile(0.25)),
            "q3": float(values.quantile(0.75)),
            "p_value": None,
            "effect_size": None
        }

        return {
            "test_label": "Descriptive statistics",
            "recommendation": {
                "label": "Descriptive statistics",
                "reason": "Summary statistics and histogram generated."
            },
            "result": result,
            "p_value": None,
            "effect_size": None,
            "n": result["n"],
            "chart_url": chart_url(path)
        }

    except Exception as e:
        raise HTTPException(400, f"Ungrouped analysis failed: {e}")


@router.post("/heatmap")
async def heatmap(
    file: UploadFile = File(...),
    label_col: str = Form(""),
    numeric_cols: str = Form(""),
    style_json: str = Form("")
):
    """Render a numeric matrix only; this endpoint does not run a statistical test."""
    df = read_uploaded(file)
    style = load_style(style_json)

    try:
        selected = json.loads(numeric_cols) if numeric_cols else []
    except Exception:
        raise HTTPException(400, "numeric_cols must be a JSON array of column names.")
    if not isinstance(selected, list) or any(not isinstance(c, str) for c in selected):
        raise HTTPException(400, "numeric_cols must be a JSON array of column names.")

    if label_col and label_col not in df.columns:
        raise HTTPException(400, f"Label column '{label_col}' was not found.")
    missing = [c for c in selected if c not in df.columns]
    if missing:
        raise HTTPException(400, f"Selected numeric columns were not found: {missing}")

    if numeric_cols and not selected:
        raise HTTPException(400, "Select at least one numeric sample / measurement column.")
    if not numeric_cols:
        candidates = [c for c in df.columns if c != label_col]
        selected = [
            c for c in candidates
            if pd.to_numeric(df[c], errors="coerce").notna().any()
        ]
    if label_col in selected:
        selected.remove(label_col)
    if not selected:
        raise HTTPException(400, "Heatmap requires at least one numeric data column. Categorical-only data cannot be plotted as a numeric heatmap.")

    numeric = df[selected].apply(pd.to_numeric, errors="coerce")
    numeric = numeric.dropna(axis=1, how="all").dropna(axis=0, how="all")
    if numeric.empty or not numeric.notna().any().any():
        raise HTTPException(400, "No valid numeric matrix values were found in the selected columns.")

    if label_col:
        labels = df.loc[numeric.index, label_col].fillna("").astype(str).tolist()
        labels = [v if v.strip() else f"Row {i+1}" for i, v in enumerate(labels)]
    else:
        labels = [f"Row {i+1}" for i in range(len(numeric))]

    path = save_name(style)
    try:
        from charts.plot_heatmap import plot_heatmap
        plot_heatmap(
            matrix=numeric.to_numpy(dtype=float),
            row_labels=labels,
            col_labels=[str(c) for c in numeric.columns],
            xlabel=style.xlabel or "Samples / measurements",
            ylabel=style.ylabel or (label_col or "Features"),
            title=style.title or "Numeric Heatmap",
            save_path=str(path),
            palette=style.palette,
            dpi=style.dpi,
            file_format=style.fmt
        )
        return {
            "test_label": "Heatmap visualization",
            "recommendation": {
                "label": "Heatmap visualization",
                "reason": "A heatmap was generated from the selected numeric columns. Missing values were left unfilled."
            },
            "result": {"p_value": None, "effect_size": None,
                       "rows": int(numeric.shape[0]), "columns": int(numeric.shape[1])},
            "p_value": None,
            "effect_size": None,
            "n": int(numeric.shape[0]),
            "chart_url": chart_url(path)
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(400, f"Heatmap generation failed: {e}")


@router.post("/contingency")
async def contingency(
    file: UploadFile = File(...),
    test_override: str = Form("auto"),
    style_json: str = Form("")
):
    """Analyze raw categorical observations or summarized contingency counts."""
    df = read_uploaded(file)
    style = load_style(style_json)

    try:
        result = analyze_contingency_data(df, test_override)

        # Draw a stacked count chart from the analyzed contingency table.
        chart_df = pd.DataFrame(
            result["table"],
            index=result["row_labels"],
            columns=result["col_labels"]
        )
        fig, ax = plt.subplots(figsize=(8, 5))
        chart_df.plot(kind="bar", stacked=True, ax=ax)
        ax.set_xlabel(style.xlabel or "Row category")
        ax.set_ylabel(style.ylabel or "Count")
        ax.set_title(style.title or "Contingency table")
        ax.legend(title=style.ylabel or "Column category", bbox_to_anchor=(1.02, 1), loc="upper left")
        ax.tick_params(axis="x", rotation=0)
        fig.tight_layout()

        path = save_name(style)
        fig.savefig(path, dpi=style.dpi, format=style.fmt, bbox_inches="tight")
        plt.close(fig)

        recommendation = {
            "label": result["test_label"],
            "reason": (
                "The contingency table was analyzed using "
                + result["test_label"]
                + ". The table contains "
                + str(result["n"])
                + " observations/counts."
            )
        }

        result["warnings"] = result.get("warnings", [])
        return {
            "test_label": result["test_label"],
            "recommendation": recommendation,
            "result": result,
            "p_value": result["p_value"],
            "effect_size": result["effect_size"],
            "n": result["n"],
            "assumption_report": (
                {
                    "status": "caution",
                    "warnings": result["warnings"]
                }
                if result["warnings"] else
                {
                    "status": "ok",
                    "warnings": []
                }
            ),
            "chart_url": chart_url(path)
        }

    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        raise HTTPException(400, f"Contingency analysis failed: {exc}")



@router.post("/correlation")
async def subject_level_correlation(
    file: UploadFile = File(...),
    columns_json: str = Form(...),
    method: str = Form("pearson"),
    style_json: str = Form("")
):
    """Correlation analysis on explicitly selected measurement columns."""
    df = read_uploaded(file)
    style = load_style(style_json)

    try:
        columns = json.loads(columns_json)
    except Exception:
        raise HTTPException(400, "Invalid measurement-column selection.")

    if not isinstance(columns, list) or len(columns) < 2:
        raise HTTPException(400, "Select at least two measurement columns.")

    if len(set(columns)) != len(columns):
        raise HTTPException(400, "Duplicate measurement columns are not allowed.")

    identifier_pattern = re.compile(
        r"(^id$|(^|[_\s-])id($|[_\s-])|"
        r"^(patient|subject|sample|record|case|participant|accession)"
        r"([_\s-]?(id|no|number))?$|barcode)",
        re.IGNORECASE
    )
    if any(identifier_pattern.search(str(col)) for col in columns):
        raise HTTPException(
            400, "Identifier columns cannot be included in correlation analysis."
        )

    missing = [col for col in columns if col not in df.columns]
    if missing:
        raise HTTPException(400, f"Missing measurement columns: {missing}")

    method = method.strip().lower()
    if method not in ("pearson", "spearman"):
        raise HTTPException(400, "Correlation method must be Pearson or Spearman.")

    try:
        selected = df[columns].copy()
        for col in columns:
            selected[col] = pd.to_numeric(selected[col], errors="coerce")
            selected[col] = selected[col].replace([np.inf, -np.inf], np.nan)

        usable = [
            col for col in columns
            if selected[col].notna().sum() >= 3 and selected[col].nunique() >= 2
        ]
        if len(usable) < 2:
            raise HTTPException(
                400,
                "At least two selected measurements need three or more "
                "observations and non-constant values."
            )

        selected = selected[usable]
        result = correlation_matrix(selected, method=method)

        # Pairwise complete observation counts are reported separately.
        n_matrix = []
        for col_a in usable:
            row = []
            for col_b in usable:
                row.append(int(selected[[col_a, col_b]].dropna().shape[0]))
            n_matrix.append(row)
        result["pairwise_n"] = n_matrix

        path = save_name(style)
        plot_correlation_heatmap(
            matrix=result["matrix"],
            columns=result["columns"],
            p_values=result["p_values"],
            title=style.title or f"{method.title()} correlation matrix",
            save_path=str(path),
            dpi=style.dpi,
            fmt=style.fmt
        )

        return {
            "test_label": f"{method.title()} correlation",
            "recommendation": {
                "label": f"{method.title()} correlation analysis",
                "reason": (
                    "Pairwise correlations were calculated using the selected "
                    "measurement columns. Identifier columns were excluded."
                )
            },
            "result": make_json_safe(result),
            "n": int(len(selected)),
            "chart_url": chart_url(path)
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400, f"Correlation analysis failed: {exc}")
