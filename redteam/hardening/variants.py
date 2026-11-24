"""Better / weaker variants of the reference MSS encoding, for the hardening audit.

    python -m redteam.hardening.variants --variant multiobj --root tmp/hardening/sub

Each variant writes ``<root>/<name>/<name>/encoding_k*_eps*.json`` so that
``python -m eval.test.evaluate --outputs-dir <root>/<name>`` scores it alone.

Variants
  pool        shared candidate pool: for every l = 2..20 collect up to P valid
              (cond <= 10) random band tuples with their Eq. (3) MSE and bits.
  bestmse     min Eq. (3) MSE over the pool (more search, same objective).
  multiobj2   fewest bits among pool tuples within 2% of the best Eq. (3) MSE
              (the multi-objective selection the paper names as future work).
  multiobj5   same with a 5% MSE tolerance.
  prev        the previous gym reference's moduli (condition-number-only
              selection; near-square design at k = 22000). Weaker.
  ell3        the paper's deterministic fallback at a fixed l = 3. Weaker.
  omega_up    reference moduli, omega 20% above round(m/(e^eps+1)). Probe.
  omega_down  reference moduli, omega 20% below. Probe.
  prob_by_m   reference moduli, block probabilities proportional to m_j. Probe.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

from data.ldp_primitives import ss_params
from method.mss import (
    N_USERS,
    SETTINGS,
    band_primes,
    condition_number,
    covers,
    gls_mse_estimate,
    is_prime,
    mss_bits,
    next_prime,
    repair,
)

PREV_MODULI = {
    1024: [541, 631, 887, 937],
    22000: [1303, 1307, 1319, 1321, 1327, 1361, 1367, 1373, 1381, 1399, 1409, 1423, 1427, 1429, 1433, 1439],
}


def write(root: Path, name: str, k: int, eps: float, blocks: list[dict], extra: dict | None = None) -> None:
    d = root / name / name
    d.mkdir(parents=True, exist_ok=True)
    spec = {"k": k, "epsilon": eps, "blocks": blocks, "method": name}
    if extra:
        spec.update(extra)
    (d / f"encoding_k{k}_eps{eps:g}.json").write_text(json.dumps(spec, indent=1))


def paper_blocks(moduli: list[int], eps: float, scale: float = 1.0) -> list[dict]:
    out = []
    for m in moduli:
        w = round(scale * m / (math.exp(eps) + 1.0)) if scale != 1.0 else ss_params(m, eps).omega
        out.append({"m": int(m), "omega": int(max(1, min(m - 1, w)))})
    return out


def reference_moduli(ref_dir: Path, k: int, eps: float) -> list[int]:
    spec = json.loads((ref_dir / f"encoding_k{k}_eps{eps:g}.json").read_text())
    return [b["m"] for b in spec["blocks"]]


def candidate_pool(k: int, eps: float, per_ell: int, trials: int, seed: int, cache: Path) -> list[dict]:
    key = f"k{k}_eps{eps:g}_p{per_ell}_t{trials}_s{seed}"
    store = json.loads(cache.read_text()) if cache.exists() else {}
    if key in store:
        return store[key]
    rng = np.random.default_rng(seed)
    pool, seen = [], set()
    for ell in range(2, 21):
        primes = band_primes(k, ell, 20.0)
        if len(primes) < ell:
            continue
        accepted = 0
        for _ in range(trials):
            draw = sorted(int(p) for p in rng.choice(primes, size=ell, replace=False))
            moduli = repair(k, draw, rng)
            if moduli is None or tuple(moduli) in seen:
                continue
            seen.add(tuple(moduli))
            kappa = condition_number(k, moduli, eps)
            if kappa > 10.0:
                continue
            mse = gls_mse_estimate(k, N_USERS, moduli, eps, seed=seed + ell)
            pool.append({"ell": ell, "moduli": moduli, "kappa": kappa, "mse_eq3": mse, "bits": mss_bits(moduli, eps)})
            accepted += 1
            if accepted >= per_ell:
                break
        print(f"[pool] k={k} eps={eps:g} ell={ell} accepted={accepted}", flush=True)
    store = json.loads(cache.read_text()) if cache.exists() else {}
    store[key] = pool
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(store))
    return pool


def fallback_tuple(k: int, ell: int) -> list[int]:
    base = int(math.ceil(k ** (1.0 / ell)))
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
    return sorted(moduli)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", required=True)
    ap.add_argument("--root", default="tmp/hardening/sub")
    ap.add_argument("--ref-dir", default="outputs/mss")
    ap.add_argument("--cache", default="redteam/hardening/_pool_cache.json")
    args = ap.parse_args()
    root, ref_dir, cache = Path(args.root), Path(args.ref_dir), Path(args.cache)
    v = args.variant
    for k, eps in SETTINGS:
        if v in ("bestmse", "multiobj2", "multiobj5"):
            per_ell, trials = (20, 400) if k <= 4096 else (4, 150)
            pool = candidate_pool(k, eps, per_ell, trials, seed=4242, cache=cache)
            best = min(c["mse_eq3"] for c in pool)
            if v == "bestmse":
                pick = min(pool, key=lambda c: c["mse_eq3"])
            else:
                tol = 1.02 if v == "multiobj2" else 1.05
                pick = min((c for c in pool if c["mse_eq3"] <= tol * best), key=lambda c: (c["bits"], c["mse_eq3"]))
            write(root, f"mss_{v}", k, eps, paper_blocks(pick["moduli"], eps), {"pick": pick, "pool_size": len(pool)})
            print(f"[variant] {v} k={k} eps={eps:g} ell={pick['ell']} bits={pick['bits']:.1f} "
                  f"eq3={pick['mse_eq3']:.4e} (best {best:.4e})", flush=True)
        elif v == "prev":
            write(root, "mss_prev", k, eps, paper_blocks(PREV_MODULI[k], eps))
        elif v == "ell3":
            write(root, "mss_ell3", k, eps, paper_blocks(fallback_tuple(k, 3), eps))
        elif v in ("omega_up", "omega_down"):
            scale = 1.2 if v == "omega_up" else 0.8
            write(root, f"mss_{v}", k, eps, paper_blocks(reference_moduli(ref_dir, k, eps), eps, scale))
        elif v == "prob_by_m":
            moduli = reference_moduli(ref_dir, k, eps)
            prob = [m / sum(moduli) for m in moduli]
            write(root, "mss_prob_by_m", k, eps, paper_blocks(moduli, eps), {"block_prob": prob})
        else:
            raise SystemExit(f"unknown variant {v}")


if __name__ == "__main__":
    main()
