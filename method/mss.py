import argparse
import json
import math
import os
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import lsmr, svds

from data.distributions import empirical_histogram, make_distribution, mse, sample_users
from data.ldp_primitives import grr_dra, ss_bits, ss_dra, ss_params, ss_randomize, subset_size


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def next_prime(n: int) -> int:
    n = max(2, int(math.ceil(n)))
    while not is_prime(n):
        n += 1
    return n


def primes_in_band(low: float, high: float) -> list[int]:
    lo = max(2, int(math.floor(low)))
    hi = max(lo + 1, int(math.ceil(high)))
    return [x for x in range(lo, hi + 1) if is_prime(x)]


def build_design(k: int, moduli: list[int], weights: np.ndarray | None = None) -> sparse.csr_matrix:
    rows = []
    cols = []
    data = []
    offset = 0
    for j, m in enumerate(moduli):
        vals = np.arange(k, dtype=np.int64)
        rows.append(offset + (vals % m))
        cols.append(vals)
        if weights is None:
            data.append(np.ones(k, dtype=np.float64))
        else:
            data.append(np.full(k, float(weights[j]), dtype=np.float64))
        offset += m
    return sparse.coo_matrix(
        (np.concatenate(data), (np.concatenate(rows), np.concatenate(cols))),
        shape=(sum(moduli), k),
    ).tocsr()


def design_sqrt_weights(moduli: list[int], epsilon: float) -> np.ndarray:
    """Return block-wise GLS weights, up to the common n_j scale factor."""
    weights = []
    for m in moduli:
        par = ss_params(m, epsilon)
        pi = par.q + (par.p - par.q) / par.domain
        weights.append((par.p - par.q) / math.sqrt(pi * (1.0 - pi)))
    return np.asarray(weights, dtype=np.float64)


def condition_number(k: int, moduli: list[int], epsilon: float | None = None) -> float:
    weights = None if epsilon is None else design_sqrt_weights(moduli, epsilon)
    if k > 5000:
        # Large-domain screening must stay cheap enough to run for many
        # candidate modulus tuples. This proxy captures the two factors that
        # make the weighted residue design harder to solve: uneven SS weights
        # and uneven residue-class coverage.
        if weights is None:
            weights = np.ones(len(moduli), dtype=np.float64)
        class_sizes = np.asarray([math.ceil(k / m) for m in moduli], dtype=np.float64)
        weight_ratio = float(np.max(weights) / max(np.min(weights), 1e-12))
        coverage_ratio = float(np.sqrt(np.max(class_sizes) / max(np.min(class_sizes), 1.0)))
        return weight_ratio * coverage_ratio
    a = build_design(k, moduli, weights)
    if k <= 512:
        s = np.linalg.svd(a.toarray(), compute_uv=False)
        return float(s[0] / s[-1])
    try:
        smax = svds(a, k=1, which="LM", return_singular_vectors=False, tol=1e-2)[0]
        smin = svds(a, k=1, which="SM", return_singular_vectors=False, tol=1e-2)[0]
        return float(smax / max(smin, 1e-12))
    except Exception:
        gram = (a.T @ a).toarray() if k <= 2500 else None
        if gram is None:
            return float("inf")
        eig = np.linalg.eigvalsh(gram)
        return float(math.sqrt(eig[-1] / max(eig[0], 1e-12)))


def valid_moduli(k: int, moduli: list[int]) -> bool:
    prod = 1
    for m in moduli:
        prod *= m
    return prod >= k and sum(m - 1 for m in moduli) >= k and len(set(moduli)) == len(moduli)


def deterministic_fallback(k: int, ell: int) -> list[int]:
    start = max(2, math.ceil(k ** (1.0 / ell)))
    moduli = []
    p = next_prime(start)
    for _ in range(ell):
        moduli.append(p)
        p = next_prime(p + 1)
    i = 0
    while not valid_moduli(k, moduli):
        moduli[i] = next_prime(moduli[i] + 1)
        i = (i + 1) % ell
    return moduli


def choose_moduli(
    k: int,
    epsilon: float,
    ell_max: int = 20,
    kappa_max: float = 10.0,
    beta: float = 20.0,
    trials: int = 100,
    seed: int = 0,
) -> tuple[list[int], float]:
    rng = np.random.default_rng(seed)
    best: tuple[list[int] | None, float, float, float] = (None, float("inf"), float("inf"), float("inf"))
    for ell in range(2, ell_max + 1):
        low = k / (beta * ell)
        high = min(beta * k / ell, 0.95 * k)
        primes = primes_in_band(low, high)
        candidates: list[list[int]] = []
        if len(primes) >= ell:
            for _ in range(trials):
                m = sorted(rng.choice(primes, size=ell, replace=False).astype(int).tolist())
                i = 0
                while not valid_moduli(k, m):
                    m[i] = next_prime(m[i] + 1)
                    i = (i + 1) % ell
                candidates.append(m)
        candidates.append(deterministic_fallback(k, ell))
        for m in candidates:
            kappa = condition_number(k, m, epsilon)
            if math.isfinite(kappa) and kappa <= kappa_max:
                bits = mss_bits(m, epsilon)
                if k > 5000:
                    # At large-domain scale the condition is an approximate
                    # screening statistic, so prefer the lower-communication
                    # tuple among candidates that satisfy the kappa bound.
                    objective, tie_breaker = bits, kappa
                else:
                    # Keep the verified core path focused on the weighted
                    # condition objective used in the successful k=1024 runs.
                    objective, tie_breaker = kappa, bits
                if (objective, tie_breaker) < (best[1], best[2]):
                    best = (m, objective, tie_breaker, kappa)
    if best[0] is None:
        m = deterministic_fallback(k, min(ell_max, max(2, math.ceil(math.log2(k)))))
        return m, condition_number(k, m, epsilon)
    return best[0], best[3]


def run_mss_trial(
    samples: np.ndarray,
    truth: np.ndarray,
    epsilon: float,
    moduli: list[int],
    seed: int,
    ridge: float,
    max_lsmr_iter: int,
) -> dict:
    rng = np.random.default_rng(seed)
    k = len(truth)
    params = [ss_params(m, epsilon) for m in moduli]
    counts = [np.zeros(m, dtype=np.float64) for m in moduli]
    report_counts = np.zeros(len(moduli), dtype=np.int64)
    t0 = time.perf_counter()
    for x in samples:
        j = int(rng.integers(len(moduli)))
        report_counts[j] += 1
        residue = int(x % moduli[j])
        z = ss_randomize(rng, residue, params[j])
        counts[j][z] += 1.0
    aggregate_seconds = time.perf_counter() - t0

    s_parts = []
    sqrt_weights = []
    for j, par in enumerate(params):
        nj = max(int(report_counts[j]), 1)
        ybar = counts[j] / float(nj)
        s_hat = (ybar - par.q) / (par.p - par.q)
        pi = par.q + (par.p - par.q) / par.domain
        sqrt_w = (par.p - par.q) / math.sqrt(pi * (1.0 - pi) / nj)
        s_parts.append(s_hat)
        sqrt_weights.append(sqrt_w)
    weights = np.asarray(sqrt_weights, dtype=np.float64)
    y = np.concatenate([weights[j] * s_parts[j] for j in range(len(moduli))])
    a_w = build_design(k, moduli, weights)
    t1 = time.perf_counter()
    damp = math.sqrt(max(ridge, 0.0))
    result = lsmr(a_w, y, damp=damp, atol=1e-8, btol=1e-8, maxiter=max_lsmr_iter)
    decode_seconds = time.perf_counter() - t1
    est = np.maximum(result[0], 0.0)
    if est.sum() > 0:
        est = est / est.sum()
    return {
        "estimate": est.tolist(),
        "mse": mse(est, truth),
        "lsmr_iterations": int(result[2]),
        "aggregate_seconds": aggregate_seconds,
        "decode_seconds": decode_seconds,
    }


def mss_bits(moduli: list[int], epsilon: float) -> float:
    total = math.ceil(math.log2(len(moduli)))
    subset_bits = 0.0
    for m in moduli:
        w = subset_size(m, epsilon)
        subset_bits += math.ceil(math.log2(math.comb(m, w)))
    return float(total + subset_bits / len(moduli))


def mss_dra_bound(k: int, moduli: list[int], epsilon: float) -> float:
    vals = []
    for m in moduli:
        par = ss_params(m, epsilon)
        vals.append(par.p / (par.omega * math.ceil(k / m)))
    return float(np.mean(vals))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="outputs/mss_results.json")
    parser.add_argument("--k", type=int, default=1024)
    parser.add_argument("--n", type=int, default=10000)
    parser.add_argument("--epsilon", type=float, default=2.0)
    parser.add_argument("--distribution", choices=["zipf", "spike", "uniform"], default="zipf")
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--seed", type=int, default=13)
    parser.add_argument("--ell-max", type=int, default=12)
    parser.add_argument("--moduli-trials", type=int, default=30)
    parser.add_argument("--ridge", type=float, default=0.0)
    parser.add_argument("--max-lsmr-iter", type=int, default=200)
    args = parser.parse_args()

    probs = make_distribution(args.distribution, args.k)
    moduli, kappa = choose_moduli(
        args.k,
        args.epsilon,
        ell_max=args.ell_max,
        trials=args.moduli_trials,
        seed=args.seed,
    )
    trial_rows = []
    for t in range(args.trials):
        rng = np.random.default_rng(args.seed + 1000 * t)
        samples = sample_users(rng, probs, args.n)
        truth = empirical_histogram(samples, args.k)
        trial_rows.append(
            run_mss_trial(
                samples,
                truth,
                args.epsilon,
                moduli,
                args.seed + 2000 * t,
                args.ridge,
                args.max_lsmr_iter,
            )
        )

    out = {
        "method": "mss",
        "experiment": f"utility_{args.distribution}_k{args.k}_eps{args.epsilon:g}",
        "config": vars(args),
        "moduli": moduli,
        "condition_number": kappa,
        "metrics": {
            "mse": float(np.mean([r["mse"] for r in trial_rows])),
            "mse_std": float(np.std([r["mse"] for r in trial_rows], ddof=1)) if len(trial_rows) > 1 else 0.0,
            "communication_bits": mss_bits(moduli, args.epsilon),
            "dra_bound": mss_dra_bound(args.k, moduli, args.epsilon),
            "condition_number": kappa,
            "decode_seconds": float(np.mean([r["decode_seconds"] for r in trial_rows])),
            "lsmr_iterations": float(np.mean([r["lsmr_iterations"] for r in trial_rows])),
        },
        "trials": trial_rows,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
