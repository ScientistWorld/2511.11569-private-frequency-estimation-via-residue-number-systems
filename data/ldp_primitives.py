import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SSParams:
    domain: int
    epsilon: float
    omega: int
    p: float
    q: float


def subset_size(domain: int, epsilon: float) -> int:
    if domain <= 1:
        return 1
    return max(1, min(domain - 1, int(round(domain / (math.exp(epsilon) + 1.0)))))


def ss_params(domain: int, epsilon: float) -> SSParams:
    omega = subset_size(domain, epsilon)
    ee = math.exp(epsilon)
    denom = omega * ee + domain - omega
    p = omega * ee / denom
    q = (omega * ee * (omega - 1) + (domain - omega) * omega) / ((domain - 1) * denom)
    return SSParams(domain, epsilon, omega, p, q)


def random_subset_excluding(rng: np.random.Generator, domain: int, exclude: int, size: int) -> np.ndarray:
    # Sample from [domain - 1] and shift values at/above the excluded value.
    # This is equivalent to drawing from np.delete(arange(domain), exclude)
    # but avoids allocating an O(domain) pool for every privatized report.
    draw = rng.choice(domain - 1, size=size, replace=False)
    draw = np.asarray(draw, dtype=np.int64)
    draw[draw >= exclude] += 1
    return draw


def ss_randomize(rng: np.random.Generator, value: int, params: SSParams) -> np.ndarray:
    if rng.random() < params.p:
        if params.omega == 1:
            return np.array([value], dtype=np.int64)
        rest = random_subset_excluding(rng, params.domain, value, params.omega - 1)
        return np.concatenate(([value], rest)).astype(np.int64)
    return random_subset_excluding(rng, params.domain, value, params.omega).astype(np.int64)


def ss_bits(k: int, epsilon: float) -> float:
    w = subset_size(k, epsilon)
    return float(math.ceil(math.log2(math.comb(k, w))))


def ss_dra(k: int, epsilon: float) -> float:
    par = ss_params(k, epsilon)
    return float(par.p / par.omega)


def grr_dra(k: int, epsilon: float) -> float:
    return float(math.exp(epsilon) / (math.exp(epsilon) + k - 1.0))


def oue_dra(k: int, epsilon: float) -> float:
    """Exact MAP success probability for OUE under a uniform prior."""
    p = 0.5
    q = 1.0 / (math.exp(epsilon) + 1.0)
    if k <= 0:
        raise ValueError("k must be positive")
    truth_in_ones = p * (1.0 - (1.0 - q) ** k) / (k * q)
    all_zero_report = (1.0 - p) * (1.0 - q) ** (k - 1) / k
    return float(truth_in_ones + all_zero_report)
