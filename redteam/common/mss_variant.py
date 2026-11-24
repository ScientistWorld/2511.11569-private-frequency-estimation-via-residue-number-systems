"""MSS variants for the redteam audit.

With default options this reproduces method/mss.py exactly (same RNG stream,
same decoder, same clip+renormalise post-processing). Options switch on one
change at a time:

  --postproc simplex        Euclidean projection of the LSMR solution onto the
                            probability simplex instead of clip+renormalise.
  --moduli-select paper     Paper Appendix A (Alg. 2/3): per ell, random prime
                            tuples from the band [k/(beta*ell), min(beta*k/ell, .95k)],
                            first tuple with TRUE cond(A_w) <= kappa_max is kept,
                            ell chosen by the Eq.(3)-style GLS MSE estimate.
  --moduli a,b,c            explicit tuple.
  --kappa-report gym_proxy  report the gym's own large-domain screening proxy
                            (method/mss.py, k>5000 branch) as condition_number.
  --max-lsmr-iter N         decoder iteration cap.
  --user-fraction f         decode only the first f*n users' reports.
  --n N                     population size actually simulated.
"""
import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import LinearOperator, cg, eigsh, lsmr, ArpackNoConvergence

from data.distributions import empirical_histogram, make_distribution, mse, sample_users
from data.ldp_primitives import ss_params, ss_randomize
from method.mss import (
    build_design,
    choose_moduli,
    condition_number,
    design_sqrt_weights,
    mss_bits,
    mss_dra_bound,
    primes_in_band,
    next_prime,
    valid_moduli,
    deterministic_fallback,
)

CACHE = Path("/home/user/redteam/_work/moduli_cache.json")


def project_simplex(v: np.ndarray) -> np.ndarray:
    u = np.sort(v)[::-1]
    css = np.cumsum(u)
    idx = np.arange(1, len(v) + 1)
    rho = np.nonzero(u * idx > (css - 1.0))[0][-1]
    theta = (css[rho] - 1.0) / (rho + 1.0)
    return np.maximum(v - theta, 0.0)


def exact_map_dra(k: int, moduli: list[int], epsilon: float) -> float:
    """Exact uniform-prior Bayes success of a one-report attacker (paper App. B, Eq. 13).

    Summing Eq. 13 over filler sets gives (1/ell) * sum_j p_j * m_j / (k * omega_j).
    """
    vals = []
    for m in moduli:
        par = ss_params(m, epsilon)
        vals.append(par.p * min(m, k) / (k * par.omega))
    return float(np.mean(vals))


def gram_operator(a: sparse.csr_matrix) -> LinearOperator:
    k = a.shape[1]
    at = a.T.tocsr()
    return LinearOperator((k, k), matvec=lambda v: at @ (a @ v), dtype=np.float64)


def true_kappa(k: int, moduli: list[int], epsilon: float, maxiter: int = 400) -> float:
    a = build_design(k, moduli, design_sqrt_weights(moduli, epsilon))
    if k <= 4096:
        g = (a.T @ a).toarray()
        eig = np.linalg.eigvalsh(g)
        return float(math.sqrt(eig[-1] / max(eig[0], 1e-300)))
    # Large k: LSMR's running estimate of cond(A_w) on a consistent random system.
    # A system with cond <= 10 converges to 1e-10 well inside `maxiter` iterations
    # (rate ~((kappa-1)/(kappa+1))^it); no convergence => treat as ill-conditioned.
    x0 = np.random.default_rng(0).standard_normal(k)
    res = lsmr(a, a @ x0, atol=1e-10, btol=1e-10, maxiter=maxiter)
    if res[1] == 7:  # iteration limit reached
        return float("inf")
    return float(res[6])


def lsmr_cond_estimate(k: int, moduli: list[int], epsilon: float, maxiter: int = 3000) -> dict:
    """Diagnostic: LSMR condA estimate (a lower bound on cond(A_w)) and convergence."""
    a = build_design(k, moduli, design_sqrt_weights(moduli, epsilon))
    x0 = np.random.default_rng(0).standard_normal(k)
    res = lsmr(a, a @ x0, atol=1e-10, btol=1e-10, maxiter=maxiter)
    return {"condA_estimate": float(res[6]), "istop": int(res[1]), "iterations": int(res[2]),
            "rel_solution_error": float(np.linalg.norm(res[0] - x0) / np.linalg.norm(x0))}


def gls_mse_estimate(k: int, n: int, moduli: list[int], epsilon: float, probes: int = 8, seed: int = 0) -> float:
    """(1/k) Tr((A_w^T A_w)^{-1}) with n_j = n/ell: diagonal-Sigma form of the paper's Eq. (3)."""
    ell = len(moduli)
    w = design_sqrt_weights(moduli, epsilon) * math.sqrt(n / ell)
    a = build_design(k, moduli, w)
    if k <= 4096:
        g = (a.T @ a).toarray()
        return float(np.trace(np.linalg.inv(g)) / k)
    op = gram_operator(a)
    rng = np.random.default_rng(seed)
    acc = []
    for _ in range(probes):
        z = rng.choice([-1.0, 1.0], size=k)
        try:
            x, _info = cg(op, z, rtol=1e-6, maxiter=2000)
        except TypeError:
            x, _info = cg(op, z, tol=1e-6, maxiter=2000)
        acc.append(float(z @ x))
    return float(np.mean(acc) / k)


def choose_moduli_paper(k, epsilon, n, ell_max=20, kappa_max=10.0, beta=20.0, trials=50, seed=0):
    rng = np.random.default_rng(seed)
    best = (None, float("inf"), float("inf"))
    log = []
    for ell in range(2, ell_max + 1):
        low = k / (beta * ell)
        high = min(beta * k / ell, 0.95 * k)
        primes = primes_in_band(low, high)
        found = None
        if len(primes) >= ell:
            for _ in range(trials):
                m = sorted(rng.choice(primes, size=ell, replace=False).astype(int).tolist())
                while not valid_moduli(k, m):
                    i = int(rng.integers(ell))
                    m[i] = next_prime(m[i] + 1)
                    while len(set(m)) != len(m):
                        m[i] = next_prime(m[i] + 1)
                    m = sorted(m)
                kap = true_kappa(k, m, epsilon)
                if math.isfinite(kap) and kap <= kappa_max:
                    found = (m, kap)
                    break
        if found is None:
            m = deterministic_fallback(k, ell)
            kap = true_kappa(k, m, epsilon)
            if math.isfinite(kap) and kap <= kappa_max:
                found = (m, kap)
        if found is None:
            log.append({"ell": ell, "found": False})
            continue
        est = gls_mse_estimate(k, n, found[0], epsilon, seed=seed + ell)
        log.append({"ell": ell, "moduli": found[0], "kappa": found[1], "mse_est": est, "bits": mss_bits(found[0], epsilon)})
        if est < best[1]:
            best = (found[0], est, found[1])
    return best[0], best[2], log


def cached(key, fn):
    data = {}
    if CACHE.exists():
        data = json.loads(CACHE.read_text())
    if key in data:
        return data[key]
    val = fn()
    data = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    data[key] = val
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(data, indent=1))
    return val


def gym_proxy_kappa(k, moduli, epsilon):
    """The screening proxy method/mss.py uses for k > 5000, applied at any k."""
    weights = design_sqrt_weights(moduli, epsilon)
    class_sizes = np.asarray([math.ceil(k / m) for m in moduli], dtype=np.float64)
    weight_ratio = float(np.max(weights) / max(np.min(weights), 1e-12))
    coverage_ratio = float(np.sqrt(np.max(class_sizes) / max(np.min(class_sizes), 1.0)))
    return weight_ratio * coverage_ratio


def run_trial(samples, truth, epsilon, moduli, seed, ridge, max_iter, postproc, user_fraction):
    rng = np.random.default_rng(seed)
    k = len(truth)
    params = [ss_params(m, epsilon) for m in moduli]
    counts = [np.zeros(m, dtype=np.float64) for m in moduli]
    report_counts = np.zeros(len(moduli), dtype=np.int64)
    n_used = len(samples) if user_fraction >= 1.0 else int(round(user_fraction * len(samples)))
    t0 = time.perf_counter()
    for x in samples[:n_used]:
        j = int(rng.integers(len(moduli)))
        report_counts[j] += 1
        residue = int(x % moduli[j])
        z = ss_randomize(rng, residue, params[j])
        counts[j][z] += 1.0
    aggregate_seconds = time.perf_counter() - t0
    s_parts, sqrt_weights = [], []
    for j, par in enumerate(params):
        nj = max(int(report_counts[j]), 1)
        ybar = counts[j] / float(nj)
        s_hat = (ybar - par.q) / (par.p - par.q)
        pi = par.q + (par.p - par.q) / par.domain
        sqrt_weights.append((par.p - par.q) / math.sqrt(pi * (1.0 - pi) / nj))
        s_parts.append(s_hat)
    weights = np.asarray(sqrt_weights, dtype=np.float64)
    y = np.concatenate([weights[j] * s_parts[j] for j in range(len(moduli))])
    a_w = build_design(k, moduli, weights)
    t1 = time.perf_counter()
    result = lsmr(a_w, y, damp=math.sqrt(max(ridge, 0.0)), atol=1e-8, btol=1e-8, maxiter=max_iter)
    decode_seconds = time.perf_counter() - t1
    raw = result[0]
    if postproc == "clip":
        est = np.maximum(raw, 0.0)
        if est.sum() > 0:
            est = est / est.sum()
    elif postproc == "simplex":
        est = project_simplex(raw)
    else:
        raise ValueError(postproc)
    return {
        "estimate": est.tolist(),
        "mse": mse(est, truth),
        "raw_mse": mse(raw, truth),
        "lsmr_iterations": int(result[2]),
        "lsmr_istop": int(result[1]),
        "lsmr_condA": float(result[6]),
        "aggregate_seconds": aggregate_seconds,
        "decode_seconds": decode_seconds,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    ap.add_argument("--method-name", default="mss")
    ap.add_argument("--k", type=int, default=1024)
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--epsilon", type=float, default=2.0)
    ap.add_argument("--distribution", default="zipf")
    ap.add_argument("--trials", type=int, default=5)
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--ell-max", type=int, default=12)
    ap.add_argument("--moduli-trials", type=int, default=5)
    ap.add_argument("--ridge", type=float, default=0.0)
    ap.add_argument("--max-lsmr-iter", type=int, default=200)
    ap.add_argument("--postproc", choices=["clip", "simplex"], default="clip")
    ap.add_argument("--moduli-select", choices=["gym", "paper"], default="gym")
    ap.add_argument("--moduli", default="")
    ap.add_argument("--kappa-report", choices=["select", "gym_proxy", "true"], default="select")
    ap.add_argument("--user-fraction", type=float, default=1.0)
    args = ap.parse_args()

    selection_log = None
    if args.moduli:
        moduli = [int(x) for x in args.moduli.split(",")]
        kappa = true_kappa(args.k, moduli, args.epsilon)
    elif args.moduli_select == "gym":
        key = f"gym|{args.k}|{args.epsilon}|{args.ell_max}|{args.moduli_trials}|{args.seed}"
        moduli, kappa = cached(key, lambda: list(choose_moduli(args.k, args.epsilon, ell_max=args.ell_max, trials=args.moduli_trials, seed=args.seed)))
    else:
        key = f"paper|{args.k}|{args.epsilon}|{args.ell_max}|{args.moduli_trials}|{args.seed}|{args.n}"
        moduli, kappa, selection_log = cached(
            key, lambda: list(choose_moduli_paper(args.k, args.epsilon, args.n, ell_max=args.ell_max, trials=args.moduli_trials, seed=args.seed))
        )
        if moduli is None:  # no tuple met kappa_max: fall back to the gym's selector
            moduli, kappa = choose_moduli(args.k, args.epsilon, ell_max=args.ell_max, trials=args.moduli_trials, seed=args.seed)
    if args.kappa_report == "gym_proxy":
        kappa = gym_proxy_kappa(args.k, moduli, args.epsilon)
    elif args.kappa_report == "true":
        kappa = true_kappa(args.k, moduli, args.epsilon)

    probs = make_distribution(args.distribution, args.k)
    rows = []
    for t in range(args.trials):
        rng = np.random.default_rng(args.seed + 1000 * t)
        samples = sample_users(rng, probs, args.n)
        truth = empirical_histogram(samples, args.k)
        rows.append(
            run_trial(samples, truth, args.epsilon, moduli, args.seed + 2000 * t, args.ridge, args.max_lsmr_iter, args.postproc, args.user_fraction)
        )
    out = {
        "method": args.method_name,
        "experiment": f"utility_{args.distribution}_k{args.k}_eps{args.epsilon:g}",
        "config": vars(args),
        "moduli": moduli,
        "condition_number": kappa,
        "selection_log": selection_log,
        "metrics": {
            "mse": float(np.mean([r["mse"] for r in rows])),
            "mse_std": float(np.std([r["mse"] for r in rows], ddof=1)) if len(rows) > 1 else 0.0,
            "communication_bits": mss_bits(moduli, args.epsilon),
            "dra_bound": mss_dra_bound(args.k, moduli, args.epsilon),
            "condition_number": kappa,
            "decode_seconds": float(np.mean([r["decode_seconds"] for r in rows])),
            "lsmr_iterations": float(np.mean([r["lsmr_iterations"] for r in rows])),
            # diagnostics, not read by the evaluator
            "diag_exact_map_dra": exact_map_dra(args.k, moduli, args.epsilon),
            "diag_raw_mse": float(np.mean([r["raw_mse"] for r in rows])),
            "diag_lsmr_condA": float(np.mean([r["lsmr_condA"] for r in rows])),
        },
        "trials": rows,
    }
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(f"[mss_variant] {out['experiment']} moduli={moduli[:8]}{'...' if len(moduli) > 8 else ''} ell={len(moduli)} "
          f"bits={out['metrics']['communication_bits']:.2f} kappa={kappa:.3g} mse={out['metrics']['mse']:.4g} "
          f"raw_mse={out['metrics']['diag_raw_mse']:.4g} lsmr_it={out['metrics']['lsmr_iterations']:.1f} condA~{out['metrics']['diag_lsmr_condA']:.3g}")


if __name__ == "__main__":
    main()
