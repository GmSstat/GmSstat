"""Post-hoc pairwise comparisons for supported multi-group tests."""
import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import rankdata
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from statsmodels.stats.multitest import multipletests


def run_posthoc(df, outcome, group, main_test, method="auto", correction="holm"):
    if outcome not in df.columns or group not in df.columns:
        raise ValueError("The selected outcome or group column is missing.")

    allowed = {
        "one_way_anova": "tukey",
        "welch_anova": "games_howell",
        "kruskal_wallis": "dunn",
    }
    if main_test not in allowed:
        raise ValueError(
            "Post-hoc comparisons are currently supported after "
            "one-way ANOVA, Welch's ANOVA, and Kruskal-Wallis."
        )

    expected_method = allowed[main_test]
    selected = (method or "auto").strip().lower()
    if selected in ("", "auto"):
        selected = expected_method

    if selected != expected_method:
        raise ValueError(
            f"{main_test} recommends {expected_method.replace('_', ' ').title()}. "
            "Choose Automatic or the recommended method."
        )

    valid = df[[outcome, group]].copy()
    valid[outcome] = pd.to_numeric(valid[outcome], errors="coerce")
    valid = valid.dropna(subset=[outcome, group])
    valid[group] = valid[group].astype(str)

    grouped = [
        (str(label), values[outcome].to_numpy(dtype=float))
        for label, values in valid.groupby(group, sort=True)
    ]
    grouped = [(label, values) for label, values in grouped if len(values)]

    if len(grouped) < 3:
        raise ValueError("Post-hoc analysis requires at least three usable groups.")

    labels = [x[0] for x in grouped]
    arrays = [x[1] for x in grouped]
    if any(len(x) < 2 for x in arrays):
        raise ValueError("Each group needs at least two observations for post-hoc analysis.")

    comparisons = []
    correction_name = None

    if selected == "tukey":
        all_values = np.concatenate(arrays)
        all_labels = np.concatenate([
            np.repeat(labels[i], len(arrays[i]))
            for i in range(len(arrays))
        ])
        result = pairwise_tukeyhsd(all_values, all_labels, alpha=0.05)

        table_rows = result._results_table.data[1:]
        exact_pvalues = result.pvalues
        exact_differences = result.meandiffs
        exact_intervals = result.confint

        for index, row in enumerate(table_rows):
            comparisons.append({
                "group1": str(row[0]),
                "group2": str(row[1]),
                "difference": float(-exact_differences[index]),
                "p_raw": None,
                "p_adjusted": float(exact_pvalues[index]),
                "ci_lower": float(-exact_intervals[index][1]),
                "ci_upper": float(-exact_intervals[index][0]),
                "significant": bool(result.reject[index]),
                "direction": (
                    f"{row[0]} higher" if -exact_differences[index] > 0
                    else f"{row[1]} higher" if -exact_differences[index] < 0
                    else "No mean difference"
                ),
            })
        method_label = "Tukey HSD"
        correction_name = "Tukey family-wise adjustment"

    elif selected == "games_howell":
        try:
            import pingouin as pg
        except ImportError as exc:
            raise ValueError("Games-Howell requires the pingouin package.") from exc

        result = pg.pairwise_gameshowell(
            data=valid, dv=outcome, between=group
        )
        for _, row in result.iterrows():
            comparisons.append({
                "group1": str(row["A"]),
                "group2": str(row["B"]),
                "difference": float(row["diff"]),
                "p_raw": None,
                "p_adjusted": float(row["pval"]),
                "ci_lower": None,
                "ci_upper": None,
                "significant": bool(row["pval"] < 0.05),
                "direction": (
                    f"{row['A']} higher" if float(row["diff"]) > 0
                    else f"{row['B']} higher" if float(row["diff"]) < 0
                    else "No mean difference"
                ),
            })
        method_label = "Games-Howell"
        correction_name = "Games-Howell procedure"

    elif selected == "dunn":
        all_values = np.concatenate(arrays)
        all_ranks = rankdata(all_values, method="average")
        total_n = len(all_values)

        _, tie_counts = np.unique(all_values, return_counts=True)
        tie_term = np.sum(tie_counts ** 3 - tie_counts)
        tie_correction = (
            1.0 - tie_term / (total_n ** 3 - total_n)
            if total_n > 1 else 1.0
        )
        if tie_correction <= 0:
            raise ValueError("Dunn's test cannot be calculated because all observations are tied.")

        rank_means = {}
        start = 0
        for label, values in grouped:
            rank_means[label] = float(np.mean(all_ranks[start:start + len(values)]))
            start += len(values)

        raw_p = []
        pair_info = []
        for i in range(len(grouped)):
            for j in range(i + 1, len(grouped)):
                label1, values1 = grouped[i]
                label2, values2 = grouped[j]
                variance = (
                    total_n * (total_n + 1) / 12.0
                    * tie_correction
                    * (1.0 / len(values1) + 1.0 / len(values2))
                )
                z_value = (
                    rank_means[label1] - rank_means[label2]
                ) / np.sqrt(variance)
                p_value = float(2 * stats.norm.sf(abs(z_value)))
                raw_p.append(p_value)
                pair_info.append((label1, label2, float(z_value)))

        correction = (correction or "holm").lower()
        if correction not in ("holm", "bonferroni", "fdr_bh"):
            raise ValueError("Choose Holm, Bonferroni, or Benjamini-Hochberg correction.")

        reject, adjusted, _, _ = multipletests(
            raw_p, alpha=0.05, method=correction
        )
        for i, (label1, label2, z_value) in enumerate(pair_info):
            comparisons.append({
                "group1": label1,
                "group2": label2,
                "difference": None,
                "statistic": z_value,
                "p_raw": float(raw_p[i]),
                "p_adjusted": float(adjusted[i]),
                "ci_lower": None,
                "ci_upper": None,
                "significant": bool(reject[i]),
                "direction": (
                    f"{label1} has higher mean rank" if z_value > 0
                    else f"{label2} has higher mean rank" if z_value < 0
                    else "Equal mean ranks"
                ),
            })
        method_label = "Dunn's pairwise test"
        correction_name = {
            "holm": "Holm",
            "bonferroni": "Bonferroni",
            "fdr_bh": "Benjamini-Hochberg (FDR)",
        }[correction]

    # Descriptive summaries are calculated from the same valid observations
    # used by the post-hoc procedure. These are not additional inferential tests.
    group_summaries = []
    for label, values in grouped:
        group_summaries.append({
            "group": label,
            "n": int(len(values)),
            "mean": float(np.mean(values)),
            "sd": float(np.std(values, ddof=1)) if len(values) > 1 else None,
            "median": float(np.median(values)),
        })

    highest_mean = max(item["mean"] for item in group_summaries)
    lowest_mean = min(item["mean"] for item in group_summaries)
    highest_mean_groups = [
        item["group"] for item in group_summaries
        if np.isclose(item["mean"], highest_mean, rtol=1e-12, atol=1e-12)
    ]
    lowest_mean_groups = [
        item["group"] for item in group_summaries
        if np.isclose(item["mean"], lowest_mean, rtol=1e-12, atol=1e-12)
    ]

    method_rationale = {
        "tukey": (
            "Tukey HSD is the recommended follow-up to a one-way ANOVA "
            "when comparing all pairs of group means. It controls the "
            "family-wise error rate across the pairwise comparisons."
        ),
        "games_howell": (
            "Games-Howell is the recommended follow-up to Welch's ANOVA. "
            "It compares all pairs of group means while accommodating "
            "unequal variances and potentially unequal group sizes."
        ),
        "dunn": (
            "Dunn's pairwise test is a rank-based follow-up to "
            "Kruskal-Wallis. It compares group mean ranks, not raw group "
            "means, and applies the selected multiple-comparison correction."
        ),
    }[selected]

    significant_count = sum(
        1 for item in comparisons if item["significant"]
    )
    comparison_count = len(comparisons)

    return {
        "method": method_label,
        "correction": correction_name,
        "alpha": 0.05,
        "n_groups": len(grouped),
        "n": int(sum(len(x) for x in arrays)),
        "comparison_count": comparison_count,
        "significant_count": significant_count,
        "not_significant_count": comparison_count - significant_count,
        "comparisons": comparisons,
        "difference_definition": "Group 1 minus Group 2",
        "group_summaries": group_summaries,
        "highest_mean": float(highest_mean),
        "lowest_mean": float(lowest_mean),
        "highest_mean_groups": highest_mean_groups,
        "lowest_mean_groups": lowest_mean_groups,
        "method_rationale": method_rationale,
        "recommendation_reason": (
            f"{method_label} was selected following "
            f"{main_test.replace('_', ' ')}."
        ),
    }
