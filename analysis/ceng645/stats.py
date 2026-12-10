"""Statistics across independent replications."""
from __future__ import annotations

import numpy as np
from scipy import stats


def ci_halfwidth(x: np.ndarray, level: float = 0.95) -> float:
    """Half-width of the Student-t confidence interval of the mean."""
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 2:
        return 0.0
    return float(stats.t.ppf(0.5 + level / 2, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)))


def jain(x: np.ndarray) -> float:
    """Jain's fairness index: 1 when all values are equal, 1/n when one takes everything."""
    x = np.asarray(x, float)
    square_sum = (x**2).sum()
    return float(x.sum() ** 2 / (len(x) * square_sum)) if square_sum > 0 else float("nan")
