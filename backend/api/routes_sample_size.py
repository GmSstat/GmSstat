"""
GmS Stat — Sample Size API

Separate endpoints for precision-based estimation and
hypothesis-test power calculations.

The numerical calculations are performed by the deterministic
backend engine, not by the AI Tutor.
"""

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from stats.sample_size_engine import (
    solve_one_sample_mean,
    solve_independent_means,
    solve_paired_means,
    solve_one_way_anova,
    estimate_one_mean,
    estimate_one_proportion,
    estimate_one_mean_t,
    solve_two_proportions,
    solve_one_sample_mean_from_raw,
    solve_independent_means_from_raw,
    solve_paired_means_from_raw,
    solve_one_way_anova_from_raw,
)

router = APIRouter(
    prefix="/sample-size",
    tags=["Sample Size and Power"],
)


class MeanTestRequest(BaseModel):
    effect_size: float = Field(gt=0)
    power: float = Field(default=0.80, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


class IndependentMeansRequest(MeanTestRequest):
    allocation_ratio: float = Field(default=1.0, gt=0)


class AnovaRequest(BaseModel):
    effect_size: float = Field(gt=0)
    n_groups: int = Field(ge=2, le=30)
    power: float = Field(default=0.80, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


class MeanPrecisionRequest(BaseModel):
    standard_deviation: float = Field(gt=0)
    margin_of_error: float = Field(gt=0)
    confidence: float = Field(default=0.95, gt=0.5, lt=1)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


class ProportionPrecisionRequest(BaseModel):
    proportion: float = Field(default=0.5, gt=0, lt=1)
    margin_of_error: float = Field(default=0.05, gt=0, lt=1)
    confidence: float = Field(default=0.95, gt=0.5, lt=1)
    population_size: Optional[int] = Field(default=None, ge=1)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


def run_calculation(function, **kwargs):
    try:
        return function(**kwargs)
    except (ValueError, ArithmeticError, OverflowError) as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="The calculation could not be completed.",
        ) from exc


@router.post("/one-sample-mean")
def one_sample_mean(req: MeanTestRequest):
    """Sample size for a one-sample, two-sided mean test."""

    return run_calculation(
        solve_one_sample_mean,
        effect_size=req.effect_size,
        power=req.power,
        alpha=req.alpha,
        dropout_rate=req.dropout_rate,
    )


@router.post("/independent-means")
def independent_means(req: IndependentMeansRequest):
    """Sample size for two independent means."""

    return run_calculation(
        solve_independent_means,
        effect_size=req.effect_size,
        power=req.power,
        alpha=req.alpha,
        allocation_ratio=req.allocation_ratio,
        dropout_rate=req.dropout_rate,
    )


@router.post("/paired-means")
def paired_means(req: MeanTestRequest):
    """Sample size for a paired or repeated two-condition mean comparison."""

    return run_calculation(
        solve_paired_means,
        effect_size=req.effect_size,
        power=req.power,
        alpha=req.alpha,
        dropout_rate=req.dropout_rate,
    )


@router.post("/one-way-anova")
def one_way_anova(req: AnovaRequest):
    """Sample size for balanced one-way ANOVA."""

    return run_calculation(
        solve_one_way_anova,
        effect_size=req.effect_size,
        n_groups=req.n_groups,
        power=req.power,
        alpha=req.alpha,
        dropout_rate=req.dropout_rate,
    )


@router.post("/mean-precision")
def mean_precision(req: MeanPrecisionRequest):
    """Sample size for estimating one population mean to a desired precision."""

    return run_calculation(
        estimate_one_mean,
        standard_deviation=req.standard_deviation,
        margin_of_error=req.margin_of_error,
        confidence=req.confidence,
        dropout_rate=req.dropout_rate,
    )


@router.post("/proportion-precision")
def proportion_precision(req: ProportionPrecisionRequest):
    """Cochran sample size for estimating one population proportion."""

    return run_calculation(
        estimate_one_proportion,
        proportion=req.proportion,
        margin_of_error=req.margin_of_error,
        confidence=req.confidence,
        population_size=req.population_size,
        dropout_rate=req.dropout_rate,
    )


# ============================================================
# GmS Stat Phase 1A API additions
# ============================================================

class TwoProportionsRequest(BaseModel):
    proportion_group_1: float = Field(gt=0, lt=1)
    proportion_group_2: float = Field(gt=0, lt=1)
    power: float = Field(default=0.80, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)
    allocation_ratio: float = Field(default=1.0, gt=0)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


class RawOneSampleMeanRequest(BaseModel):
    expected_mean: float
    null_mean: float
    standard_deviation: float = Field(gt=0)
    power: float = Field(default=0.80, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


class RawIndependentMeansRequest(BaseModel):
    mean_group_1: float
    mean_group_2: float
    sd_group_1: float = Field(gt=0)
    sd_group_2: float = Field(gt=0)
    power: float = Field(default=0.80, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)
    allocation_ratio: float = Field(default=1.0, gt=0)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


class RawPairedMeansRequest(BaseModel):
    mean_difference: float
    sd_of_differences: float = Field(gt=0)
    power: float = Field(default=0.80, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


class RawAnovaRequest(BaseModel):
    group_means: list[float] = Field(min_length=2, max_length=30)
    common_standard_deviation: float = Field(gt=0)
    power: float = Field(default=0.80, gt=0, lt=1)
    alpha: float = Field(default=0.05, gt=0, lt=1)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


class MeanPrecisionTRequest(BaseModel):
    standard_deviation: float = Field(gt=0)
    margin_of_error: float = Field(gt=0)
    confidence: float = Field(default=0.95, gt=0.5, lt=1)
    dropout_rate: float = Field(default=0.0, ge=0, lt=1)


@router.post("/two-proportions")
def two_proportions(req: TwoProportionsRequest):
    return run_calculation(
        solve_two_proportions,
        proportion_group_1=req.proportion_group_1,
        proportion_group_2=req.proportion_group_2,
        power=req.power,
        alpha=req.alpha,
        allocation_ratio=req.allocation_ratio,
        dropout_rate=req.dropout_rate,
    )


@router.post("/one-sample-mean-raw")
def one_sample_mean_raw(req: RawOneSampleMeanRequest):
    return run_calculation(
        solve_one_sample_mean_from_raw,
        expected_mean=req.expected_mean,
        null_mean=req.null_mean,
        standard_deviation=req.standard_deviation,
        power=req.power,
        alpha=req.alpha,
        dropout_rate=req.dropout_rate,
    )


@router.post("/independent-means-raw")
def independent_means_raw(req: RawIndependentMeansRequest):
    return run_calculation(
        solve_independent_means_from_raw,
        mean_group_1=req.mean_group_1,
        mean_group_2=req.mean_group_2,
        sd_group_1=req.sd_group_1,
        sd_group_2=req.sd_group_2,
        power=req.power,
        alpha=req.alpha,
        allocation_ratio=req.allocation_ratio,
        dropout_rate=req.dropout_rate,
    )


@router.post("/paired-means-raw")
def paired_means_raw(req: RawPairedMeansRequest):
    return run_calculation(
        solve_paired_means_from_raw,
        mean_difference=req.mean_difference,
        sd_of_differences=req.sd_of_differences,
        power=req.power,
        alpha=req.alpha,
        dropout_rate=req.dropout_rate,
    )


@router.post("/one-way-anova-raw")
def one_way_anova_raw(req: RawAnovaRequest):
    return run_calculation(
        solve_one_way_anova_from_raw,
        group_means=req.group_means,
        common_standard_deviation=req.common_standard_deviation,
        power=req.power,
        alpha=req.alpha,
        dropout_rate=req.dropout_rate,
    )


@router.post("/mean-precision-t")
def mean_precision_t(req: MeanPrecisionTRequest):
    return run_calculation(
        estimate_one_mean_t,
        standard_deviation=req.standard_deviation,
        margin_of_error=req.margin_of_error,
        confidence=req.confidence,
        dropout_rate=req.dropout_rate,
    )
