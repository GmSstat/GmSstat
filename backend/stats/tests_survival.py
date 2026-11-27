"""
Survival analysis — Kaplan-Meier + log-rank + Cox proportional hazards.
"""
import numpy as np
import pandas as pd
from lifelines import KaplanMeierFitter, CoxPHFitter
from lifelines.statistics import logrank_test


def survival_analysis(df, time_col, event_col, group_col):
    """
    Kaplan-Meier curves per group, log-rank p-value, and Cox HR.
    event_col: 1 = event occurred, 0 = censored
    """
    data = df[[time_col, event_col, group_col]].dropna().copy()
    data[time_col] = pd.to_numeric(data[time_col], errors="coerce")
    data[event_col] = pd.to_numeric(data[event_col], errors="coerce").fillna(0).astype(int)
    data = data.dropna(subset=[time_col])
    data = data[data[time_col] >= 0]

    groups = sorted(data[group_col].astype(str).unique())
    if len(groups) < 2:
        raise ValueError(f"Need at least 2 groups in '{group_col}', got {len(groups)}")

    # Fit KM per group
    curves = {}
    medians = {}
    at_risk = {}
    max_time = float(data[time_col].max())
    timeline = np.linspace(0, max_time, 100)

    for g in groups:
        sub = data[data[group_col].astype(str) == g]
        kmf = KaplanMeierFitter()
        kmf.fit(sub[time_col], event_observed=sub[event_col], label=g)
        survival = kmf.survival_function_at_times(timeline).values.tolist()
        curves[g] = {
            "times": timeline.tolist(),
            "survival": survival,
            "n": int(len(sub)),
        }
        med = kmf.median_survival_time_
        medians[g] = None if med is None or np.isinf(med) else float(med)

        # At-risk counts at a few checkpoints
        checkpoints = [0, max_time * 0.25, max_time * 0.5, max_time * 0.75, max_time]
        at_risk[g] = [int((sub[time_col] >= t).sum()) for t in checkpoints]

    # Log-rank test (2 groups only)
    p_value = None
    if len(groups) == 2:
        g1, g2 = groups
        a = data[data[group_col].astype(str) == g1]
        b = data[data[group_col].astype(str) == g2]
        result = logrank_test(
            a[time_col], b[time_col],
            event_observed_A=a[event_col],
            event_observed_B=b[event_col],
        )
        p_value = float(result.p_value)

    # Cox HR (2 groups only, with group as numeric 0/1)
    hr = None
    hr_ci = None
    hr_p = None
    if len(groups) == 2:
        cox_data = data.copy()
        cox_data["group_bin"] = (cox_data[group_col].astype(str) == groups[1]).astype(int)
        cph = CoxPHFitter()
        try:
            cph.fit(cox_data[[time_col, event_col, "group_bin"]],
                    duration_col=time_col, event_col=event_col)
            hr = float(np.exp(cph.params_["group_bin"]))
            ci = cph.confidence_intervals_.loc["group_bin"].values
            hr_ci = [float(np.exp(ci[0])), float(np.exp(ci[1]))]
            hr_p = float(cph.summary_["p"]["group_bin"])
        except Exception:
            pass

    return {
        "test_label": "Kaplan-Meier + log-rank",
        "method": "survival",
        "n": int(len(data)),
        "groups": groups,
        "curves": curves,
        "medians": medians,
        "at_risk_times": [0, max_time * 0.25, max_time * 0.5, max_time * 0.75, max_time],
        "at_risk": at_risk,
        "p_value": p_value,
        "hazard_ratio": hr,
        "hazard_ratio_ci": hr_ci,
        "hazard_ratio_p": hr_p,
        "effect_size": hr,
        "effect_type": "hazard_ratio",
        "time_col": time_col,
        "event_col": event_col,
        "group_col": group_col,
    }
