"""
POST /interpret — takes a JSON result and returns a plain-English report.
Used by the frontend 'Download report' button.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Any

router = APIRouter()


class InterpretRequest(BaseModel):
    test_label: str
    p_value: float
    effect_size: Optional[float] = None
    effect_type: Optional[str] = None
    n: Optional[int] = None
    n_groups: Optional[int] = None
    reason: Optional[str] = None
    extra: Optional[dict[str, Any]] = None


def _stars(p: float) -> str:
    if p < 0.001: return "***"
    if p < 0.01:  return "**"
    if p < 0.05:  return "*"
    return "ns"


def _magnitude(effect: float, etype: str) -> str:
    """Return small/medium/large for known effect sizes."""
    etype_l = (etype or "").lower()
    if "cohen" in etype_l:
        if effect < 0.2: return "trivial"
        if effect < 0.5: return "small"
        if effect < 0.8: return "medium"
        return "large"
    if "eta" in etype_l or "epsilon" in etype_l:
        if effect < 0.01: return "trivial"
        if effect < 0.06: return "small"
        if effect < 0.14: return "medium"
        return "large"
    if "odds" in etype_l or "cramer" in etype_l:
        if effect < 1.5: return "small"
        if effect < 2.5: return "medium"
        return "large"
    return "unknown"


@router.post("/interpret")
def interpret(req: InterpretRequest):
    p = req.p_value
    sig = p < 0.05
    stars = _stars(p)

    # Sentence 1: significance
    if sig:
        s1 = (f"The {req.test_label} shows a statistically significant difference "
              f"(p = {p:.4f}, {stars}). The probability that this difference arose "
              f"by chance alone is less than 5%.")
    else:
        s1 = (f"The {req.test_label} does not show a statistically significant "
              f"difference (p = {p:.4f}, {stars}). At this sample size, the observed "
              f"difference could plausibly be due to chance.")

    # Sentence 2: effect size
    s2 = ""
    if req.effect_size is not None:
        mag = _magnitude(req.effect_size, req.effect_type or "")
        s2 = (f"The effect size ({req.effect_type or 'effect'}) is "
              f"{req.effect_size:.3f}, which is a {mag} effect. "
              f"Effect size tells you how large the difference is, independent "
              f"of sample size — a small p-value with a trivial effect may not be "
              f"clinically meaningful.")

    # Sentence 3: sample
    s3 = ""
    if req.n:
        s3 = (f"This analysis is based on n = {req.n} observations"
              + (f" across {req.n_groups} groups." if req.n_groups else "."))

    # Sentence 4: caveat for large samples
    s4 = ""
    if req.n and req.n > 5000:
        s4 = ("Note: with very large samples (n > 5000), small differences can "
              "produce highly significant p-values. Focus on effect size rather "
              "than p-value alone.")

    # Sentence 5: what to do next
    s5 = ""
    if sig:
        s5 = ("Next steps: report the effect size alongside the p-value, "
              "and consider whether the magnitude is clinically meaningful.")
    else:
        s5 = ("Next steps: consider whether your sample size was large enough to "
              "detect a meaningful effect. Use the sample-size planner to check.")

    report = "\n\n".join([x for x in [s1, s2, s3, s4, s5] if x])
    return {
        "significance": "significant" if sig else "not significant",
        "stars": stars,
        "magnitude": _magnitude(req.effect_size or 0, req.effect_type or ""),
        "report": report,
        "plain_summary": (
            f"{req.test_label}: p = {p:.4f} {stars}, effect = "
            f"{req.effect_size if req.effect_size is not None else 'n/a'}, n = {req.n}"
        ),
    }
