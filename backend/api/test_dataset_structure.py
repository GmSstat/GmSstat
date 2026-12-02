import pandas as pd

from api.routes_analysis import _identifier_columns, _subject_level_wide_profile


def test_patient_level_wide_table_is_recognized():
    df = pd.DataFrame({
        "patient_id": range(1, 31),
        "age": [31 + (i % 30) for i in range(30)],
        "weight_kg": [50 + i * 0.7 for i in range(30)],
        "systolic_bp": [118 + i * 1.3 for i in range(30)],
    })
    profile = _subject_level_wide_profile(df)
    assert profile is not None
    assert profile["n_subjects"] == 30
    assert profile["identifier_columns"] == ["patient_id"]
    assert set(profile["measurement_columns"]) == {
        "age", "weight_kg", "systolic_bp"
    }


def test_categorical_group_prevents_subject_wide_classification():
    df = pd.DataFrame({
        "patient_id": range(1, 13),
        "treatment_group": ["Control"] * 6 + ["Treatment"] * 6,
        "age": range(30, 42),
        "systolic_bp": range(120, 132),
    })
    assert _subject_level_wide_profile(df) is None


def test_three_group_columns_remain_column_group_format():
    df = pd.DataFrame({
        "Low Dose": [19.4, 20.1, 20.5, 21.2, 19.9, 20.7],
        "Medium Dose": [25.9, 26.2, 26.5, 27.0, 26.8, 27.4],
        "High Dose": [31.9, 32.2, 32.8, 33.1, 33.5, 33.9],
    })
    assert _subject_level_wide_profile(df) is None


def test_sample_type_is_not_an_identifier():
    df = pd.DataFrame({
        "sample_type": ["A", "B", "A", "B"],
        "age": [30, 32, 34, 36],
        "expression": [1.2, 2.4, 3.1, 4.2],
    })
    assert "sample_type" not in _identifier_columns(df)
    assert _subject_level_wide_profile(df) is None


def test_sample_id_is_an_identifier():
    df = pd.DataFrame({
        "sample_id": ["S1", "S2", "S3"],
        "expression": [1.2, 2.4, 3.1],
    })
    assert "sample_id" in _identifier_columns(df)
    assert _subject_level_wide_profile(df) is None
