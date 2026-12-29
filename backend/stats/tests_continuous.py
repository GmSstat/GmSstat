import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)
warnings.filterwarnings("ignore", message="One or more sample arguments is too small")
"""
Complete continuous test engine — every test the rule engine can request.
"""
import numpy as np
import pandas as pd
import pingouin as pg
from scipy import stats
from statsmodels.stats.multicomp import pairwise_tukeyhsd


def _split_groups(df, outcome, group):
    out = []
    for label, sub in df.groupby(group):
        arr = pd.to_numeric(sub[outcome], errors="coerce").dropna().to_numpy(dtype=float)
        if len(arr) > 0:
            out.append((str(label), arr))
    return out


def run_continuous_test(df, outcome, group, test_name, alpha=0.05):
    groups = _split_groups(df, outcome, group)
    if len(groups) < 2 and test_name not in ("one_sample_ttest",):
        raise ValueError(f"Need at least 2 groups, got {len(groups)}")

    arrays = [g[1] for g in groups]
    labels = [g[0] for g in groups]

    # ═══════════════════════════════════════════════════════════
    # TWO-GROUP TESTS
    # ═══════════════════════════════════════════════════════════
    if test_name in ("welch_ttest", "student_ttest", "mann_whitney", "paired_ttest", "wilcoxon"):
        if len(groups) != 2:
            raise ValueError(f"{test_name} requires exactly 2 groups, got {len(groups)}")
        a, b = arrays
        n_total = len(a) + len(b)

        if test_name == "welch_ttest":
            t, p = stats.ttest_ind(a, b, equal_var=False)
            return _result("Welch's t-test", p, _cohen_d(a, b), "cohen_d", n=n_total)

        if test_name == "student_ttest":
            t, p = stats.ttest_ind(a, b, equal_var=True)
            return _result("Student's t-test", p, _cohen_d(a, b), "cohen_d", n=n_total)

        if test_name == "mann_whitney":
            u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
            return _result("Mann-Whitney U", p, _rank_biserial(a, b), "rank_biserial", n=n_total)

        if test_name == "paired_ttest":
            if len(a) != len(b):
                raise ValueError(f"Paired t-test requires equal n, got {len(a)} vs {len(b)}")
            t, p = stats.ttest_rel(a, b)
            return _result("Paired t-test", p, _cohen_d_paired(a, b), "cohen_d", n=len(a))

        if test_name == "wilcoxon":
            if len(a) != len(b):
                raise ValueError(f"Wilcoxon requires equal n, got {len(a)} vs {len(b)}")
            try:
                stat, p = stats.wilcoxon(a, b)
            except Exception:
                stat, p = stats.wilcoxon(a, b, zero_method="wilcox")
            r = stat / (len(a) * (len(a) + 1) / 2)
            return _result("Wilcoxon signed-rank", p, float(r), "rank_biserial", n=len(a))

    # ═══════════════════════════════════════════════════════════
    # ONE-SAMPLE
    # ═══════════════════════════════════════════════════════════
    if test_name == "one_sample_ttest":
        all_vals = np.concatenate(arrays)
        t, p = stats.ttest_1samp(all_vals, popmean=0)
        d = float(all_vals.mean() / all_vals.std(ddof=1)) if all_vals.std(ddof=1) > 0 else 0
        return _result("One-sample t-test", p, d, "cohen_d", n=len(all_vals))

    # ═══════════════════════════════════════════════════════════
    # MULTI-GROUP TESTS
    # ═══════════════════════════════════════════════════════════
    if test_name == "one_way_anova":
        f, p = stats.f_oneway(*arrays)
        eta = _eta_squared(arrays)
        result = _result("One-way ANOVA", p, eta, "eta_squared", n=sum(len(x) for x in arrays))
        # Add Tukey post-hoc
        try:
            all_vals = np.concatenate(arrays)
            all_groups = np.concatenate([[labels[i]] * len(arrays[i]) for i in range(len(arrays))])
            tukey = pairwise_tukeyhsd(all_vals, all_groups, alpha=0.05)
            result["post_hoc"] = [
                {"group1": str(r[0]), "group2": str(r[1]),
                 "p_adjusted": float(r[3]), "significant": bool(r[6])}
                for r in tukey.summary().data[1:]
            ]
            result["post_hoc_method"] = "Tukey HSD"
        except Exception:
            pass
        return result

    if test_name == "welch_anova":
        try:
            res = pg.welch_anova(data=df, dv=outcome, between=group)
            p = float(res["p-unc"].iloc[0])
            eta = float(res["np2"].iloc[0]) if "np2" in res.columns else _eta_squared(arrays)
        except Exception:
            f, p = stats.f_oneway(*arrays)
            eta = _eta_squared(arrays)
        return _result("Welch's ANOVA", p, eta, "eta_squared", n=sum(len(x) for x in arrays))

    if test_name == "kruskal_wallis":
        h, p = stats.kruskal(*arrays)
        return _result("Kruskal-Wallis", p, _epsilon_squared(arrays, h), "epsilon_squared",
                       n=sum(len(x) for x in arrays))

    if test_name == "rm_anova":
        try:
            long = df[[outcome, group]].dropna()
            # Need subject id — assume row order is the subject
            long = long.reset_index().rename(columns={"index": "subject"})
            aov = pg.rm_anova(data=long, dv=outcome, within=group, subject="subject", detailed=True)
            p = float(aov["p-unc"].iloc[0])
            eta = float(aov["ng2"].iloc[0]) if "ng2" in aov.columns else None
            return _result("Repeated-measures ANOVA", p, eta, "eta_squared", n=len(long))
        except Exception as e:
            # Fall back to Friedman
            return run_continuous_test(df, outcome, group, "friedman", alpha)

    if test_name == "friedman":
        if len(arrays[0]) != len(arrays[1]):
            raise ValueError("Friedman requires equal-length groups")
        stat, p = stats.friedmanchisquare(*arrays)
        k = len(arrays)
        n = len(arrays[0])
        w = stat / (n * (k - 1)) if n > 0 and k > 1 else None
        return _result("Friedman test", p, w, "kendall_w", n=n)

    if test_name == "two_way_anova":
        # Expects df with 2 grouping columns — but our signature only has one
        # Use outcome + group as factor1; caller must pass factor2 via group naming
        raise ValueError(
            "Two-way ANOVA needs two grouping columns. "
            "Use the /analyze endpoint with an explicit second factor, or upload data with two categorical columns."
        )

    raise ValueError(f"Unknown test: {test_name}")


# ═══════════════════════════════════════════════════════════
# EFFECT SIZE HELPERS
# ═══════════════════════════════════════════════════════════
def _cohen_d(a, b):
    na, nb = len(a), len(b)
    va, vb = a.var(ddof=1), b.var(ddof=1)
    pooled = np.sqrt(((na - 1) * va + (nb - 1) * vb) / (na + nb - 2))
    return float((a.mean() - b.mean()) / pooled) if pooled > 0 else 0.0


def _cohen_d_paired(a, b):
    diff = a - b
    sd = diff.std(ddof=1)
    return float(diff.mean() / sd) if sd > 0 else 0.0


def _rank_biserial(a, b):
    n1, n2 = len(a), len(b)
    u, _ = stats.mannwhitneyu(a, b, alternative="two-sided")
    return float(1 - (2 * u) / (n1 * n2))


def _eta_squared(arrays):
    grand = np.concatenate(arrays)
    ss_total = ((grand - grand.mean()) ** 2).sum()
    ss_between = sum(len(x) * (x.mean() - grand.mean()) ** 2 for x in arrays)
    return float(ss_between / ss_total) if ss_total > 0 else 0.0


def _epsilon_squared(arrays, h):
    n = sum(len(x) for x in arrays)
    k = len(arrays)
    return float((h - k + 1) / (n - k)) if (n - k) > 0 else 0.0


def _result(label, p, effect, effect_type, ci=None, n=None):
    return {
        "test_label": label,
        "p_value": float(p),
        "effect_size": float(effect) if effect is not None else None,
        "effect_type": effect_type,
        "ci_95": ci,
        "n": int(n) if n is not None else None,
    }


# ═══════════════════════════════════════════════════════
# ASSUMPTION CHECKER — is this test valid for this data?
# ═══════════════════════════════════════════════════════

def check_test_appropriateness(df, outcome, group, test_name):
    """
    Check whether a given test is appropriate for the data.
    Returns: {"status": "ok"|"caution"|"not_recommended", "warnings": [...], "assumptions_checked": {...}}
    """
    import numpy as np
    from scipy import stats
    
    groups = _split_groups(df, outcome, group)
    arrays = [g[1] for g in groups]
    n_total = sum(len(a) for a in arrays)
    n_groups = len(arrays)

    result = {"status": "ok", "warnings": [], "assumptions_checked": {}}

    # Sample size
    result["assumptions_checked"]["n_total"] = n_total
    result["assumptions_checked"]["n_groups"] = n_groups
    if n_total < 5:
        result["status"] = "not_recommended"
        result["warnings"].append(f"Sample size is very small (n={n_total}). Results are unreliable.")
    elif n_total < 10:
        result["status"] = "caution"
        result["warnings"].append(f"Small sample (n={n_total}). Consider collecting more data.")

    # Group sizes (for 2-group tests)
    if len(arrays) == 2:
        sizes = [len(a) for a in arrays]
        result["assumptions_checked"]["group_sizes"] = sizes
        if min(sizes) < 3:
            result["status"] = "not_recommended"
            result["warnings"].append(f"One group has only {min(sizes)} observations.")

    # Normality (Shapiro-Wilk) — skip for huge samples
    if n_total <= 5000:
        normality_p = []
        for arr in arrays:
            if len(arr) >= 3:
                try:
                    _, p = stats.shapiro(arr)
                    normality_p.append(float(p))
                except Exception:
                    pass
        if normality_p:
            min_p = min(normality_p)
            result["assumptions_checked"]["shapiro_p"] = round(min_p, 4)
            if min_p < 0.05:
                is_parametric = test_name in ("welch_ttest", "student_ttest", "paired_ttest",
                                               "one_way_anova", "welch_anova")
                if is_parametric:
                    result["status"] = "caution" if result["status"] == "ok" else result["status"]
                    result["warnings"].append(
                        f"Data looks non-normal (Shapiro p={min_p:.3f}). "
                        f"{test_name.replace('_', ' ').title()} assumes normality — consider a non-parametric alternative."
                    )
                else:
                    # Non-parametric test on normal data — fine but less powerful
                    result["warnings"].append(
                        f"Data is normal (Shapiro p={min_p:.3f}). A parametric test would be more powerful."
                    )

    # Equal variance (Levene) — for 2+ groups
    if len(arrays) >= 2:
        try:
            _, levene_p = stats.levene(*[a for a in arrays if len(a) >= 2])
            result["assumptions_checked"]["levene_p"] = round(float(levene_p), 4)
            if levene_p < 0.05:
                if test_name in ("student_ttest", "one_way_anova"):
                    result["status"] = "caution" if result["status"] == "ok" else result["status"]
                    result["warnings"].append(
                        f"Variances differ (Levene p={levene_p:.3f}). "
                        f"{test_name.replace('_', ' ').title()} assumes equal variances — consider the Welch variant."
                    )
        except Exception:
            pass

    # Paired test requires equal sizes
    if test_name in ("paired_ttest", "wilcoxon") and len(arrays) == 2:
        if len(arrays[0]) != len(arrays[1]):
            result["status"] = "not_recommended"
            result["warnings"].append(
                f"Paired test requires equal group sizes. You have {len(arrays[0])} vs {len(arrays[1])}."
            )

    return result
