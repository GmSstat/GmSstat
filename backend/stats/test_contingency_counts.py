import pandas as pd
import pytest

from stats.contingency_counts import analyze_contingency_data


def test_summarized_counts_auto_uses_fisher_for_sparse_2x2():
    df = pd.DataFrame({
        "Row": ["Control", "Control", "Treatment", "Treatment"],
        "Column": ["Positive", "Negative", "Positive", "Negative"],
        "Count": [2, 8, 7, 3],
    })
    result = analyze_contingency_data(df)
    assert result["input_format"] == "summarized_counts"
    assert result["test_used"] == "fisher_exact"
    assert result["n"] == 20
    assert result["table"] == [[8, 2], [3, 7]]


def test_raw_observations_create_contingency_table():
    df = pd.DataFrame({
        "Treatment": ["Control", "Control", "Treatment", "Treatment"],
        "Response": ["Yes", "No", "Yes", "Yes"],
    })
    result = analyze_contingency_data(df)
    assert result["input_format"] == "raw_observations"
    assert result["n"] == 4
    assert len(result["table"]) == 2
    assert len(result["table"][0]) == 2


def test_count_must_be_whole_number():
    df = pd.DataFrame({
        "Row": ["A", "A", "B", "B"],
        "Column": ["Yes", "No", "Yes", "No"],
        "Count": [1.5, 2, 3, 4],
    })
    with pytest.raises(ValueError, match="whole numbers"):
        analyze_contingency_data(df)


def test_fisher_rejects_larger_than_2x2():
    df = pd.DataFrame({
        "Row": ["A", "A", "B", "B", "C", "C"],
        "Column": ["Yes", "No"] * 3,
        "Count": [4, 5, 6, 7, 8, 9],
    })
    with pytest.raises(ValueError, match="2×2"):
        analyze_contingency_data(df, "fisher_exact")


def test_negative_counts_rejected():
    df = pd.DataFrame({
        "Row": ["A", "A", "B", "B"],
        "Column": ["Yes", "No", "Yes", "No"],
        "Count": [4, -1, 3, 2],
    })
    with pytest.raises(ValueError, match="cannot be negative"):
        analyze_contingency_data(df)


def test_chi_square_returns_statistic_df_and_cramers_v():
    df = pd.DataFrame({
        "Row": ["A", "A", "B", "B"],
        "Column": ["Yes", "No", "Yes", "No"],
        "Count": [30, 20, 10, 40],
    })
    result = analyze_contingency_data(df, "chi_square")
    assert result["test_used"] == "chi_square"
    assert result["statistic_label"] == "Chi-square statistic"
    assert result["test_statistic"] is not None
    assert result["degrees_freedom"] == 1
    assert result["effect_type"] == "cramers_v"
    assert 0 <= result["cramers_v"] <= 1


def test_fisher_does_not_mislabel_odds_ratio_as_chi_square():
    df = pd.DataFrame({
        "Row": ["A", "A", "B", "B"],
        "Column": ["Yes", "No", "Yes", "No"],
        "Count": [2, 8, 7, 3],
    })
    result = analyze_contingency_data(df, "fisher_exact")
    assert result["test_used"] == "fisher_exact"
    assert result["effect_type"] == "odds_ratio"
    assert result["odds_ratio"] is not None
    assert result["test_statistic"] is None
    assert result["statistic_label"] is None
    assert result["degrees_freedom"] is None
    assert result["cramers_v"] is not None


def test_expected_counts_are_returned_for_both_formats():
    df = pd.DataFrame({
        "Treatment": ["Control", "Control", "Treatment", "Treatment"],
        "Response": ["Yes", "No", "Yes", "No"],
    })
    result = analyze_contingency_data(df)
    assert len(result["expected_counts"]) == 2
    assert len(result["expected_counts"][0]) == 2
    assert result["expected_cells_total"] == 4


def test_auto_uses_chi_square_when_sparse_fraction_is_not_over_twenty_percent():
    # A 2x3 table with exactly one of six expected counts below five
    # does not exceed the conventional 20% threshold.
    df = pd.DataFrame({
        "Row": ["A", "A", "A", "B", "B", "B"],
        "Column": ["X", "Y", "Z", "X", "Y", "Z"],
        "Count": [2, 49, 49, 18, 441, 441],
    })
    result = analyze_contingency_data(df)
    assert result["test_used"] == "chi_square"
    assert result["sparse_fraction"] <= 0.20
