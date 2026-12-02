"""
GmS Stat — Sample Size and Statistical Power Engine

Calculations are deterministic. No AI-generated numerical results.

Supported methods:
1. One-sample mean test
2. Two independent means (equal or unequal allocation)
3. Paired mean test
4. One-way ANOVA
5. One-mean precision estimation
6. One-proportion precision estimation (Cochran)

All hypothesis tests are two-sided.
"""

import math

from scipy.stats import (
    norm,
    t,
    nct,
    f,
    ncf,
)

from statsmodels.stats.power import (
    TTestIndPower,
    TTestPower,
    FTestAnovaPower,
    NormalIndPower,
)
from statsmodels.stats.proportion import proportion_effectsize


def _validate_probability(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not 0 < value < 1
    ):
        raise ValueError(f"{name} must be a finite number between 0 and 1.")



def _validate_confidence(value, name="Confidence level"):
    """Require a finite confidence level strictly between 0.5 and 1."""
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not 0.5 < value < 1
    ):
        raise ValueError(
            f"{name} must be greater than 0.5 and less than 1."
        )

def _validate_positive(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} must be a finite number greater than zero.")


def _validate_nonnegative(value, name):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
    ):
        raise ValueError(f"{name} must be a finite non-negative number.")


def _validate_max_n(max_n):
    if isinstance(max_n, bool) or not isinstance(max_n, int) or max_n < 2:
        raise ValueError("Maximum sample size must be an integer of at least 2.")


def _dropout_adjust(n, dropout_rate):
    _validate_nonnegative(dropout_rate, "Dropout rate")
    if dropout_rate >= 1:
        raise ValueError("Dropout rate must be less than 1.")
    return math.ceil(n / (1 - dropout_rate))


def _two_sided_t_power(n, effect_size, alpha, paired=False):
    """Calculate achieved power using a noncentral t distribution."""

    if paired:
        df = n - 1
        nc = effect_size * math.sqrt(n)
    else:
        raise ValueError("Use the independent-groups power function.")

    critical = t.ppf(1 - alpha / 2, df)

    power = (
        nct.cdf(-critical, df, nc)
        + nct.sf(critical, df, nc)
    )

    return float(power)


def _independent_t_power(n1, n2, effect_size, alpha):
    """Welch-style approximate power using pooled standardized effect.

    This is the equal-variance noncentral-t approximation.
    It is not an exact Welch power calculation.
    """

    df = n1 + n2 - 2
    effective_n = (n1 * n2) / (n1 + n2)
    nc = effect_size * math.sqrt(effective_n)

    critical = t.ppf(1 - alpha / 2, df)

    power = (
        nct.cdf(-critical, df, nc)
        + nct.sf(critical, df, nc)
    )

    return float(power)


def solve_one_sample_mean(
    effect_size,
    power=0.80,
    alpha=0.05,
    dropout_rate=0.0,
    max_n=100000,
):
    """One-sample two-sided t-test.

    effect_size = (expected mean - null mean) / SD
    """

    _validate_positive(effect_size, "Effect size")
    _validate_max_n(max_n)
    _validate_probability(power, "Power")
    _validate_probability(alpha, "Alpha")

    solver = TTestPower()

    continuous_n = solver.solve_power(
        effect_size=effect_size,
        power=power,
        alpha=alpha,
        alternative="two-sided",
    )

    analysis_n = math.ceil(float(continuous_n))

    if analysis_n > max_n:
        raise ValueError("Required sample size exceeds the configured limit.")

    achieved = float(
        solver.power(
            effect_size=effect_size,
            nobs=analysis_n,
            alpha=alpha,
            alternative="two-sided",
        )
    )

    return {
        "design": "one_sample_mean",
        "analysis_n": analysis_n,
        "recruitment_n": _dropout_adjust(analysis_n, dropout_rate),
        "achieved_power": achieved,
        "target_power": power,
        "alpha": alpha,
        "effect_size": effect_size,
        "effect_size_metric": "cohen_d",
        "dropout_rate": dropout_rate,
        "sidedness": "two-sided",
        "method": "Noncentral t distribution",
    }


def solve_independent_means(
    effect_size,
    power=0.80,
    alpha=0.05,
    allocation_ratio=1.0,
    dropout_rate=0.0,
    max_n=100000,
):
    """Two independent means.

    allocation_ratio = n_group_2 / n_group_1

    Uses the noncentral-t equal-variance approximation.
    """

    _validate_positive(effect_size, "Effect size")
    _validate_max_n(max_n)
    _validate_probability(power, "Power")
    _validate_probability(alpha, "Alpha")
    _validate_positive(allocation_ratio, "Allocation ratio")

    solver = TTestIndPower()

    continuous_n1 = solver.solve_power(
        effect_size=effect_size,
        power=power,
        alpha=alpha,
        ratio=allocation_ratio,
        alternative="two-sided",
    )

    n1 = math.ceil(float(continuous_n1))
    n2 = math.ceil(n1 * allocation_ratio)

    if n1 + n2 > max_n:
        raise ValueError("Required sample size exceeds the configured limit.")

    achieved = float(
        solver.power(
            effect_size=effect_size,
            nobs1=n1,
            alpha=alpha,
            ratio=n2 / n1,
            alternative="two-sided",
        )
    )

    return {
        "design": "independent_means",
        "n_group_1": n1,
        "n_group_2": n2,
        "analysis_total_n": n1 + n2,
        "recruitment_group_1": _dropout_adjust(n1, dropout_rate),
        "recruitment_group_2": _dropout_adjust(n2, dropout_rate),
        "recruitment_total_n": (
            _dropout_adjust(n1, dropout_rate)
            + _dropout_adjust(n2, dropout_rate)
        ),
        "achieved_power": achieved,
        "target_power": power,
        "alpha": alpha,
        "effect_size": effect_size,
        "effect_size_metric": "cohen_d",
        "allocation_ratio": allocation_ratio,
        "dropout_rate": dropout_rate,
        "sidedness": "two-sided",
        "method": "Noncentral t distribution; equal-variance model",
    }


def solve_paired_means(
    effect_size,
    power=0.80,
    alpha=0.05,
    dropout_rate=0.0,
    max_n=100000,
):
    """Paired two-sided t-test.

    effect_size = mean paired difference / SD of paired differences.
    n is the number of complete pairs.
    """

    _validate_positive(effect_size, "Effect size")
    _validate_max_n(max_n)
    _validate_probability(power, "Power")
    _validate_probability(alpha, "Alpha")

    solver = TTestPower()

    continuous_n = solver.solve_power(
        effect_size=effect_size,
        power=power,
        alpha=alpha,
        alternative="two-sided",
    )

    n_pairs = math.ceil(float(continuous_n))

    if n_pairs > max_n:
        raise ValueError("Required sample size exceeds the configured limit.")

    achieved = _two_sided_t_power(
        n_pairs,
        effect_size,
        alpha,
        paired=True,
    )

    return {
        "design": "paired_means",
        "analysis_n_pairs": n_pairs,
        "recruitment_n_pairs": _dropout_adjust(n_pairs, dropout_rate),
        "analysis_total_observations": 2 * n_pairs,
        "achieved_power": achieved,
        "target_power": power,
        "alpha": alpha,
        "effect_size": effect_size,
        "effect_size_metric": "cohen_dz",
        "dropout_rate": dropout_rate,
        "sidedness": "two-sided",
        "method": "Noncentral t distribution",
    }


def solve_one_way_anova(
    effect_size,
    n_groups,
    power=0.80,
    alpha=0.05,
    dropout_rate=0.0,
    max_n=100000,
):
    """Balanced one-way fixed-effects ANOVA using Cohen's f."""

    _validate_positive(effect_size, "Cohen's f")
    _validate_max_n(max_n)
    _validate_probability(power, "Power")
    _validate_probability(alpha, "Alpha")

    if isinstance(n_groups, bool) or not isinstance(n_groups, int) or not 2 <= n_groups <= 30:
        raise ValueError("One-way ANOVA requires between 2 and 30 groups.")

    solver = FTestAnovaPower()

    continuous_total = solver.solve_power(
        effect_size=effect_size,
        k_groups=n_groups,
        power=power,
        alpha=alpha,
    )

    total = math.ceil(float(continuous_total))
    n_per_group = math.ceil(total / n_groups)
    total = n_per_group * n_groups

    if total > max_n:
        raise ValueError("Required sample size exceeds the configured limit.")

    achieved = float(
        solver.power(
            effect_size=effect_size,
            nobs=total,
            alpha=alpha,
            k_groups=n_groups,
        )
    )

    return {
        "design": "one_way_anova",
        "n_groups": n_groups,
        "n_per_group": n_per_group,
        "analysis_total_n": total,
        "recruitment_per_group": _dropout_adjust(
            n_per_group, dropout_rate
        ),
        "recruitment_total_n": (
            _dropout_adjust(n_per_group, dropout_rate) * n_groups
        ),
        "achieved_power": achieved,
        "target_power": power,
        "alpha": alpha,
        "effect_size": effect_size,
        "effect_size_metric": "cohen_f",
        "dropout_rate": dropout_rate,
        "method": "Noncentral F distribution",
    }


def estimate_one_mean(
    standard_deviation,
    margin_of_error,
    confidence=0.95,
    dropout_rate=0.0,
):
    """Approximate precision-based sample size for one population mean.

    Uses the normal approximation. For small samples, a t-based iterative
    calculation or an appropriate design-specific method is preferable.
    """

    _validate_positive(standard_deviation, "Standard deviation")
    _validate_positive(margin_of_error, "Margin of error")
    _validate_confidence(confidence, "Confidence level")

    z = norm.ppf(1 - (1 - confidence) / 2)

    exact_n = (z * standard_deviation / margin_of_error) ** 2
    analysis_n = math.ceil(exact_n)

    return {
        "design": "one_mean_precision",
        "analysis_n": analysis_n,
        "recruitment_n": _dropout_adjust(analysis_n, dropout_rate),
        "standard_deviation": standard_deviation,
        "margin_of_error": margin_of_error,
        "confidence": confidence,
        "z_value": float(z),
        "dropout_rate": dropout_rate,
        "method": "Normal approximation for mean precision",
        "caution": (
            "Approximate calculation. Consider a t-based method for "
            "small samples or when population SD is estimated."
        ),
    }


def estimate_one_proportion(
    proportion=0.5,
    margin_of_error=0.05,
    confidence=0.95,
    population_size=None,
    dropout_rate=0.0,
):
    """Cochran precision-based sample size for one proportion."""

    if not 0 < proportion < 1:
        raise ValueError("Proportion must be between 0 and 1.")

    _validate_positive(margin_of_error, "Margin of error")
    _validate_confidence(confidence, "Confidence level")

    if margin_of_error >= 1:
        raise ValueError("Margin of error must be less than 1.")

    z = norm.ppf(1 - (1 - confidence) / 2)

    exact_n = (
        z**2 * proportion * (1 - proportion)
        / margin_of_error**2
    )

    n0 = math.ceil(exact_n)
    analysis_n = n0

    if population_size is not None:
        if not isinstance(population_size, int) or population_size < 1:
            raise ValueError("Population size must be a positive integer.")

        # Apply FPC to the unrounded Cochran estimate, then round up.
        corrected_n = exact_n / (
            1 + (exact_n - 1) / population_size
        )
        analysis_n = math.ceil(corrected_n)

    return {
        "design": "one_proportion_precision",
        "n0": n0,
        "analysis_n": analysis_n,
        "recruitment_n": _dropout_adjust(analysis_n, dropout_rate),
        "proportion": proportion,
        "margin_of_error": margin_of_error,
        "confidence": confidence,
        "z_value": float(z),
        "population_size": population_size,
        "finite_population_correction": population_size is not None,
        "dropout_rate": dropout_rate,
        "method": "Cochran proportion formula",
    }


# ============================================================
# GmS Stat Phase 1A additions
# ============================================================

def solve_one_sample_mean_from_raw(
    expected_mean,
    null_mean,
    standard_deviation,
    power=0.80,
    alpha=0.05,
    dropout_rate=0.0,
    max_n=100000,
):
    """One-sample t-test from raw mean, null mean and SD."""
    for value, name in [
        (expected_mean, "Expected mean"),
        (null_mean, "Null mean"),
    ]:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be finite.")

    _validate_positive(standard_deviation, "Standard deviation")
    difference = abs(expected_mean - null_mean)
    if difference == 0:
        raise ValueError("Expected mean must differ from the null mean.")

    effect_size = difference / standard_deviation
    result = solve_one_sample_mean(
        effect_size=effect_size,
        power=power,
        alpha=alpha,
        dropout_rate=dropout_rate,
        max_n=max_n,
    )
    result.update({
        "input_mode": "raw_values",
        "expected_mean": expected_mean,
        "null_mean": null_mean,
        "standard_deviation": standard_deviation,
        "expected_mean_difference": difference,
    })
    return result


def solve_independent_means_from_raw(
    mean_group_1,
    mean_group_2,
    sd_group_1,
    sd_group_2,
    power=0.80,
    alpha=0.05,
    allocation_ratio=1.0,
    dropout_rate=0.0,
    max_n=100000,
):
    """Independent-means planning using a pooled-SD Cohen d.

    This method assumes a common within-group variance for planning.
    It is not a Welch-specific power calculation.
    """
    values = [
        (mean_group_1, "Group 1 mean"),
        (mean_group_2, "Group 2 mean"),
    ]
    for value, name in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be finite.")

    _validate_positive(sd_group_1, "Group 1 standard deviation")
    _validate_positive(sd_group_2, "Group 2 standard deviation")

    pooled_sd = math.sqrt((sd_group_1 ** 2 + sd_group_2 ** 2) / 2)
    difference = abs(mean_group_1 - mean_group_2)
    if difference == 0:
        raise ValueError("The expected group means must be different.")

    effect_size = difference / pooled_sd
    result = solve_independent_means(
        effect_size=effect_size,
        power=power,
        alpha=alpha,
        allocation_ratio=allocation_ratio,
        dropout_rate=dropout_rate,
        max_n=max_n,
    )
    result.update({
        "input_mode": "raw_values",
        "mean_group_1": mean_group_1,
        "mean_group_2": mean_group_2,
        "sd_group_1": sd_group_1,
        "sd_group_2": sd_group_2,
        "pooled_sd_for_planning": pooled_sd,
        "expected_mean_difference": difference,
        "assumption": "Common within-group variance for pooled-SD planning.",
    })
    return result


def solve_paired_means_from_raw(
    mean_difference,
    sd_of_differences,
    power=0.80,
    alpha=0.05,
    dropout_rate=0.0,
    max_n=100000,
):
    """Paired t-test from expected paired difference and its SD."""
    if isinstance(mean_difference, bool) or not isinstance(mean_difference, (int, float)) or not math.isfinite(mean_difference):
        raise ValueError("Mean paired difference must be finite.")
    _validate_positive(sd_of_differences, "SD of paired differences")

    difference = abs(mean_difference)
    if difference == 0:
        raise ValueError("Expected paired difference must not be zero.")

    effect_size = difference / sd_of_differences
    result = solve_paired_means(
        effect_size=effect_size,
        power=power,
        alpha=alpha,
        dropout_rate=dropout_rate,
        max_n=max_n,
    )
    result.update({
        "input_mode": "raw_values",
        "mean_difference": mean_difference,
        "sd_of_differences": sd_of_differences,
    })
    return result


def solve_one_way_anova_from_raw(
    group_means,
    common_standard_deviation,
    power=0.80,
    alpha=0.05,
    dropout_rate=0.0,
    max_n=100000,
):
    """Balanced one-way ANOVA from group means and common within-group SD."""
    if not isinstance(group_means, list) or not 2 <= len(group_means) <= 30:
        raise ValueError("Enter between 2 and 30 group means.")

    for index, value in enumerate(group_means, start=1):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"Group mean {index} must be finite.")

    _validate_positive(common_standard_deviation, "Common standard deviation")

    grand_mean = sum(group_means) / len(group_means)
    variance_of_means = sum(
        (value - grand_mean) ** 2 for value in group_means
    ) / len(group_means)

    effect_size = math.sqrt(variance_of_means) / common_standard_deviation
    if effect_size <= 0:
        raise ValueError("At least two group means must differ.")

    result = solve_one_way_anova(
        effect_size=effect_size,
        n_groups=len(group_means),
        power=power,
        alpha=alpha,
        dropout_rate=dropout_rate,
        max_n=max_n,
    )
    result.update({
        "input_mode": "raw_values",
        "group_means": group_means,
        "grand_mean": grand_mean,
        "common_standard_deviation": common_standard_deviation,
        "effect_size_metric": "cohen_f",
        "effect_size_calculation": "SD of equally weighted group means divided by common within-group SD.",
    })
    return result


def solve_two_proportions(
    proportion_group_1,
    proportion_group_2,
    power=0.80,
    alpha=0.05,
    allocation_ratio=1.0,
    dropout_rate=0.0,
    max_n=100000,
):
    """Two independent proportions using the arcsine effect-size approximation.

    allocation_ratio = n_group_2 / n_group_1.
    This is a normal-approximation planning method, not an exact test.
    """
    for value, name in [
        (proportion_group_1, "Group 1 proportion"),
        (proportion_group_2, "Group 2 proportion"),
    ]:
        _validate_probability(value, name)

    _validate_probability(power, "Power")
    _validate_probability(alpha, "Alpha")
    _validate_positive(allocation_ratio, "Allocation ratio")
    _validate_max_n(max_n)
    _validate_nonnegative(dropout_rate, "Dropout rate")
    if dropout_rate >= 1:
        raise ValueError("Dropout rate must be less than 1.")

    if proportion_group_1 == proportion_group_2:
        raise ValueError("The two expected proportions must differ.")

    effect_size = abs(float(proportion_effectsize(
        proportion_group_1, proportion_group_2
    )))

    solver = NormalIndPower()
    continuous_n1 = solver.solve_power(
        effect_size=effect_size,
        power=power,
        alpha=alpha,
        ratio=allocation_ratio,
        alternative="two-sided",
    )

    n1 = max(2, math.ceil(float(continuous_n1)))
    n2 = max(2, math.ceil(n1 * allocation_ratio))

    while True:
        achieved = float(solver.power(
            effect_size=effect_size,
            nobs1=n1,
            alpha=alpha,
            ratio=n2 / n1,
            alternative="two-sided",
        ))
        if achieved >= power:
            break
        n1 += 1
        n2 = max(2, math.ceil(n1 * allocation_ratio))
        if n1 + n2 > max_n:
            raise ValueError("Required sample size exceeds the configured limit.")

    if n1 + n2 > max_n:
        raise ValueError("Required sample size exceeds the configured limit.")

    recruit1 = _dropout_adjust(n1, dropout_rate)
    recruit2 = _dropout_adjust(n2, dropout_rate)

    return {
        "design": "two_independent_proportions",
        "n_group_1": n1,
        "n_group_2": n2,
        "analysis_total_n": n1 + n2,
        "recruitment_group_1": recruit1,
        "recruitment_group_2": recruit2,
        "recruitment_total_n": recruit1 + recruit2,
        "proportion_group_1": proportion_group_1,
        "proportion_group_2": proportion_group_2,
        "absolute_proportion_difference": abs(proportion_group_1 - proportion_group_2),
        "effect_size": effect_size,
        "effect_size_metric": "Cohen h",
        "allocation_ratio": allocation_ratio,
        "achieved_power": achieved,
        "target_power": power,
        "alpha": alpha,
        "dropout_rate": dropout_rate,
        "sidedness": "two-sided",
        "method": "Normal approximation using arcsine (Cohen h) effect size.",
        "caution": "For small expected cell counts or rare outcomes, consider exact or score-based methods and specialist review.",
    }


def estimate_one_mean_t(
    standard_deviation,
    margin_of_error,
    confidence=0.95,
    dropout_rate=0.0,
    max_n=100000,
):
    """Iterative t-based sample size for a confidence interval around one mean."""
    _validate_positive(standard_deviation, "Standard deviation")
    _validate_positive(margin_of_error, "Margin of error")
    _validate_confidence(confidence, "Confidence level")
    _validate_max_n(max_n)
    _validate_nonnegative(dropout_rate, "Dropout rate")
    if dropout_rate >= 1:
        raise ValueError("Dropout rate must be less than 1.")

    alpha = 1 - confidence
    n = 2
    while n <= max_n:
        critical = float(t.ppf(1 - alpha / 2, n - 1))
        half_width = critical * standard_deviation / math.sqrt(n)
        if half_width <= margin_of_error:
            break
        n += 1

    if n > max_n:
        raise ValueError("Required sample size exceeds the configured limit.")

    return {
        "design": "one_mean_precision_t",
        "analysis_n": n,
        "recruitment_n": _dropout_adjust(n, dropout_rate),
        "standard_deviation": standard_deviation,
        "margin_of_error": margin_of_error,
        "confidence": confidence,
        "achieved_margin_of_error": half_width,
        "dropout_rate": dropout_rate,
        "method": "Iterative Student t confidence-interval precision calculation.",
    }
