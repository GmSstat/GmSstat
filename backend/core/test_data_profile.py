import pandas as pd
import pytest

from backend.core.data_profile import profile_dataframe


def test_identifies_numeric_and_categorical_columns():
    df = pd.DataFrame({
        "Treatment": ["Control", "Control", "Drug", "Drug"],
        "Measurement": [10.2, 11.4, 15.1, 16.3],
    })

    result = profile_dataframe(df)

    assert result["rows"] == 4
    assert result["column_groups"]["categorical"] == ["Treatment"]
    assert result["column_groups"]["numeric"] == ["Measurement"]


def test_identifies_patient_identifier():
    df = pd.DataFrame({
        "Patient_ID": ["P01", "P02", "P03"],
        "Measurement": [12.0, 14.0, 16.0],
    })

    result = profile_dataframe(df)

    assert result["column_groups"]["identifier"] == ["Patient_ID"]
    assert result["column_groups"]["numeric"] == ["Measurement"]


def test_identifies_numeric_binary_variable():
    df = pd.DataFrame({
        "Outcome": [0, 1, 0, 1, 1, 0],
        "Age": [30, 40, 35, 50, 45, 38],
    })

    result = profile_dataframe(df)

    assert result["column_groups"]["binary"] == ["Outcome"]
    assert result["column_groups"]["numeric"] == ["Age"]


def test_reports_missing_values():
    df = pd.DataFrame({
        "Group": ["A", "A", "B", "B"],
        "Value": [1.0, None, 3.0, 4.0],
    })

    result = profile_dataframe(df)
    value = next(c for c in result["columns"] if c["name"] == "Value")

    assert value["missing"] == 1
    assert value["missing_percent"] == 25.0
    assert any("Missing values" in warning for warning in result["warnings"])


def test_identifies_date_column():
    df = pd.DataFrame({
        "Visit_Date": [
            "2026-01-01",
            "2026-01-08",
            "2026-02-01",
            "2026-02-08",
        ],
        "Value": [1.0, 2.0, 3.0, 4.0],
    })

    result = profile_dataframe(df)

    assert result["column_groups"]["date"] == ["Visit_Date"]


def test_flags_repeated_subject_observations_for_confirmation():
    df = pd.DataFrame({
        "Subject_ID": ["S1", "S1", "S2", "S2"],
        "Visit": ["Before", "After", "Before", "After"],
        "Measurement": [10.0, 12.0, 14.0, 15.0],
    })

    result = profile_dataframe(df)

    assert len(result["repeated_observation_candidates"]) == 1
    candidate = result["repeated_observation_candidates"][0]
    assert candidate["identifier"] == "Subject_ID"
    assert candidate["unique_subjects"] == 2
    assert candidate["repeated_subjects"] == 2
    assert candidate["balanced"] is True
    assert result["design_confirmation_required"] is True


def test_does_not_treat_unique_numeric_measurement_as_id_for_small_dataset():
    df = pd.DataFrame({
        "Measurement": [1.2, 2.4, 3.6, 4.8, 5.1],
    })

    result = profile_dataframe(df)

    assert result["column_groups"]["numeric"] == ["Measurement"]


def test_rejects_empty_dataset():
    with pytest.raises(ValueError, match="no data rows"):
        profile_dataframe(pd.DataFrame())


def test_rejects_duplicate_column_names():
    df = pd.DataFrame(
        [[1, 2], [3, 4]],
        columns=["Value", "Value"],
    )

    with pytest.raises(ValueError, match="Duplicate column names"):
        profile_dataframe(df)


def test_two_level_numeric_measurement_is_not_automatically_binary():
    df = pd.DataFrame({
        "Measurement": [5, 10, 5, 10, 5, 10],
    })

    result = profile_dataframe(df)

    assert result["column_groups"]["numeric"] == ["Measurement"]
    assert result["column_groups"]["binary"] == []


def test_two_level_treatment_group_remains_categorical():
    df = pd.DataFrame({
        "Treatment": ["Control", "Drug", "Control", "Drug"],
    })

    result = profile_dataframe(df)

    assert result["column_groups"]["categorical"] == ["Treatment"]
    assert result["column_groups"]["binary"] == []


def test_zero_one_outcome_is_binary():
    df = pd.DataFrame({
        "Outcome": [0, 1, 0, 1, 1, 0],
    })

    result = profile_dataframe(df)

    assert result["column_groups"]["binary"] == ["Outcome"]


def test_yes_no_outcome_is_binary():
    df = pd.DataFrame({
        "Outcome": ["Yes", "No", "Yes", "No"],
    })

    result = profile_dataframe(df)

    assert result["column_groups"]["binary"] == ["Outcome"]


def test_sample_type_is_not_misclassified_as_identifier():
    df = pd.DataFrame({
        "Sample_Type": ["Tumour", "Normal", "Tumour", "Normal"],
        "Measurement": [10.0, 12.0, 15.0, 13.0],
    })

    result = profile_dataframe(df)

    assert "Sample_Type" in result["column_groups"]["categorical"]
    assert "Sample_Type" not in result["column_groups"]["identifier"]


def test_sample_id_remains_an_identifier():
    df = pd.DataFrame({
        "Sample_ID": ["S01", "S02", "S03", "S04"],
        "Measurement": [10.0, 12.0, 15.0, 13.0],
    })

    result = profile_dataframe(df)

    assert "Sample_ID" in result["column_groups"]["identifier"]


def test_recovered_labels_are_binary_outcome_candidates():
    df = pd.DataFrame({
        "Outcome": [
            "Recovered", "NotRecovered",
            "Recovered", "NotRecovered",
        ],
    })

    result = profile_dataframe(df)

    outcome = next(
        col for col in result["columns"]
        if col["name"] == "Outcome"
    )

    assert outcome["type"] == "binary"
    assert outcome["binary_candidate"] is True


def test_two_level_treatment_is_flagged_without_assigning_its_role():
    df = pd.DataFrame({
        "Treatment": ["Control", "Drug", "Control", "Drug"],
    })

    result = profile_dataframe(df)

    treatment = next(
        col for col in result["columns"]
        if col["name"] == "Treatment"
    )

    assert treatment["type"] == "categorical"
    assert treatment["binary_candidate"] is True
    assert "Treatment" in result["column_groups"]["binary_candidates"]


def test_high_uniqueness_numeric_measurements_remain_numeric():
    df = pd.DataFrame({
        "Measurement": [
            1.12, 2.35, 3.41, 4.58, 5.63, 6.77,
            7.82, 8.94, 9.15, 10.28, 11.39, 12.47,
        ],
    })

    result = profile_dataframe(df)

    measurement = next(
        col for col in result["columns"]
        if col["name"] == "Measurement"
    )

    assert result["column_groups"]["numeric"] == ["Measurement"]
    assert result["column_groups"]["identifier"] == []
    assert measurement["possible_identifier"] is True
    assert "confirm its role" in measurement["warning"]
    assert any("researcher review" in warning for warning in result["warnings"])
