from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from scipy.stats import norm, f
import math

router = APIRouter()

# ══════════════════════════════════════════════════════════════
# MATH FORMULAS
# ══════════════════════════════════════════════════════════════

def anova_sample_size(effect_size: float, power: float, alpha: float, n_groups: int) -> dict:
    """Calculate sample size for ANOVA (Cohen's f)."""
    df1 = n_groups - 1
    n_per_group = 5
    while n_per_group < 1000:
        df2 = n_groups * (n_per_group - 1)
        nc = (effect_size ** 2) * n_groups * n_per_group
        crit_f = f.ppf(1 - alpha, df1, df2)
        if (1 - f.cdf(crit_f, df1, df2, nc)) >= power:
            break
        n_per_group += 1
    return {"n_per_group": n_per_group, "total_n": n_per_group * n_groups}

def cochran_sample_size(proportion: float, confidence: float, margin_of_error: float, population_size: int = None) -> dict:
    """Calculate sample size for a single proportion."""
    z_table = {0.90: 1.6449, 0.95: 1.9600, 0.99: 2.5758}
    z = z_table.get(confidence, float(norm.ppf(1 - (1 - confidence) / 2)))
    n0 = (z * z * proportion * (1 - proportion)) / (margin_of_error * margin_of_error)
    n0_ceil = math.ceil(n0)
    final_n = n0_ceil
    if population_size is not None and population_size > 0:
        final_n = math.ceil(n0_ceil / (1 + (n0_ceil - 1) / population_size))
    return {"final_n": final_n, "n0": n0_ceil}

# ══════════════════════════════════════════════════════════════
# API ROUTES
# ══════════════════════════════════════════════════════════════

class AnovaRequest(BaseModel):
    design: str
    effect_size: float
    power: float
    alpha: float = 0.05
    n_groups: int = 4

@router.post("/power")
def power_anova(req: AnovaRequest):
    try:
        return anova_sample_size(req.effect_size, req.power, req.alpha, req.n_groups)
    except Exception as e:
        raise HTTPException(400, str(e))

class CochranRequest(BaseModel):
    proportion: float = 0.5
    confidence: float = 0.95
    margin_of_error: float = 0.05
    population_size: int = None

@router.post("/power/cochran")
def power_cochran(req: CochranRequest):
    try:
        return cochran_sample_size(req.proportion, req.confidence, req.margin_of_error, req.population_size)
    except Exception as e:
        raise HTTPException(400, str(e))
