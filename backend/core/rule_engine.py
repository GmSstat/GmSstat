"""
GmSSTAT Reasoning Engine — Weighted test selection with explanations.

Instead of hard-coded rules, every candidate test is scored against the data.
The highest-scoring test wins, and the engine explains WHY.
"""
from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class TestDecision:
    test: str
    label: str
    error_bar: str
    plot: str
    reason: str
    effect_size: str
    is_parametric: bool
    # NEW: reasoning fields
    alternatives: List[dict] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    score: float = 0.0
    citation: str = ""


# ═══════════════════════════════════════════════════════
# SCORING ENGINE
# ═══════════════════════════════════════════════════════

def _score_test(test_id: str, data_type: str, n_groups: int, paired: bool,
                n: int, normal: Optional[bool], equal_var: Optional[bool]) -> float:
    """Return a 0–100 score for a candidate test."""
    score = 50.0  # baseline

    # ---- data type match ----
    if data_type == "continuous":
        if test_id in ("welch_ttest", "student_ttest", "paired_ttest", "one_sample_ttest",
                       "one_way_anova", "welch_anova", "rm_anova"):
            score += 20
        elif test_id in ("mann_whitney", "wilcoxon", "kruskal_wallis", "friedman"):
            score += 10
        else:
            score -= 30  # wrong category
    elif data_type == "binary":
        if test_id in ("fisher_exact", "chi_square", "mcnemar", "chi_square_trend"):
            score += 20
        else:
            score -= 30
    elif data_type == "survival":
        if test_id in ("logrank", "cox_regression"):
            score += 20
        else:
            score -= 30

    # ---- group count match ----
    if n_groups == 1 and test_id not in ("one_sample_ttest",):
        score -= 40
    if n_groups == 2 and test_id in ("one_way_anova", "welch_anova", "kruskal_wallis"):
        score -= 25
    if n_groups >= 3 and test_id in ("welch_ttest", "student_ttest", "mann_whitney"):
        score -= 40

    # ---- paired vs unpaired ----
    if paired:
        if test_id in ("paired_ttest", "wilcoxon", "rm_anova", "friedman"):
            score += 15
        elif test_id in ("welch_ttest", "student_ttest", "mann_whitney", "one_way_anova"):
            score -= 30
    else:
        if test_id in ("paired_ttest", "wilcoxon", "rm_anova", "friedman"):
            score -= 30

    # ---- normality ----
    if data_type == "continuous" and n >= 5:
        if normal is True:
            if test_id in ("welch_ttest", "student_ttest", "paired_ttest", "one_way_anova", "welch_anova", "rm_anova"):
                score += 15
            elif test_id in ("mann_whitney", "wilcoxon", "kruskal_wallis", "friedman"):
                score -= 10
        elif normal is False:
            if test_id in ("mann_whitney", "wilcoxon", "kruskal_wallis", "friedman"):
                score += 15
            elif test_id in ("welch_ttest", "student_ttest", "paired_ttest", "one_way_anova"):
                score -= 5

    # ---- variance ----
    if data_type == "continuous" and equal_var is False:
        if test_id in ("welch_ttest", "welch_anova"):
            score += 15
        elif test_id in ("student_ttest", "one_way_anova"):
            score -= 10

    # ---- sample size (large sample override) ----
    if n > 5000:
        # Normality is meaningless at huge n; prefer parametric
        if test_id in ("welch_ttest", "welch_anova", "one_way_anova", "paired_ttest"):
            score += 10
        elif test_id in ("mann_whitney", "kruskal_wallis", "wilcoxon"):
            score -= 10

    # ---- small sample warnings ----
    if n < 10 and test_id in ("fisher_exact", "one_sample_ttest"):
        score += 10  # Fisher is exact, works with small n

    return max(0, min(100, score))


# ═══════════════════════════════════════════════════════
# CANDIDATE TESTS
# ═══════════════════════════════════════════════════════

def _candidates(data_type: str, n_groups: int, paired: bool) -> List[str]:
    """Return the full list of tests that COULD apply."""
    if data_type == "continuous":
        if n_groups == 1:
            return ["one_sample_ttest"]
        if n_groups == 2:
            if paired:
                return ["paired_ttest", "wilcoxon"]
            return ["welch_ttest", "student_ttest", "mann_whitney"]
        # 3+
        if paired:
            return ["rm_anova", "friedman"]
        return ["one_way_anova", "welch_anova", "kruskal_wallis"]

    if data_type == "binary":
        if n_groups == 2:
            return ["fisher_exact", "mcnemar"] if paired else ["fisher_exact", "chi_square"]
        return ["chi_square", "chi_square_trend"]

    if data_type == "survival":
        return ["logrank", "cox_regression"] if n_groups >= 3 else ["logrank"]

    return []


# ═══════════════════════════════════════════════════════
# TEST METADATA
# ═══════════════════════════════════════════════════════

TEST_META = {
    "one_sample_ttest": {"label": "One-sample t-test", "error_bar": "95ci", "plot": "histogram",
                          "effect": "cohen_d", "param": True,
                          "citation": "GmSSTAT Statistics Guide, Chapter 3"},
    "welch_ttest": {"label": "Welch's t-test", "error_bar": "95ci", "plot": "column_scatter",
                     "effect": "cohen_d", "param": True,
                     "citation": "Delacre et al. 2017, Int. Rev. Soc. Psych."},
    "student_ttest": {"label": "Student's t-test", "error_bar": "95ci", "plot": "column_scatter",
                       "effect": "cohen_d", "param": True,
                       "citation": "GmSSTAT Statistics Guide, Chapter 4"},
    "paired_ttest": {"label": "Paired t-test", "error_bar": "95ci", "plot": "paired_line",
                      "effect": "cohen_d", "param": True,
                      "citation": "GmSSTAT Statistics Guide, Chapter 5"},
    "mann_whitney": {"label": "Mann-Whitney U", "error_bar": "iqr", "plot": "boxplot",
                      "effect": "rank_biserial", "param": False,
                      "citation": "GmSSTAT Statistics Guide, Chapter 6"},
    "wilcoxon": {"label": "Wilcoxon signed-rank", "error_bar": "iqr", "plot": "paired_line",
                  "effect": "rank_biserial", "param": False,
                  "citation": "GmSSTAT Statistics Guide, Chapter 7"},
    "one_way_anova": {"label": "One-way ANOVA", "error_bar": "95ci", "plot": "grouped_bar_scatter",
                       "effect": "eta_squared", "param": True,
                       "citation": "GmSSTAT Statistics Guide, Chapter 8"},
    "welch_anova": {"label": "Welch's ANOVA", "error_bar": "95ci", "plot": "grouped_bar_scatter",
                     "effect": "eta_squared", "param": True,
                     "citation": "Welch 1951, Biometrika"},
    "kruskal_wallis": {"label": "Kruskal-Wallis", "error_bar": "iqr", "plot": "boxplot",
                        "effect": "epsilon_squared", "param": False,
                        "citation": "GmSSTAT Statistics Guide, Chapter 9"},
    "rm_anova": {"label": "Repeated-measures ANOVA", "error_bar": "95ci", "plot": "grouped_bar_scatter",
                  "effect": "eta_squared", "param": True,
                  "citation": "GmSSTAT Statistics Guide, Chapter 10"},
    "friedman": {"label": "Friedman test", "error_bar": "iqr", "plot": "boxplot",
                  "effect": "kendall_w", "param": False,
                  "citation": "GmSSTAT Statistics Guide, Chapter 11"},
    "fisher_exact": {"label": "Fisher's exact test", "error_bar": "proportion_ci", "plot": "grouped_bar",
                      "effect": "odds_ratio", "param": False,
                      "citation": "GmSSTAT Statistics Guide, Chapter 12"},
    "chi_square": {"label": "Chi-square test", "error_bar": "proportion_ci", "plot": "grouped_bar",
                    "effect": "cramers_v", "param": False,
                    "citation": "GmSSTAT Statistics Guide, Chapter 13"},
    "chi_square_trend": {"label": "Chi-square trend", "error_bar": "proportion_ci", "plot": "grouped_bar",
                          "effect": "trend_r", "param": False,
                          "citation": "Cochran-Armitage trend test"},
    "mcnemar": {"label": "McNemar's test", "error_bar": "proportion_ci", "plot": "grouped_bar",
                 "effect": "mcnemar_diff", "param": False,
                 "citation": "GmSSTAT Statistics Guide, Chapter 14"},
    "logrank": {"label": "Log-rank test", "error_bar": "none", "plot": "kaplan_meier",
                 "effect": "hazard_ratio", "param": False,
                 "citation": "GmSSTAT Statistics Guide, Survival chapter"},
    "cox_regression": {"label": "Cox regression", "error_bar": "hr_ci", "plot": "forest_plot",
                        "effect": "hazard_ratio", "param": False,
                        "citation": "GmSSTAT Statistics Guide, Cox chapter"},
}


# ═══════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════


def _plain_reason(winner_id: str, normal, equal_var, n: int, n_groups: int, paired: bool) -> str:
    """Return a plain-English one-paragraph explanation of why this test."""
    if winner_id == "welch_ttest":
        if equal_var is False:
            return ("Your two groups have different amounts of spread (variance), so I'm using Welch's t-test. "
                    "It's the same idea as a regular t-test but doesn't assume the groups are equally variable — "
                    "which is safer and what modern journals prefer.")
        return ("You have two independent groups with continuous data — the classic t-test situation. "
                "I'm using Welch's version (not the older Student's version) because it's more robust: "
                "it works correctly even if your two groups happen to have slightly different variances.")

    if winner_id == "paired_ttest":
        return ("You measured the same subjects twice (before/after), so a paired t-test is the right choice. "
                "It compares each subject to themselves, which cancels out natural differences between subjects "
                "and makes it much more sensitive to real changes.")

    if winner_id == "student_ttest":
        return ("You have two independent groups with continuous data and equal variances, so Student's t-test is appropriate. "
                "It pools the variance from both groups for a more powerful comparison.")

    if winner_id == "mann_whitney":
        return ("Your data doesn't follow a normal (bell-curve) distribution, so I'm using Mann-Whitney. "
                "It compares the ranks of values instead of raw numbers, which means a few extreme outliers "
                "won't throw off the result. Think of it as: 'are the values in group A generally higher than group B?'")

    if winner_id == "wilcoxon":
        return ("You measured the same subjects twice AND the data isn't normal. "
                "Wilcoxon signed-rank is the paired version of Mann-Whitney — it ranks each subject's change.")

    if winner_id == "one_way_anova":
        return ("You have 3 or more independent groups with continuous data. ANOVA compares all groups at once "
                "instead of running separate t-tests — this avoids 'multiple comparison inflation' where running 3 t-tests "
                "inflates your false-positive rate to ~14%.")

    if winner_id == "welch_anova":
        return ("You have 3+ groups with different variances. Welch's ANOVA doesn't assume equal spread, "
                "so it's the safe choice when groups differ in variability.")

    if winner_id == "kruskal_wallis":
        return ("You have 3+ groups and your data isn't normal. Kruskal-Wallis is the non-parametric version of ANOVA — "
                "it compares the ranks across all groups at once.")

    if winner_id == "fisher_exact":
        return ("You're comparing two categorical outcomes (yes/no, recovered/not recovered). "
                "Fisher's exact computes the true probability exactly — no approximations — "
                "which is safer than chi-square when sample sizes are small.")

    if winner_id == "chi_square":
        return ("You're comparing categorical counts across multiple categories. "
                "Chi-square tests whether the observed counts differ from what we'd expect if there were no association.")

    if winner_id == "logrank":
        return ("You have time-to-event data. Log-rank compares the full survival curves between groups — "
                "not just whether people survived, but WHEN they survived.")

    if winner_id == "cox_regression":
        return ("You have time-to-event data with multiple groups and want to adjust for confounders. "
                "Cox regression gives you hazard ratios while controlling for other variables.")

    return "Based on your data shape, this is the recommended statistical test."


def select_test(data_type: str, n_groups: int, paired: bool = False,
                n: int = 0, normal: Optional[bool] = None,
                equal_var: Optional[bool] = None) -> TestDecision:
    """
    Score every candidate, pick the winner, build the explanation.
    """
    candidates = _candidates(data_type, n_groups, paired)
    if not candidates:
        raise ValueError(f"No test available for {data_type}, {n_groups} groups, paired={paired}")

    scored = []
    for test_id in candidates:
        s = _score_test(test_id, data_type, n_groups, paired, n, normal, equal_var)
        scored.append((test_id, s))

    scored.sort(key=lambda x: x[1], reverse=True)
    winner_id, winner_score = scored[0]

    # Build explanations
    reasons = []
    warnings = []

    # Main reason
    meta = TEST_META[winner_id]
    reasons.append(_plain_reason(winner_id, normal, equal_var, n, n_groups, paired))

    # Why the runner-ups lost
    alternatives = []
    for alt_id, alt_score in scored[1:]:
        alt_meta = TEST_META[alt_id]
        reason_why = _explain_rejection(alt_id, winner_id, normal, equal_var, n, n_groups, paired)
        alternatives.append({
            "test": alt_id,
            "label": alt_meta["label"],
            "score": alt_score,
            "why_not": reason_why,
        })

    # Warnings based on assumptions
    if normal is False and meta["param"]:
        warnings.append(
            f"⚠ Data looks non-normal. {meta['label']} is still the best fit, but "
            f"check residuals. If in doubt, {alternatives[0]['label'] if alternatives else 'a non-parametric test'} is a safer fallback."
        )
    if equal_var is False and winner_id in ("student_ttest", "one_way_anova"):
        warnings.append("⚠ Variances differ across groups. Welch's variant would be safer.")
    if n < 5:
        warnings.append(f"⚠ Very small sample (n={n}). Results may be unreliable; collect more data.")
    if n > 5000 and meta["param"]:
        warnings.append(f"⚠ Large sample (n={n}). p-values will be very small even for trivial effects — focus on effect size.")

    return TestDecision(
        test=winner_id,
        label=meta["label"],
        error_bar=meta["error_bar"],
        plot=meta["plot"],
        reason=" ".join(reasons),
        effect_size=meta["effect"],
        is_parametric=meta["param"],
        alternatives=alternatives,
        warnings=warnings,
        score=winner_score,
        citation=meta["citation"],
    )


def _explain_rejection(alt_id: str, winner_id: str, normal: Optional[bool],
                        equal_var: Optional[bool], n: int, n_groups: int, paired: bool) -> str:
    """Produce a plain-English reason for why a test was NOT chosen."""
    alt = TEST_META[alt_id]
    winner = TEST_META[winner_id]

    # Parametric vs non-parametric
    if alt["param"] and not winner["param"]:
        return f"Parametric test requires normality; your data is non-normal, so {alt['label']} is a risky choice."
    if not alt["param"] and winner["param"]:
        return f"{alt['label']} is non-parametric and less powerful than {winner['label']} when data is normal."

    # Variance
    if alt_id in ("student_ttest", "one_way_anova") and equal_var is False:
        return f"{alt['label']} assumes equal variances, but yours differ."

    # Sample size
    if alt_id == "fisher_exact" and n > 100:
        return f"Fisher's exact is designed for small tables; with n={n}, chi-square is more standard."

    if alt_id in ("welch_ttest", "welch_anova"):
        return f"{alt['label']} is a more conservative variant; {winner['label']} is preferred when variances are roughly equal."

    return (f"{alt['label']} is a valid alternative, but {winner['label']} fits your specific data shape better. "
            f"See the main recommendation above for details.")
