"""Thống kê theo đúng protocol ViHoRec: bootstrap CI 95% theo user, Wilcoxon cặp theo user."""

import numpy as np
from scipy.stats import wilcoxon


def bootstrap_ci(values: np.ndarray, n: int = 10_000, seed: int = 42) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    means = rng.choice(values, size=(n, len(values)), replace=True).mean(axis=1)
    return float(values.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def wilcoxon_p(a: np.ndarray, b: np.ndarray) -> float:
    """p-value Wilcoxon signed-rank; các cặp bằng nhau bị bỏ (zero_method='wilcox')."""
    if np.all(a == b):
        return 1.0
    return float(wilcoxon(a, b, zero_method="wilcox").pvalue)
