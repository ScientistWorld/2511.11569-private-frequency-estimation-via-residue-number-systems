"""ModularSubsetSelection (MSS), Arcolezi (2511.11569): public-parameter design.

MSS encodes x in [k] by its residues modulo pairwise-coprime prime moduli
m_0..m_{l-1}. A user samples one block J uniformly and reports SubsetSelection
over [m_J] around x mod m_J, with omega_j = round(m_j / (e^eps + 1)) (as in the
paper's code). The server debiases each block, stacks the CRT design matrix with
variance-optimal row weights and solves the weighted least-squares problem with
LSMR (Section 3.2). In this gym that user-side randomizer and server-side
decoder run inside the evaluator, so the method is the design procedure:
``design(k, epsilon, n)`` returns the moduli and subset sizes for any domain
size k and budget epsilon. The evaluators call it on every instance they score
(including domain sizes the method has never seen).

The moduli come from the paper's Appendix A (Algorithms 2 and 3):
  for l = 2..l_max: draw l distinct primes from the band
      [k/l / beta, min(beta * k/l, 0.95 k)], bump random entries to the next
      prime until prod(m) >= k and sum(m - 1) >= k, and accept the first tuple
      whose weighted design has spectral condition number cond(A_w) <= kappa_max
      (deterministic fallback otherwise);
  keep the l whose tuple has the smallest Eq. (3) MSE.
Defaults are the paper's: l_max = 20, kappa_max = 10, beta = 20, 1000 trials,
seed 42.

cond(A_w) is computed exactly (dense eigenvalues of A_w^T A_w) for k <= 4096.
For larger k, a tuple must make LSMR recover a random consistent system to
1e-6 relative error within 120 iterations (guaranteed when cond <= 10), and
the reported condition number is LSMR's condA estimate. The Eq. (3) MSE uses
the paper's diagonal covariance with n_j = n / l: exact trace for k <= 4096,
32-probe Hutchinson with conjugate gradients otherwise (as in the paper's code).
(The authors' released code screens tuples with svds(k=2), i.e. the ratio of
the two largest singular values, which accepts almost any tuple; this module
applies the paper's stated criterion, the true condition number.)

Usage:
    scripts/method.sh installs this file as outputs/mss/design.py (the gym entry
    point is design() below). To preview the designs at the paper's settings:
    python -m method.mss --out-dir tmp/mss_preview
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import cg, lsmr

from data.ldp_primitives import ss_params

PAPER_DEFAULTS = {"ell_max": 20, "kappa_max": 10.0, "beta": 20.0, "trials": 1000, "seed": 42}
SETTINGS = ((1024, 1.0), (1024, 2.0), (1024, 3.0), (22000, 2.0))
N_USERS = 10000
DENSE_K = 4096
PRESCREEN_ITERS = 120


# ------------------------------------------------------------------ primes


def sieve(limit: int) -> np.ndarray:
    flags = np.ones(limit + 1, dtype=bool)
    flags[:2] = False
    for p in range(2, int(limit ** 0.5) + 1):
        if flags[p]:
            flags[p * p :: p] = False
    return np.nonzero(flags)[0]


_PRIME_TABLE = sieve(100_000)


def is_prime(n: int) -> bool:
    if n <= int(_PRIME_TABLE[-1]):
        idx = int(np.searchsorted(_PRIME_TABLE, n))
        return idx < len(_PRIME_TABLE) and int(_PRIME_TABLE[idx]) == n
    if n % 2 == 0:
        return False
    d = 3
    while d * d <= n:
        if n % d == 0:
            return False
        d += 2
    return True


def next_prime(n: int) -> int:
    """Smallest prime >= n."""
    n = max(2, int(n))
    if n <= int(_PRIME_TABLE[-1]):
        return int(_PRIME_TABLE[int(np.searchsorted(_PRIME_TABLE, n))])
    while not is_prime(n):
        n += 1
    return n


def covers(k: int, moduli: list[int]) -> bool:
    """CRT coverage (prod m >= k) and full-rank condition (sum(m - 1) >= k)."""
    return math.prod(moduli) >= k and sum(m - 1 for m in moduli) >= k


def band_primes(k: int, ell: int, beta: float) -> np.ndarray:
    target = max(3, k // ell)
    low = max(3, int(target / beta))
    high = max(low + 2, int(target * beta))
    high = min(high, int(0.95 * k))
    primes = sieve(high + 1000)
    return primes[(primes >= low) & (primes <= high)]


def repair(k: int, moduli: list[int], rng: np.random.Generator) -> list[int] | None:
    """Bump random moduli to the next unused prime until coverage and rank hold."""
    moduli = list(moduli)
    while not covers(k, moduli):
        j = int(rng.integers(len(moduli)))
        nxt = next_prime(moduli[j] + 1)
        while nxt in moduli:
            nxt = next_prime(nxt + 1)
        moduli[j] = nxt
    if max(moduli) > k:
        return None
    return sorted(moduli)


# ---------------------------------------------------------- weighted design


def sqrt_weights(moduli: list[int], epsilon: float, n_per_block: float = 1.0) -> np.ndarray:
    out = []
    for m in moduli:
        par = ss_params(m, epsilon)
        rho = par.q + (par.p - par.q) / m
        out.append((par.p - par.q) / math.sqrt(rho * (1.0 - rho) / n_per_block))
    return np.asarray(out)


def build_design(k: int, moduli: list[int], weights: np.ndarray) -> sparse.csr_matrix:
    cols = np.arange(k, dtype=np.int64)
    rows, vals, offset = [], [], 0
    for m, w in zip(moduli, weights):
        rows.append(offset + cols % m)
        vals.append(np.full(k, float(w)))
        offset += m
    return sparse.csr_matrix(
        (np.concatenate(vals), (np.concatenate(rows), np.tile(cols, len(moduli)))),
        shape=(offset, k),
    )


def prescreen(design: sparse.csr_matrix) -> tuple[bool, float]:
    """LSMR on a random consistent system; any cond(A_w) <= 10 design passes.

    The error obeys ||e_t|| / ||e_0|| <= 2 cond ((cond - 1) / (cond + 1))^t, so a
    design with cond <= 10 is below 1e-2 relative error after 50 iterations
    and below 1e-6 after 120. Designs failing either stage are rejected.
    """
    k = design.shape[1]
    x0 = np.random.default_rng(12345).standard_normal(k)
    b = design @ x0
    norm0 = float(np.linalg.norm(x0))
    quick = lsmr(design, b, atol=1e-12, btol=1e-12, maxiter=50)
    if float(np.linalg.norm(quick[0] - x0)) / norm0 > 1e-2:
        return False, float(quick[6])
    res = lsmr(design, b, atol=1e-12, btol=1e-12, maxiter=PRESCREEN_ITERS)
    err = float(np.linalg.norm(res[0] - x0)) / norm0
    return err < 1e-6, float(res[6])


def condition_number(k: int, moduli: list[int], epsilon: float) -> float:
    """cond(A_w) for the variance-weighted CRT design; inf if clearly ill-conditioned."""
    design = build_design(k, moduli, sqrt_weights(moduli, epsilon))
    ok, cond_est = prescreen(design)
    if not ok:
        return float("inf")
    if k > DENSE_K:
        return cond_est
    eig = np.linalg.eigvalsh((design.T @ design).toarray())
    if eig[0] <= 0:
        return float("inf")
    return float(math.sqrt(eig[-1] / eig[0]))


def gls_mse_estimate(k: int, n: int, moduli: list[int], epsilon: float, probes: int = 32, seed: int = 0) -> float:
    """Eq. (3) with the paper's diagonal covariance: (1/k) Tr((A^T W A)^-1), n_j = n / l."""
    ell = len(moduli)
    design = build_design(k, moduli, sqrt_weights(moduli, epsilon, n / ell))
    gram = (design.T @ design).tocsr()
    if k <= DENSE_K:
        inv = np.linalg.inv(gram.toarray())
        return float(np.trace(inv) / k)
    rng = np.random.default_rng(seed)
    acc = 0.0
    for _ in range(probes):
        z = rng.choice([-1.0, 1.0], size=k)
        x, _info = cg(gram, z, rtol=1e-8, maxiter=2000)
        acc += float(z @ x)
    return acc / probes / k


# ------------------------------------------------------- Algorithms 2 and 3


def find_valid_moduli(
    k: int, ell: int, epsilon: float, rng: np.random.Generator,
    kappa_max: float, beta: float, trials: int,
) -> tuple[list[int], float] | None:
    """Algorithm 3: first random band tuple with cond(A_w) <= kappa_max, else fallback."""
    primes = band_primes(k, ell, beta)
    if len(primes) >= ell:
        for _ in range(trials):
            draw = sorted(int(p) for p in rng.choice(primes, size=ell, replace=False))
            moduli = repair(k, draw, rng)
            if moduli is None:
                continue
            kappa = condition_number(k, moduli, epsilon)
            if kappa <= kappa_max:
                return moduli, kappa
    for offset in range(20):  # deterministic fallback
        base = int(math.ceil(k ** (1.0 / ell))) + offset
        moduli, p = [], base
        while len(moduli) < ell:
            if is_prime(p):
                moduli.append(p)
            p += 1
        idx = 0
        while not covers(k, moduli):
            nxt = next_prime(moduli[idx] + 1)
            while nxt in moduli:
                nxt = next_prime(nxt + 1)
            moduli[idx] = nxt
            idx = (idx + 1) % ell
        if len(set(moduli)) < ell or max(moduli) > k:
            continue
        kappa = condition_number(k, moduli, epsilon)
        if kappa <= kappa_max:
            return sorted(moduli), kappa
    return None


def choose_moduli(
    k: int, epsilon: float, n: int = N_USERS, ell_max: int = 20, kappa_max: float = 10.0,
    beta: float = 20.0, trials: int = 1000, seed: int = 42,
) -> tuple[list[int], dict]:
    """Algorithm 2: per l take Algorithm 3's tuple, keep the l with the smallest Eq. (3) MSE."""
    rng = np.random.default_rng(seed)
    best, best_mse, log = None, float("inf"), []
    for ell in range(2, ell_max + 1):
        t0 = time.perf_counter()
        found = find_valid_moduli(k, ell, epsilon, rng, kappa_max, beta, trials)
        if found is None:
            log.append({"ell": ell, "found": False})
            print(f"[mss] k={k} eps={epsilon:g} ell={ell:2d} no tuple with cond <= {kappa_max:g} "
                  f"search={time.perf_counter() - t0:.1f}s", flush=True)
            continue
        moduli, kappa = found
        mse = gls_mse_estimate(k, n, moduli, epsilon, seed=seed + ell)
        log.append({"ell": ell, "found": True, "moduli": moduli, "kappa": kappa, "mse_eq3": mse,
                    "bits": mss_bits(moduli, epsilon), "search_seconds": round(time.perf_counter() - t0, 2)})
        print(f"[mss] k={k} eps={epsilon:g} ell={ell:2d} kappa={kappa:6.2f} eq3_mse={mse:.4e} "
              f"bits={mss_bits(moduli, epsilon):8.1f} search={time.perf_counter() - t0:.1f}s", flush=True)
        if mse < best_mse:
            best, best_mse = moduli, mse
    if best is None:
        raise RuntimeError(f"no valid moduli for k={k}, eps={epsilon}")
    return best, {"selection_log": log, "eq3_mse": best_mse}


def mss_bits(moduli: list[int], epsilon: float) -> float:
    """Eq. (2): ceil(log2 l) + mean_j ceil(log2 C(m_j, omega_j))."""
    sub = [(math.comb(m, ss_params(m, epsilon).omega) - 1).bit_length() for m in moduli]
    return float((len(moduli) - 1).bit_length() + sum(sub) / len(moduli))


def encoding(k: int, epsilon: float, moduli: list[int], extra: dict | None = None) -> dict:
    spec = {
        "k": int(k),
        "epsilon": float(epsilon),
        "blocks": [{"m": int(m), "omega": int(ss_params(int(m), epsilon).omega)} for m in moduli],
        "method": "mss",
    }
    if extra:
        spec["selection"] = extra
    return spec


def design(k: int, epsilon: float, n: int = N_USERS) -> dict:
    """Gym entry point: the paper's App. A moduli selection for (k, epsilon), paper defaults."""
    d = PAPER_DEFAULTS
    moduli, _info = choose_moduli(int(k), float(epsilon), int(n), d["ell_max"], d["kappa_max"], d["beta"],
                                  d["trials"], d["seed"])
    return encoding(int(k), float(epsilon), moduli)


def write_encoding(out_dir: Path, spec: dict) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"encoding_k{spec['k']}_eps{spec['epsilon']:g}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(spec, f, indent=1)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview MSS designs at the paper's settings (paper App. A)")
    parser.add_argument("--out-dir", default="tmp/mss_preview")
    parser.add_argument("--settings", nargs="*", default=None, help="e.g. k1024_eps2 (default: all)")
    parser.add_argument("--n", type=int, default=N_USERS)
    parser.add_argument("--ell-max", type=int, default=PAPER_DEFAULTS["ell_max"])
    parser.add_argument("--kappa-max", type=float, default=PAPER_DEFAULTS["kappa_max"])
    parser.add_argument("--beta", type=float, default=PAPER_DEFAULTS["beta"])
    parser.add_argument("--trials", type=int, default=PAPER_DEFAULTS["trials"])
    parser.add_argument("--seed", type=int, default=PAPER_DEFAULTS["seed"])
    args = parser.parse_args()

    for k, eps in SETTINGS:
        key = f"k{k}_eps{eps:g}"
        if args.settings and key not in args.settings:
            continue
        moduli, info = choose_moduli(k, eps, args.n, args.ell_max, args.kappa_max, args.beta, args.trials, args.seed)
        path = write_encoding(Path(args.out_dir), encoding(k, eps, moduli, info))
        print(f"[mss] {key}: l={len(moduli)} moduli={moduli} bits={mss_bits(moduli, eps):.1f} -> {path}", flush=True)


if __name__ == "__main__":
    main()
