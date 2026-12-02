import math

import pytest

from backend.stats.sample_size_engine import (
    solve_one_sample_mean,
    solve_independent_means,
    solve_paired_means,
    solve_one_way_anova,
    estimate_one_mean,
    estimate_one_proportion,
)


def test_cochran_95_percent_benchmark():
    result = estimate_one_proportion(
        proportion=0.5,
        margin_of_error=0.05,
        confidence=0.95,
    )
    assert result["analysis_n"] == 385


def test_cochran_99_percent_benchmark():
    result = estimate_one_proportion(
        proportion=0.5,
        margin_of_error=0.05,
        confidence=0.99,
    )
    assert result["analysis_n"] == 664


def test_cochran_30_percent_benchmark():
    result = estimate_one_proportion(
        proportion=0.3,
        margin_of_error=0.05,
        confidence=0.95,
    )
    assert result["analysis_n"] == 323


def test_cochran_finite_population_correction():
    result = estimate_one_proportion(
        proportion=0.5,
        margin_of_error=0.05,
        confidence=0.95,
        population_size=1000,
    )
    assert result["analysis_n"] == 278


def test_dropout_adjustment():
    result = estimate_one_proportion(
        proportion=0.5,
        margin_of_error=0.05,
        confidence=0.95,
        dropout_rate=0.10,
    )
    assert result["analysis_n"] == 385
    assert result["recruitment_n"] == 428


def test_one_mean_precision():
    result = estimate_one_mean(
        standard_deviation=10,
        margin_of_error=5,
        confidence=0.95,
    )
    assert result["analysis_n"] == 16


def test_one_sample_mean_power():
    result = solve_one_sample_mean(
        effect_size=0.5,
        power=0.80,
        alpha=0.05,
    )
    assert result["analysis_n"] > 0
    assert result["achieved_power"] >= 0.80


def test_independent_means_power():
    result = solve_independent_means(
        effect_size=0.5,
        power=0.80,
        alpha=0.05,
    )
    assert result["n_group_1"] == result["n_group_2"]
    assert result["achieved_power"] >= 0.80


def test_unequal_allocation():
    result = solve_independent_means(
        effect_size=0.5,
        power=0.80,
        allocation_ratio=2,
    )
    assert result["n_group_2"] == 2 * result["n_group_1"]
    assert result["achieved_power"] >= 0.80


def test_paired_means_power():
    result = solve_paired_means(
        effect_size=0.5,
        power=0.80,
    )
    assert result["analysis_n_pairs"] > 0
    assert result["achieved_power"] >= 0.80


def test_anova_power():
    result = solve_one_way_anova(
        effect_size=0.25,
        n_groups=3,
        power=0.80,
    )
    assert result["n_per_group"] > 0
    assert result["achieved_power"] >= 0.80
    assert result["analysis_total_n"] == (
        result["n_per_group"] * 3
    )


def test_anova_accepts_two_groups():
    result = solve_one_way_anova(
        effect_size=0.5,
        n_groups=2,
        power=0.80,
        alpha=0.05,
    )

    assert result["design"] == "one_way_anova"
    assert result["n_groups"] == 2
    assert result["analysis_total_n"] == 2 * result["n_per_group"]
    assert result["achieved_power"] >= 0.80


def test_anova_rejects_fewer_than_two_groups():
    with pytest.raises(ValueError, match="2 and 30"):
        solve_one_way_anova(effect_size=0.5, n_groups=1)


def test_anova_rejects_more_than_thirty_groups():
    with pytest.raises(ValueError, match="2 and 30"):
        solve_one_way_anova(effect_size=0.5, n_groups=31)


def test_invalid_proportion():
    with pytest.raises(ValueError):
        estimate_one_proportion(proportion=1.2)


def test_invalid_alpha():
    with pytest.raises(ValueError):
        solve_one_sample_mean(
            effect_size=0.5,
            alpha=1.2,
        )


def test_invalid_dropout():
    with pytest.raises(ValueError):
        estimate_one_proportion(dropout_rate=1.0)



def test_two_independent_proportions():
    from backend.stats.sample_size_engine import solve_two_proportions

    result = solve_two_proportions(
        proportion_group_1=0.30,
        proportion_group_2=0.50,
        power=0.80,
        alpha=0.05,
    )
    assert result["n_group_1"] > 0
    assert result["n_group_2"] > 0
    assert result["achieved_power"] >= 0.80
    assert result["analysis_total_n"] == (
        result["n_group_1"] + result["n_group_2"]
    )


def test_two_proportions_unequal_allocation():
    from backend.stats.sample_size_engine import solve_two_proportions

    result = solve_two_proportions(
        proportion_group_1=0.30,
        proportion_group_2=0.50,
        allocation_ratio=2,
    )
    assert result["n_group_2"] >= result["n_group_1"] * 2 - 1
    assert result["achieved_power"] >= 0.80


def test_two_proportions_reject_equal_values():
    from backend.stats.sample_size_engine import solve_two_proportions

    with pytest.raises(ValueError):
        solve_two_proportions(0.4, 0.4)


def test_raw_independent_means():
    from backend.stats.sample_size_engine import solve_independent_means_from_raw

    result = solve_independent_means_from_raw(
        mean_group_1=10,
        mean_group_2=15,
        sd_group_1=8,
        sd_group_2=8,
    )
    assert result["effect_size"] == pytest.approx(0.625)
    assert result["achieved_power"] >= 0.80
    assert result["input_mode"] == "raw_values"


def test_raw_one_sample_mean():
    from backend.stats.sample_size_engine import solve_one_sample_mean_from_raw

    result = solve_one_sample_mean_from_raw(
        expected_mean=12,
        null_mean=10,
        standard_deviation=4,
    )
    assert result["effect_size"] == pytest.approx(0.5)
    assert result["achieved_power"] >= 0.80


def test_raw_paired_means():
    from backend.stats.sample_size_engine import solve_paired_means_from_raw

    result = solve_paired_means_from_raw(
        mean_difference=3,
        sd_of_differences=6,
    )
    assert result["effect_size"] == pytest.approx(0.5)
    assert result["achieved_power"] >= 0.80


def test_raw_anova():
    from backend.stats.sample_size_engine import solve_one_way_anova_from_raw

    result = solve_one_way_anova_from_raw(
        group_means=[10, 12, 14],
        common_standard_deviation=4,
    )
    assert result["effect_size"] > 0
    assert result["n_groups"] == 3
    assert result["achieved_power"] >= 0.80


def test_raw_anova_accepts_two_groups():
    from backend.stats.sample_size_engine import solve_one_way_anova_from_raw

    result = solve_one_way_anova_from_raw(
        group_means=[10.0, 13.0],
        common_standard_deviation=5.0,
        power=0.80,
        alpha=0.05,
    )

    assert result["design"] == "one_way_anova"
    assert result["n_groups"] == 2
    assert result["effect_size"] > 0
    assert result["analysis_total_n"] == 2 * result["n_per_group"]


def test_t_based_mean_precision():
    from backend.stats.sample_size_engine import estimate_one_mean_t

    result = estimate_one_mean_t(
        standard_deviation=10,
        margin_of_error=5,
        confidence=0.95,
    )
    assert result["analysis_n"] >= 16
    assert result["achieved_margin_of_error"] <= 5


def test_reject_nan_effect_size():
    from backend.stats.sample_size_engine import solve_one_sample_mean

    with pytest.raises(ValueError):
        solve_one_sample_mean(effect_size=float("nan"))


def test_reject_infinite_standard_deviation():
    from backend.stats.sample_size_engine import estimate_one_mean_t

    with pytest.raises(ValueError):
        estimate_one_mean_t(
            standard_deviation=float("inf"),
            margin_of_error=1,
        )


@pytest.mark.parametrize(
    "confidence",
    [0, 0.3, 0.5, 1, float("nan"), float("inf")],
)
def test_mean_precision_rejects_invalid_confidence(confidence):
    with pytest.raises(ValueError):
        estimate_one_mean(
            standard_deviation=10,
            margin_of_error=2,
            confidence=confidence,
        )


@pytest.mark.parametrize(
    "confidence",
    [0, 0.3, 0.5, 1, float("nan"), float("inf")],
)
def test_proportion_precision_rejects_invalid_confidence(confidence):
    with pytest.raises(ValueError):
        estimate_one_proportion(confidence=confidence)


@pytest.mark.parametrize(
    "confidence",
    [0, 0.3, 0.5, 1, float("nan"), float("inf")],
)
def test_t_mean_precision_rejects_invalid_confidence(confidence):
    from backend.stats.sample_size_engine import estimate_one_mean_t

    with pytest.raises(ValueError):
        estimate_one_mean_t(
            standard_deviation=10,
            margin_of_error=2,
            confidence=confidence,
        )
