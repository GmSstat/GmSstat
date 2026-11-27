"""
Cochran's sample size formula for estimating a population proportion.

n₀ = (Z² × p × (1 - p)) / e²
Finite population correction: n = n₀ / (1 + (n₀ - 1) / N)
"""
import math


def z_score_for_confidence(confidence: float) -> float:
    """Return the two-tailed Z-score for a given confidence level."""
    # Common values
    table = {
        0.90: 1.6449,
        0.95: 1.9600,
        0.99: 2.5758,
        0.999: 3.2905,
    }
    if confidence in table:
        return table[confidence]
    # Fallback: approximate using inverse normal
    from scipy.stats import norm
    return float(norm.ppf(1 - (1 - confidence) / 2))


def cochran_sample_size(
    proportion: float = 0.5,
    confidence: float = 0.95,
    margin_of_error: float = 0.05,
    population_size: int = None,
) -> dict:
    """
    Compute the required sample size to estimate a proportion with a given
    precision, using Cochran's formula.

    Args:
        proportion: expected proportion (0-1). Use 0.5 if unknown (maximizes n).
        confidence: confidence level (0.90, 0.95, 0.99, etc.)
        margin_of_error: half-width of the confidence interval (e.g., 0.05 = ±5%)
        population_size: total population size (optional, for finite correction)

    Returns:
        dict with required sample size, formula breakdown, and interpretation.
    """
    if not 0 < proportion < 1:
        raise ValueError("Proportion must be between 0 and 1 (exclusive).")
    if not 0.5 <= confidence < 1:
        raise ValueError("Confidence must be between 0.5 and 1.")
    if not 0 < margin_of_error < 1:
        raise ValueError("Margin of error must be between 0 and 1.")

    z = z_score_for_confidence(confidence)
    p = proportion
    q = 1 - p
    e = margin_of_error

    n0 = (z * z * p * q) / (e * e)
    n0_ceil = math.ceil(n0)

    result = {
        "formula": "cochran",
        "n0_exact": round(n0, 2),
        "n0": n0_ceil,
        "z_score": round(z, 4),
        "proportion": p,
        "confidence": confidence,
        "margin_of_error": e,
        "margin_pct": round(e * 100, 2),
        "finite_correction_applied": False,
    }

    if population_size is not None and population_size > 0:
        n_adj = n0_ceil / (1 + (n0_ceil - 1) / population_size)
        n_adj_ceil = math.ceil(n_adj)
        result["n_finite"] = n_adj_ceil
        result["population_size"] = population_size
        result["finite_correction_applied"] = True
        result["final_n"] = n_adj_ceil
    else:
        result["final_n"] = n0_ceil

    # Interpretation
    interpretation = (
        f"To estimate a proportion of {p*100:.0f}% within ±{e*100:.1f}% "
        f"at {confidence*100:.0f}% confidence, you need {result['final_n']} participants. "
    )
    if result["finite_correction_applied"]:
        interpretation += (
            f"(Adjusted from {n0_ceil} using a finite population of {population_size:,}.)"
        )
    else:
        interpretation += (
            f"(This assumes an infinite population. If your total population is small, "
            f"the required number will be lower.)"
        )
    result["interpretation"] = interpretation

    # Effect of proportion on sample size (educational)
    if p == 0.5:
        result["note"] = "p = 0.5 gives the maximum sample size — safest when you don't know the expected proportion."
    else:
        max_n = math.ceil((z * z * 0.5 * 0.5) / (e * e))
        result["note"] = (
            f"If you're unsure about the expected proportion, using p=0.5 would require {max_n} "
            f"participants (more conservative)."
        )

    return result
