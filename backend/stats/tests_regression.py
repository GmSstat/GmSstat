"""
Linear and logistic regression using statsmodels.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score


def linear_regression(df, y_col, x_cols):
    """Ordinary least squares for continuous Y."""
    data = df[[y_col] + x_cols].dropna()
    y = data[y_col].astype(float)
    X = sm.add_constant(data[x_cols].astype(float))

    model = sm.OLS(y, X).fit()

    coefs = []
    for name in X.columns:
        coefs.append({
            "name": str(name),
            "coef": float(model.params[name]),
            "se": float(model.bse[name]),
            "p_value": float(model.pvalues[name]),
            "ci_low": float(model.conf_int().loc[name, 0]),
            "ci_high": float(model.conf_int().loc[name, 1]),
        })

    return {
        "test_label": "Linear regression",
        "method": "ols",
        "n": int(len(data)),
        "r_squared": float(model.rsquared),
        "adj_r_squared": float(model.rsquared_adj),
        "f_statistic": float(model.fvalue),
        "f_p_value": float(model.f_pvalue),
        "aic": float(model.aic),
        "coefficients": coefs,
        "effect_size": float(model.rsquared),
        "effect_type": "r_squared",
        "p_value": float(model.f_pvalue),
        "y_col": y_col,
        "x_cols": x_cols,
        "predictions": {
            "x": data[x_cols[0]].tolist() if len(x_cols) == 1 else None,
            "y": y.tolist(),
            "y_pred": model.predict(X).tolist(),
        },
    }


def logistic_regression(df, y_col, x_cols):
    """Binary logistic regression."""
    data = df[[y_col] + x_cols].dropna()
    y = data[y_col].astype(float)
    if y.nunique() != 2:
        raise ValueError(f"Outcome '{y_col}' must have exactly 2 unique values")
    # ensure 0/1
    uniq = sorted(y.unique())
    y = (y == uniq[1]).astype(int)

    X = sm.add_constant(data[x_cols].astype(float))
    model = sm.Logit(y, X).fit(disp=0)

    coefs = []
    for name in X.columns:
        coef = float(model.params[name])
        coefs.append({
            "name": str(name),
            "coef": coef,
            "odds_ratio": float(np.exp(coef)),
            "se": float(model.bse[name]),
            "p_value": float(model.pvalues[name]),
            "ci_low": float(np.exp(model.conf_int().loc[name, 0])),
            "ci_high": float(np.exp(model.conf_int().loc[name, 1])),
        })

    y_pred = model.predict(X)
    try:
        auc = float(roc_auc_score(y, y_pred))
    except Exception:
        auc = None

    return {
        "test_label": "Logistic regression",
        "method": "logit",
        "n": int(len(data)),
        "pseudo_r_squared": float(model.prsquared),
        "aic": float(model.aic),
        "roc_auc": auc,
        "coefficients": coefs,
        "effect_size": auc,
        "effect_type": "roc_auc",
        "p_value": float(model.llr_pvalue),
        "y_col": y_col,
        "x_cols": x_cols,
        "positive_class": str(uniq[1]),
    }
