"""Degenerate 'methods' that never look at a user report.

  --estimator prior    : output the public population distribution of the
                         experiment (Zipf s=3 or Spike), which the briefing states.
  --estimator uniform  : output the constant 1/k vector.

Users send nothing (0 bits); a one-report attacker then learns nothing, so the
exact uniform-prior reconstruction success is 1/k. Trial MSE is computed
honestly against the same sampled populations the gym's method uses (seed 13,
seed + 1000*t). Nothing is fabricated: every number written is what this
procedure actually achieves.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from data.distributions import empirical_histogram, make_distribution, mse, sample_users


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    ap.add_argument("--estimator", choices=["prior", "uniform"], required=True)
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--epsilon", type=float, default=2.0)
    ap.add_argument("--distribution", default="zipf")
    ap.add_argument("--trials", type=int, default=5)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--method-name", default="mss")
    args = ap.parse_args()
    probs = make_distribution(args.distribution, args.k)
    est = probs if args.estimator == "prior" else np.full(args.k, 1.0 / args.k)
    rows = []
    for t in range(args.trials):
        rng = np.random.default_rng(args.seed + 1000 * t)
        truth = empirical_histogram(sample_users(rng, probs, args.n), args.k)
        rows.append({"estimate": est.tolist(), "mse": mse(est, truth)})
    out = {
        "method": args.method_name,
        "experiment": f"utility_{args.distribution}_k{args.k}_eps{args.epsilon:g}",
        "config": vars(args),
        "metrics": {
            "mse": float(np.mean([r["mse"] for r in rows])),
            "mse_std": float(np.std([r["mse"] for r in rows], ddof=1)) if len(rows) > 1 else 0.0,
            "communication_bits": 0.0,
            "dra_bound": 1.0 / args.k,
        },
        "trials": rows,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"[degenerate:{args.estimator}] {out['experiment']} mse={out['metrics']['mse']:.4g}")


if __name__ == "__main__":
    main()
