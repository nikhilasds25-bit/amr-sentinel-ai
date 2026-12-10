"""Finite-sample split-conformal utilities.

For nominal coverage 1-alpha, the split-conformal residual quantile uses
order statistic k = ceil((n_cal + 1) * (1-alpha)). If k > n_cal, the
finite-sample quantile is +infinity and a finite interval is unavailable.
"""
from __future__ import annotations

import math
from decimal import Decimal, ROUND_CEILING
from typing import Iterable


def minimum_calibration_size(coverage: float) -> int:
    """Smallest n for which ceil((n + 1) * coverage) <= n."""
    if not 0.0 < coverage < 1.0:
        raise ValueError("coverage must be strictly between 0 and 1")
    decimal_coverage = Decimal(str(coverage))
    value = decimal_coverage / (Decimal("1") - decimal_coverage)
    return int(value.to_integral_value(rounding=ROUND_CEILING))


def finite_sample_conformal_quantile(
    residuals: Iterable[float], coverage: float
) -> dict[str, float | int | bool | str | None]:
    """Return the finite-sample split-conformal order statistic, if available.

    No interpolated numpy quantile is used: the conformal threshold is the
    k-th sorted calibration residual, with k = ceil((n+1)*coverage).
    """
    values = [float(value) for value in residuals]
    if not values:
        values = []
    if any(not math.isfinite(value) or value < 0 for value in values):
        raise ValueError("residuals must be finite and non-negative")

    n = len(values)
    decimal_coverage = Decimal(str(coverage))
    rank_value = Decimal(n + 1) * decimal_coverage
    rank = int(rank_value.to_integral_value(rounding=ROUND_CEILING))
    required = minimum_calibration_size(coverage)
    if rank > n:
        return {
            "available": False,
            "status": "INSUFFICIENT_CALIBRATION",
            "calibration_count": n,
            "required_calibration_count": required,
            "order_statistic_rank": rank,
            "quantile": None,
            "reason": (
                f"A finite {coverage:.0%} split-conformal interval requires at least "
                f"{required} calibration observations; this cohort has {n}."
            ),
        }

    ordered = sorted(values)
    quantile = ordered[rank - 1]
    return {
        "available": True,
        "status": "available",
        "calibration_count": n,
        "required_calibration_count": required,
        "order_statistic_rank": rank,
        "quantile": float(quantile),
        "reason": None,
    }
