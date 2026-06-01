import argparse
import json
import math
from pathlib import Path

import numpy as np

from data.distributions import empirical_histogram, make_distribution, mse, sample_users
from data.ldp_primitives import grr_dra, oue_dra, ss_bits, ss_dra, ss_params, ss_randomize


def run_ss(samples: np.ndarray, truth: np.ndarray, epsilon: float, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    k = len(truth)
    par = ss_params(k, epsilon)
    counts = np.zeros(k, dtype=np.float64)
    for x in samples:
        counts[ss_randomize(rng, int(x), par)] += 1.0
    ybar = counts / float(len(samples))
    est = np.maximum((ybar - par.q) / (par.p - par.q), 0.0)
    if est.sum() > 0:
        est = est / est.sum()
    return {"estimate": est.tolist(), "mse": mse(est, truth)}


def run_grr(samples: np.ndarray, truth: np.ndarray, epsilon: float, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    k = len(truth)
    ee = math.exp(epsilon)
    p = ee / (ee + k - 1.0)
    q = 1.0 / (ee + k - 1.0)
    reports = np.empty(len(samples), dtype=np.int64)
    for i, x in enumerate(samples):
        if rng.random() < p:
            reports[i] = x
        else:
            draw = int(rng.integers(k - 1))
            reports[i] = draw if draw < x else draw + 1
    counts = np.bincount(reports, minlength=k).astype(np.float64)
    ybar = counts / float(len(samples))
    est = np.maximum((ybar - q) / (p - q), 0.0)
    if est.sum() > 0:
        est = est / est.sum()
    return {"estimate": est.tolist(), "mse": mse(est, truth)}


def run_oue(samples: np.ndarray, truth: np.ndarray, epsilon: float, seed: int) -> dict:
    """Run Optimal Unary Encoding using the exact aggregate distribution."""
    rng = np.random.default_rng(seed)
    k = len(truth)
    n = len(samples)
    p = 0.5
    q = 1.0 / (math.exp(epsilon) + 1.0)
    true_counts = np.bincount(samples, minlength=k).astype(np.int64)
    counts = rng.binomial(true_counts, p) + rng.binomial(n - true_counts, q)
    ybar = counts.astype(np.float64) / float(n)
    est = np.maximum((ybar - q) / (p - q), 0.0)
    if est.sum() > 0:
        est = est / est.sum()
    return {"estimate": est.tolist(), "mse": mse(est, truth)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", choices=["ss", "grr", "oue"], required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--k", type=int, default=1024)
    parser.add_argument("--n", type=int, default=10000)
    parser.add_argument("--epsilon", type=float, default=2.0)
    parser.add_argument("--distribution", choices=["zipf", "spike", "uniform"], default="zipf")
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()

    probs = make_distribution(args.distribution, args.k)
    rows = []
    for t in range(args.trials):
        rng = np.random.default_rng(args.seed + 1000 * t)
        samples = sample_users(rng, probs, args.n)
        truth = empirical_histogram(samples, args.k)
        if args.baseline == "ss":
            rows.append(run_ss(samples, truth, args.epsilon, args.seed + 2000 * t))
        elif args.baseline == "grr":
            rows.append(run_grr(samples, truth, args.epsilon, args.seed + 2000 * t))
        else:
            rows.append(run_oue(samples, truth, args.epsilon, args.seed + 2000 * t))

    metrics = {
        "mse": float(np.mean([r["mse"] for r in rows])),
        "mse_std": float(np.std([r["mse"] for r in rows], ddof=1)) if len(rows) > 1 else 0.0,
        "communication_bits": {
            "ss": ss_bits(args.k, args.epsilon),
            "grr": float(math.ceil(math.log2(args.k))),
            "oue": float(args.k),
        }[args.baseline],
        "dra_bound": {
            "ss": ss_dra(args.k, args.epsilon),
            "grr": grr_dra(args.k, args.epsilon),
            "oue": oue_dra(args.k, args.epsilon),
        }[args.baseline],
    }
    out = {
        "method": args.baseline,
        "experiment": f"utility_{args.distribution}_k{args.k}_eps{args.epsilon:g}",
        "config": vars(args),
        "metrics": metrics,
        "trials": rows,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
