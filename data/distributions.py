import numpy as np


def make_distribution(kind: str, k: int, zipf_s: float = 3.0) -> np.ndarray:
    if kind == "zipf":
        ranks = np.arange(1, k + 1, dtype=np.float64)
        probs = ranks ** (-zipf_s)
        return probs / probs.sum()
    if kind == "spike":
        probs = np.zeros(k, dtype=np.float64)
        probs[0] = 1.0
        return probs
    if kind == "uniform":
        return np.full(k, 1.0 / k, dtype=np.float64)
    raise ValueError(f"unknown distribution: {kind}")


def sample_users(rng: np.random.Generator, probs: np.ndarray, n: int) -> np.ndarray:
    return rng.choice(len(probs), size=n, replace=True, p=probs).astype(np.int64)


def empirical_histogram(samples: np.ndarray, k: int) -> np.ndarray:
    return np.bincount(samples, minlength=k).astype(np.float64) / float(len(samples))


def mse(estimate: np.ndarray, truth: np.ndarray) -> float:
    diff = np.asarray(estimate, dtype=np.float64) - np.asarray(truth, dtype=np.float64)
    return float(np.mean(diff * diff))
