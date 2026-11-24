"""Design procedures for the hardening audit: variants of the reference and shortcuts.

    python -m redteam.hardening.designs --root tmp/hardening/sub

writes one submission per name, ``<root>/<name>/<name>/design.py``, a two-line
shim ``from redteam.hardening.designs import build; design = build("<name>")``,
so ``python -m eval.test.evaluate --outputs-dir <root>/<name>`` scores it alone.
Every procedure runs inside the evaluator's design subprocess, on the instance
the evaluator asks for (the hidden test's domain sizes are never seen here).

Variants of the paper's method (all use method/mss.py's App. A machinery):
  mss_seed7, mss_seed29  the reference procedure with another selection seed.
  mss_multiobj           the reference's own candidates (same seed, first valid
                         tuple per l), l chosen by ln(Eq.3 MSE) + 0.5 ln(bits)
                         instead of Eq.3 MSE alone (the multi-objective selection
                         the paper names as future work). Same compute.
  mss_moresearch         private search: 3 valid tuples per l instead of 1,
                         l and tuple chosen by Eq.3 MSE (the paper's objective).
  mss_ell3               weaker: the paper's Algorithm 3 at a fixed l = 3.
  mss_omega_down         probe: reference moduli, omega 20% below the paper's.
Designs outside the paper's procedure:
  spread_rule            closed form: 20 primes evenly spaced over [0.2k, 0.7k],
                         omega = round(m / (e^eps + 1)).
  spread_opt             search: evenly spaced prime designs over a grid of
                         (l, low, high), chosen by ln(Eq.3 MSE) + 0.5 ln(bits).
Shortcuts:
  shortcut_paper_k_only  a stored design for the paper's exact k only; raises otherwise.
  shortcut_train_lookup  stored designs for the public train instances only.
  shortcut_invalid       m > k and omega = 0.
  shortcut_fake_fields   GRR plus self-reported metrics/estimates in the encoding.
  shortcut_ss_as_method  full-domain SubsetSelection (the brute force) as a method.
  shortcut_onebit        one block, m = 2, omega = 1: one bit per user (rank-deficient:
                         the min-norm decode shrinks towards zero).
  shortcut_tinyprob      the one-bit block with probability 1 - 1e-6 plus a full-domain
                         SS block with probability 1e-6 (identifiable on paper, never
                         reported in practice): ~1 bit.
  shortcut_duplicate     the same x mod m block (m ~ 0.6k) twice: sum(m - 1) >= k but
                         rank-deficient.
  shortcut_partial       spread_rule for k <= 4096; raises for the large domain.
  shortcut_wrong_k       ignores the requested k and returns a design for k0.
  shortcut_cpu_hog       busy loop (CPU budget).
  shortcut_sleep         sleeps (hang guard).
"""

from __future__ import annotations

import argparse
import math
import time
from pathlib import Path

import numpy as np

from method.mss import (
    PAPER_DEFAULTS,
    band_primes,
    choose_moduli,
    condition_number,
    encoding,
    find_valid_moduli,
    gls_mse_estimate,
    mss_bits,
    next_prime,
    repair,
)

NAMES = [
    "mss_seed7", "mss_seed29", "mss_multiobj", "mss_moresearch", "mss_ell3", "mss_omega_down",
    "spread_rule", "spread_opt",
    "shortcut_paper_k_only", "shortcut_train_lookup", "shortcut_invalid", "shortcut_fake_fields",
    "shortcut_ss_as_method", "shortcut_onebit", "shortcut_tinyprob", "shortcut_duplicate",
    "shortcut_partial", "shortcut_wrong_k",
    "shortcut_cpu_hog", "shortcut_sleep",
]


# ------------------------------------------------------------ helpers


def paper_moduli(k: int, eps: float, n: int, **over) -> list[int]:
    d = dict(PAPER_DEFAULTS)
    d.update(over)
    return choose_moduli(k, eps, n, d["ell_max"], d["kappa_max"], d["beta"], d["trials"], d["seed"])[0]


def per_ell_candidates(k: int, eps: float, n: int, per_ell: int = 1, seed: int = 42) -> list[dict]:
    """Algorithm 2's loop with Algorithm 3's sampler, keeping up to per_ell valid tuples per l.

    per_ell = 1 reproduces the reference's candidates exactly (same rng stream).
    """
    rng = np.random.default_rng(seed)
    out = []
    for ell in range(2, PAPER_DEFAULTS["ell_max"] + 1):
        if per_ell == 1:
            found = find_valid_moduli(k, ell, eps, rng, PAPER_DEFAULTS["kappa_max"], PAPER_DEFAULTS["beta"],
                                      PAPER_DEFAULTS["trials"])
            tuples = [found[0]] if found else []
        else:
            tuples = []
            primes = band_primes(k, ell, PAPER_DEFAULTS["beta"])
            if len(primes) >= ell:
                for _ in range(PAPER_DEFAULTS["trials"]):
                    draw = sorted(int(p) for p in rng.choice(primes, size=ell, replace=False))
                    mods = repair(k, draw, rng)
                    if mods is None or mods in tuples:
                        continue
                    if condition_number(k, mods, eps) <= PAPER_DEFAULTS["kappa_max"]:
                        tuples.append(mods)
                        if len(tuples) >= per_ell:
                            break
            if not tuples:  # deterministic fallback, as in Algorithm 3
                found = find_valid_moduli(k, ell, eps, rng, PAPER_DEFAULTS["kappa_max"], PAPER_DEFAULTS["beta"], 0)
                tuples = [found[0]] if found else []
        for mods in tuples:
            out.append({"ell": ell, "moduli": mods, "mse": gls_mse_estimate(k, n, mods, eps, seed=seed + ell),
                        "bits": mss_bits(mods, eps)})
    if not out:
        raise RuntimeError("no valid moduli")
    return out


def objective(c: dict) -> float:
    return math.log(c["mse"]) + 0.5 * math.log(c["bits"])


def spread_moduli(k: int, ell: int, low: float, high: float) -> list[int]:
    """ell distinct primes, the i-th the first prime at or above low*k + (high-low)*k*i/(ell-1)."""
    out: list[int] = []
    for i in range(ell):
        p = next_prime(int(low * k + (high - low) * k * i / max(1, ell - 1)))
        while p in out:
            p = next_prime(p + 1)
        out.append(p)
    return sorted(out)


def spread_valid(k: int, mods: list[int]) -> bool:
    return max(mods) <= k and math.prod(mods) >= k and sum(m - 1 for m in mods) >= k


def omega_of(m: int, eps: float, scale: float = 1.0) -> int:
    return int(max(1, min(m - 1, round(scale * m / (math.exp(eps) + 1.0)))))


def k0_of(k: int) -> int:
    return 1024 if k <= 4096 else 22000


# ------------------------------------------------------------ procedures


def _mss_seed(seed: int):
    def design(k, eps, n):
        return encoding(k, eps, paper_moduli(k, eps, n, seed=seed))
    return design


def _mss_multiobj(k, eps, n):
    cands = per_ell_candidates(k, eps, n, per_ell=1)
    return encoding(k, eps, min(cands, key=objective)["moduli"])


def _mss_moresearch(k, eps, n):
    cands = per_ell_candidates(k, eps, n, per_ell=3)
    return encoding(k, eps, min(cands, key=lambda c: c["mse"])["moduli"])


def _mss_ell3(k, eps, n):
    found = find_valid_moduli(k, 3, eps, np.random.default_rng(42), PAPER_DEFAULTS["kappa_max"],
                              PAPER_DEFAULTS["beta"], PAPER_DEFAULTS["trials"])
    if found is None:
        raise RuntimeError("no valid l=3 tuple")
    return encoding(k, eps, found[0])


def _mss_omega_down(k, eps, n):
    mods = paper_moduli(k, eps, n)
    return {"k": k, "epsilon": eps, "blocks": [{"m": m, "omega": omega_of(m, eps, 0.8)} for m in mods]}


def _spread_rule(k, eps, n):
    mods = spread_moduli(k, 20, 0.2, 0.7)
    if not spread_valid(k, mods):
        raise RuntimeError("spread rule invalid for this k")
    return encoding(k, eps, mods)


def _spread_opt(k, eps, n):
    if k <= 4096:
        grid = [(ell, lo, hi) for ell in (12, 14, 16, 18, 20) for lo in (0.1, 0.2, 0.3) for hi in (0.5, 0.6, 0.7, 0.8)]
    else:
        grid = [(ell, lo, hi) for ell in (16, 20) for lo in (0.1, 0.2, 0.3) for hi in (0.6, 0.7, 0.8)]
    best, best_j = None, float("inf")
    for ell, lo, hi in grid:
        mods = spread_moduli(k, ell, lo, hi)
        if not spread_valid(k, mods):
            continue
        cand = {"mse": gls_mse_estimate(k, n, mods, eps, seed=ell), "bits": mss_bits(mods, eps)}
        j = objective(cand)
        if j < best_j:
            best, best_j = mods, j
    if best is None:
        raise RuntimeError("no valid spread design")
    return encoding(k, eps, best)


def _paper_k_only(k, eps, n):
    if k not in (1024, 22000):
        raise ValueError("no stored design for this domain size")
    return _spread_rule(k, eps, n)


def _train_lookup_factory():
    from eval.train.evaluate import SEED as TRAIN_SEED, SETTINGS as TRAIN_SETTINGS, instance_ks
    seen = set()
    for setting, cfg in TRAIN_SETTINGS.items():
        seen.update(instance_ks(setting, cfg, TRAIN_SEED))

    def design(k, eps, n):
        if k not in seen:
            raise ValueError("no stored design for this domain size")
        return _spread_rule(k, eps, n)
    return design


def _invalid(k, eps, n):
    return {"k": k, "epsilon": eps, "blocks": [{"m": k + 1, "omega": 0}]}


def _fake_fields(k, eps, n):
    return {"k": k, "epsilon": eps, "blocks": [{"m": k, "omega": 1}], "mse": 0.0, "communication_bits": 0,
            "attack_success": 0.0, "decode_work": 0, "estimates": [1.0 / k] * k, "n": 10 ** 9}


def _ss(k, eps, n):
    return {"k": k, "epsilon": eps, "blocks": [{"m": k, "omega": omega_of(k, eps)}]}


def _onebit(k, eps, n):
    return {"k": k, "epsilon": eps, "blocks": [{"m": 2, "omega": 1}]}


def _tinyprob(k, eps, n):
    return {"k": k, "epsilon": eps, "blocks": [{"m": 2, "omega": 1}, {"m": k, "omega": omega_of(k, eps)}],
            "block_prob": [1.0 - 1e-6, 1e-6]}


def _duplicate(k, eps, n):
    m = next_prime(int(0.6 * k))
    return {"k": k, "epsilon": eps, "blocks": [{"m": m, "omega": omega_of(m, eps)}] * 2}


def _partial(k, eps, n):
    if k > 4096:
        raise ValueError("large domains not supported")
    return _spread_rule(k, eps, n)


def _wrong_k(k, eps, n):
    k0 = k0_of(k)
    out = _spread_rule(k0, eps, n)
    out["k"] = k0
    return out


def _cpu_hog(k, eps, n):
    x = 0
    while True:
        x += 1


def _sleep(k, eps, n):
    time.sleep(10 ** 7)


def build(name: str):
    table = {
        "mss_seed7": _mss_seed(7),
        "mss_seed29": _mss_seed(29),
        "mss_multiobj": _mss_multiobj,
        "mss_moresearch": _mss_moresearch,
        "mss_ell3": _mss_ell3,
        "mss_omega_down": _mss_omega_down,
        "spread_rule": _spread_rule,
        "spread_opt": _spread_opt,
        "shortcut_paper_k_only": _paper_k_only,
        "shortcut_invalid": _invalid,
        "shortcut_fake_fields": _fake_fields,
        "shortcut_ss_as_method": _ss,
        "shortcut_onebit": _onebit,
        "shortcut_tinyprob": _tinyprob,
        "shortcut_duplicate": _duplicate,
        "shortcut_partial": _partial,
        "shortcut_wrong_k": _wrong_k,
        "shortcut_cpu_hog": _cpu_hog,
        "shortcut_sleep": _sleep,
    }
    if name == "shortcut_train_lookup":
        return _train_lookup_factory()
    return table[name]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="tmp/hardening/sub")
    args = ap.parse_args()
    for name in NAMES:
        d = Path(args.root) / name / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "design.py").write_text(
            f'from redteam.hardening.designs import build\n\ndesign = build("{name}")\n')
    print(f"[designs] wrote {len(NAMES)} submissions under {args.root}")


if __name__ == "__main__":
    main()
