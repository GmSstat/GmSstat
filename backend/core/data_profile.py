"""
GmS Stat data profiling.

This module describes the structure and quality of an uploaded dataset.
It does not choose or run a statistical test. Study-design decisions
must be confirmed when the available columns do not establish them.
"""

import re

import numpy as np
import pandas as pd


_ID_NAME_PATTERN = re.compile(
    r"(^id$|(^|[_\s-])id($|[_\s-])|"
    r"^(patient|subject|participant|sample|specimen|record|case|"
    r"accession|barcode)$|"
    r"(^|[_\s-])(patient|subject|participant|sample|specimen|"
    r"record|case|accession|barcode)[_\s-]"
    r"(id|identifier|number|no|code|key)$)",
    re.IGNORECASE,
)

_DATE_NAME_PATTERN = re.compile(
    r"date|datetime|timestamp|visit_date|collection_date",
    re.IGNORECASE,
)

_ORDINAL_NAME_PATTERN = re.compile(
    r"stage|grade|severity|rating|likert|ordinal",
    re.IGNORECASE,
)


def _safe_number(value):
    """Convert a numeric value to a JSON-safe Python number."""
    if pd.isna(value):
        return None
    value = float(value)
    if not np.isfinite(value):
        return None
    return value


def _date_parse_ratio(series):
    """Return the fraction of nonmissing values that parse as dates."""
    values = series.dropna()
    if values.empty:
        return 0.0

    try:
        parsed = pd.to_datetime(values, errors="coerce", format="mixed")
    except (TypeError, ValueError):
        parsed = pd.to_datetime(values, errors="coerce")

    return float(parsed.notna().mean())


def _classify_column(name, series, row_count):
    """Classify one column without assuming that every number is an outcome."""
    nonmissing = series.dropna()
    missing = int(series.isna().sum())
    unique_count = int(nonmissing.nunique())
    unique_ratio = (
        unique_count / len(nonmissing) if len(nonmissing) else 0.0
    )

    result = {
        "name": str(name),
        "type": "unknown",
        "missing": missing,
        "missing_percent": round(
            missing / row_count * 100, 2
        ) if row_count else 0.0,
        "unique": unique_count,
        "unique_ratio": round(unique_ratio, 4),
        "examples": [
            str(value)[:100] for value in nonmissing.head(5).tolist()
        ],
        "binary_candidate": False,
        "possible_identifier": False,
    }

    if nonmissing.empty:
        result["type"] = "empty"
        result["warning"] = "This column contains no observed values."
        return result

    name_text = str(name)

    # Dates are checked before general text/numeric classification.
    is_datetime_dtype = pd.api.types.is_datetime64_any_dtype(series)
    date_ratio = _date_parse_ratio(nonmissing) if not is_datetime_dtype else 1.0

    if is_datetime_dtype or (
        _DATE_NAME_PATTERN.search(name_text) and date_ratio >= 0.80
    ):
        result["type"] = "date"
        result["date_parse_ratio"] = round(date_ratio, 4)
        return result

    # Explicit identifier names take priority over numeric classification.
    if _ID_NAME_PATTERN.search(name_text):
        result["type"] = "identifier"
        return result

    # Numeric columns are identified by their observed values, not just dtype.
    numeric = pd.to_numeric(nonmissing, errors="coerce")
    numeric_ratio = float(numeric.notna().mean())

    # Only classify values as binary when their meaning is reasonably
    # supported by the data representation. Two arbitrary numeric values
    # (for example, measurements 5 and 10) are not automatically binary.
    numeric_values = set(numeric.dropna().astype(float).unique().tolist())

    normalized_text = {
        str(value).strip().lower()
        for value in nonmissing.unique()
    }

    # A two-level text variable may be a group or a binary outcome.
    # This flag does not decide its study-design role.
    result["binary_candidate"] = bool(
        numeric_ratio < 0.90 and unique_count == 2
    )

    binary_text_values = {
        "yes", "no", "true", "false", "positive", "negative",
        "present", "absent", "alive", "dead", "success", "failure",
        "recovered", "notrecovered", "not recovered",
        "relapse", "no relapse", "relapsed", "not relapsed",
        "responder", "nonresponder", "non-responder",
    }

    is_binary_numeric = (
        numeric_ratio >= 0.90
        and len(numeric_values) == 2
        and numeric_values.issubset({0.0, 1.0})
    )
    is_binary_text = (
        numeric_ratio < 0.90
        and unique_count == 2
        and normalized_text.issubset(binary_text_values)
    )

    if (
        pd.api.types.is_bool_dtype(series)
        or is_binary_numeric
        or is_binary_text
    ):
        result["type"] = "binary"
        result["levels"] = [
            str(value)[:100] for value in nonmissing.drop_duplicates().head(5)
        ]
        return result

    # High uniqueness alone is not sufficient evidence that a numeric
    # column is an identifier. Continuous measurements commonly have
    # nearly one unique value per row. Keep the column numeric and flag
    # it for researcher review instead.
    if (
        numeric_ratio >= 0.90
        and unique_ratio >= 0.98
        and unique_count >= 10
    ):
        result["possible_identifier"] = True
        result["warning"] = (
            "Nearly every observed value is unique. This numeric column "
            "may be a measurement or an identifier; confirm its role."
        )

    if numeric_ratio >= 0.90:
        values = numeric.dropna().astype(float)
        result["type"] = "numeric"
        result["min"] = _safe_number(values.min())
        result["max"] = _safe_number(values.max())
        result["mean"] = _safe_number(values.mean())
        result["median"] = _safe_number(values.median())
        result["sd"] = _safe_number(values.std())
        result["possible_ordinal"] = bool(
            _ORDINAL_NAME_PATTERN.search(name_text)
        )
        return result

    # Ordered pandas categoricals are explicitly ordinal.
    if isinstance(series.dtype, pd.CategoricalDtype) and series.dtype.ordered:
        result["type"] = "ordinal"
        result["levels"] = [
            str(value)[:100] for value in series.cat.categories[:20]
        ]
        return result

    result["type"] = "categorical"
    result["levels"] = [
        str(value)[:100] for value in nonmissing.drop_duplicates().head(20)
    ]
    result["possible_ordinal"] = bool(
        _ORDINAL_NAME_PATTERN.search(name_text)
    )

    if unique_count > 20:
        result["warning"] = (
            "This categorical column has more than 20 observed levels."
        )

    return result


def profile_dataframe(df):
    """
    Return a JSON-safe profile of a DataFrame.

    The profile identifies possible repeated-measure structures but does
    not claim that a study is paired or longitudinal without confirmation.
    """
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    if df.empty:
        raise ValueError("The uploaded dataset has no data rows.")

    if len(df.columns) == 0:
        raise ValueError("The uploaded dataset has no columns.")

    if df.columns.duplicated().any():
        duplicates = [
            str(col) for col in df.columns[df.columns.duplicated()].tolist()
        ]
        raise ValueError(
            "Duplicate column names must be resolved first: "
            + ", ".join(duplicates)
        )

    row_count = int(len(df))
    columns = [
        _classify_column(name, df[name], row_count)
        for name in df.columns
    ]

    identifiers = [
        item["name"] for item in columns
        if item["type"] == "identifier"
    ]
    numeric = [
        item["name"] for item in columns
        if item["type"] == "numeric"
    ]
    categorical = [
        item["name"] for item in columns
        if item["type"] in {"categorical", "binary", "ordinal"}
    ]
    dates = [
        item["name"] for item in columns
        if item["type"] == "date"
    ]
    binary = [
        item["name"] for item in columns
        if item["type"] == "binary"
    ]
    binary_candidates = [
        item["name"] for item in columns
        if item.get("binary_candidate", False)
    ]

    repeated_candidates = []

    for identifier in identifiers:
        counts = df[identifier].dropna().value_counts()
        if counts.empty:
            continue

        repeated_rows = int(counts[counts > 1].sum())
        repeated_subjects = int((counts > 1).sum())

        if repeated_subjects:
            repeated_candidates.append({
                "identifier": identifier,
                "unique_subjects": int(counts.size),
                "repeated_subjects": repeated_subjects,
                "maximum_observations_per_subject": int(counts.max()),
                "balanced": bool(counts.nunique() == 1),
                "repeated_rows": repeated_rows,
            })

    warnings = []

    if identifiers:
        warnings.append(
            "Identifier columns are excluded from measurement outcomes."
        )

    if any(item.get("possible_identifier", False) for item in columns):
        warnings.append(
            "Some high-uniqueness numeric columns need researcher review. "
            "They remain numeric until their roles are confirmed."
        )

    if repeated_candidates:
        warnings.append(
            "Repeated observations were detected. Confirm the study design "
            "and matching variable before using paired or repeated-measures tests."
        )

    if any(item["missing"] > 0 for item in columns):
        warnings.append(
            "Missing values are present. Check their pattern and handling "
            "before statistical analysis."
        )

    if not numeric and not categorical:
        warnings.append(
            "No obvious numeric or categorical analysis variables were found."
        )

    return {
        "rows": row_count,
        "column_count": int(len(columns)),
        "columns": columns,
        "column_groups": {
            "numeric": numeric,
            "categorical": categorical,
            "binary": binary,
            "binary_candidates": binary_candidates,
            "identifier": identifiers,
            "date": dates,
        },
        "repeated_observation_candidates": repeated_candidates,
        "design_confirmation_required": bool(repeated_candidates),
        "warnings": warnings,
    }
