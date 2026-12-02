import pandas as pd
import pytest

from stats.posthoc import run_posthoc


def sample_data():
    return pd.DataFrame({
        "group": ["Control"] * 5 + ["TreatmentA"] * 5 + ["TreatmentB"] * 5,
        "value": [1, 2, 2, 3, 2, 5, 6, 5, 7, 6, 9, 8, 10, 9, 11],
    })


def test_tukey_after_anova():
    result = run_posthoc(sample_data(), "value", "group", "one_way_anova")
    assert result["method"] == "Tukey HSD"
    assert len(result["comparisons"]) == 3
    assert all("p_adjusted" in x for x in result["comparisons"])


def test_games_howell_after_welch_anova():
    result = run_posthoc(sample_data(), "value", "group", "welch_anova")
    assert result["method"] == "Games-Howell"
    assert len(result["comparisons"]) == 3


def test_dunn_after_kruskal():
    result = run_posthoc(
        sample_data(), "value", "group", "kruskal_wallis",
        correction="holm"
    )
    assert result["method"] == "Dunn's pairwise test"
    assert result["correction"] == "Holm"
    assert len(result["comparisons"]) == 3
    assert all(x["p_adjusted"] >= x["p_raw"] for x in result["comparisons"])


def test_rejects_unsupported_main_test():
    with pytest.raises(ValueError, match="currently supported"):
        run_posthoc(sample_data(), "value", "group", "student_ttest")


def test_rejects_wrong_posthoc_method():
    with pytest.raises(ValueError, match="recommends"):
        run_posthoc(
            sample_data(), "value", "group", "one_way_anova",
            method="dunn"
        )


def test_returns_group_descriptive_statistics_and_mean_ranking():
    result = run_posthoc(sample_data(), "value", "group", "one_way_anova")

    summaries = {item["group"]: item for item in result["group_summaries"]}

    assert set(summaries) == {"Control", "TreatmentA", "TreatmentB"}
    assert summaries["Control"]["n"] == 5
    assert summaries["Control"]["mean"] == pytest.approx(2.0)
    assert summaries["TreatmentA"]["mean"] == pytest.approx(5.8)
    assert summaries["TreatmentB"]["mean"] == pytest.approx(9.4)
    assert summaries["Control"]["sd"] is not None
    assert summaries["Control"]["median"] == pytest.approx(2.0)

    assert result["highest_mean"] == pytest.approx(9.4)
    assert result["lowest_mean"] == pytest.approx(2.0)
    assert result["highest_mean_groups"] == ["TreatmentB"]
    assert result["lowest_mean_groups"] == ["Control"]
    assert "family-wise error rate" in result["method_rationale"]


def test_dunn_explanation_distinguishes_mean_ranks_from_raw_means():
    result = run_posthoc(
        sample_data(), "value", "group", "kruskal_wallis"
    )
    assert "mean ranks" in result["method_rationale"]
    assert len(result["group_summaries"]) == 3


def test_equal_group_means_are_all_reported_as_highest_and_lowest():
    df = pd.DataFrame({
        "group": ["A"] * 3 + ["B"] * 3 + ["C"] * 3,
        "value": [2, 3, 4, 2, 3, 4, 8, 9, 10],
    })
    result = run_posthoc(df, "value", "group", "one_way_anova")
    assert set(result["highest_mean_groups"]) == {"C"}
    assert set(result["lowest_mean_groups"]) == {"A", "B"}


def test_requires_three_groups():
    df = sample_data()
    df = df[df["group"] != "TreatmentB"]
    with pytest.raises(ValueError, match="at least three"):
        run_posthoc(df, "value", "group", "one_way_anova")
