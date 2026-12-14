"""Paired test and cluster bootstrap, standard library only."""

import random
from math import comb


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p from the discordant counts (only A right, only B right)."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2**n)


def bootstrap_ci(groups, repeats=2000, seed=0):
    """95% interval of the mean item value, resampling whole groups (episodes)."""
    rng = random.Random(seed)
    sums = [(sum(g), len(g)) for g in groups]
    means = []
    for _ in range(repeats):
        total, count = map(sum, zip(*rng.choices(sums, k=len(sums))))
        means.append(total / count)
    means.sort()
    return means[int(0.025 * repeats)], means[int(0.975 * repeats) - 1]
