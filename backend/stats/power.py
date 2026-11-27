"""
Sample size and power calculations for clinical study design.
Uses statsmodels power solvers.

Exactly one of {effect_size, n, power} should be None; the solver returns it.
"""

import math
from statsmodels.stats.power import TTestIndPower, TTestPower, FTestAnovaPower


def solve_two_sample(effect_size=None, n=None, power=None, alpha=0.05, ratio=1.0):
    solver = TTestIndPower()
    kwargs = {"alpha": alpha, "ratio": ratio, "alternative": "two-sided"}
    if effect_size is not None: kwargs["effect_size"] = effect_size
    if n is not None: kwargs["nobs1"] = n
    if power is not None: kwargs["power"] = power
    solved = solver.solve_power(**kwargs)
    return {
        "design": "two_sample",
        "solved_for": _which(effect_size, n, power),
        "effect_size": effect_size if effect_size is not None else round(float(solved), 4),
        "n_per_group": n if n is not None else math.ceil(float(solved)),
        "power": power if power is not None else round(float(solved), 4),
        "alpha": alpha,
        "effect_size_metric": "cohen_d",
    }


def solve_paired(effect_size=None, n=None, power=None, alpha=0.05):
    solver = TTestPower()
    kwargs = {"alpha": alpha, "alternative": "two-sided"}
    if effect_size is not None: kwargs["effect_size"] = effect_size
    if n is not None: kwargs["nobs"] = n
    if power is not None: kwargs["power"] = power
    solved = solver.solve_power(**kwargs)
    return {
        "design": "paired",
        "solved_for": _which(effect_size, n, power),
        "effect_size": effect_size if effect_size is not None else round(float(solved), 4),
        "n_pairs": n if n is not None else math.ceil(float(solved)),
        "power": power if power is not None else round(float(solved), 4),
        "alpha": alpha,
        "effect_size_metric": "cohen_dz",
    }


def solve_anova(effect_size=None, n_total=None, power=None, alpha=0.05, n_groups=3):
    solver = FTestAnovaPower()
    kwargs = {"alpha": alpha, "k_groups": n_groups}
    if effect_size is not None: kwargs["effect_size"] = effect_size
    if n_total is not None: kwargs["nobs"] = n_total
    if power is not None: kwargs["power"] = power
    solved = solver.solve_power(**kwargs)
    n_per_group = None
    if n_total is None:
        n_total_ceil = math.ceil(float(solved))
        n_per_group = math.ceil(n_total_ceil / n_groups)
    return {
        "design": "anova",
        "solved_for": _which(effect_size, n_total, power),
        "effect_size": effect_size if effect_size is not None else round(float(solved), 4),
        "n_total": n_total if n_total is not None else n_per_group * n_groups,
        "n_per_group": n_per_group,
        "power": power if power is not None else round(float(solved), 4),
        "alpha": alpha,
        "n_groups": n_groups,
        "effect_size_metric": "cohen_f",
    }


def _which(effect_size, n, power):
    if effect_size is None: return "effect_size"
    if n is None: return "sample_size"
    if power is None: return "power"
    return "none"
