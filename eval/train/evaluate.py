"""Visible (train) evaluator for the locally private frequency-estimation gym.

A submission is a directory ``outputs/<method>/`` that holds one *public
encoding* per setting, ``encoding_k<K>_eps<E>.json`` (format below). The
encoding fully specifies a single-message epsilon-LDP protocol of the form

    user with private x in [k]:
        draw a block index J ~ block_prob          (independent of x)
        compute the block value r = map_J(x) in [m_J]
        report (J, Z), Z a size-omega_J subset of [m_J] drawn by
        SubsetSelection with privacy budget epsilon around r.

This evaluator plays both sides itself. It samples the private values, runs
the randomizer, aggregates the reports and reconstructs the histogram with
the canonical unbiased weighted least-squares decoder (LSMR). It then computes
every scored number from those raw reports and estimates. Nothing a method
writes besides its encoding is read: extra JSON keys are ignored.

Encoding JSON::

    {
      "k": 1024, "epsilon": 2.0,
      "blocks": [{"m": 541, "omega": 64}, ...],   # 1 <= len <= 20
      "block_prob": [...],                         # optional, default uniform
      "maps_file": "maps_k1024_eps2.npy"           # optional (len(blocks), k)
    }                                              # int array; default x mod m

Constraints (a violation fails every metric of the experiment):
2 <= m_j <= k, 1 <= omega_j <= m_j - 1, at most 20 blocks, block_prob > 0,
map values in [0, m_j), k and epsilon equal to the setting.

Scored metrics (lower is better):
  mse                 (1/k)||f_hat - f||^2 against the trial's empirical
                      histogram, averaged over trials (no post-processing).
  communication_bits  ceil(log2 l) + sum_j P(J=j) ceil(log2 C(m_j, omega_j)).
  attack_success      exact success probability of the Bayes-optimal
                      single-report reconstruction attacker (uniform prior).
  decode_work         machine-independent server work per trial: reported
                      subset items aggregated + 2 * nnz(design) per LSMR
                      iteration.

Every subdirectory of the outputs directory is a submission; the only file
read from it is
open("outputs/<method>/encoding_k<K>_eps<E>.json") (and its maps_file). The built-in
baselines ``ss`` (SubsetSelection) and ``grr`` (randomized response) are
scored from eval-side encodings; output directories with those names are
ignored.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import traceback
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import lsmr

SLICE_NAME = "train"
SEED = 20251114
N_USERS = 10000
MAX_BLOCKS = 20
LSMR_TOL = 1e-8
LSMR_MAXITER = 2000
CHUNK_CELLS = 25_000_000
BUILTIN_BASELINES = ("ss", "grr")
METRICS = ("mse", "communication_bits", "attack_success", "decode_work")

EXPERIMENTS = {
    "utility_zipf_k1024_eps1": {"distribution": "zipf", "k": 1024, "epsilon": 1.0, "trials": 40},
    "utility_zipf_k1024_eps2": {"distribution": "zipf", "k": 1024, "epsilon": 2.0, "trials": 40},
    "utility_spike_k1024_eps2": {"distribution": "spike", "k": 1024, "epsilon": 2.0, "trials": 40},
    "utility_zipf_k1024_eps3": {"distribution": "zipf", "k": 1024, "epsilon": 3.0, "trials": 40},
    "utility_spike_k1024_eps3": {"distribution": "spike", "k": 1024, "epsilon": 3.0, "trials": 40},
    "utility_zipf_k22000_eps2": {"distribution": "zipf", "k": 22000, "epsilon": 2.0, "trials": 8},
}


class EncodingError(Exception):
    """The submission's encoding is missing or violates a constraint."""


@dataclass
class Encoding:
    k: int
    epsilon: float
    m: np.ndarray
    omega: np.ndarray
    prob: np.ndarray
    maps: np.ndarray  # (blocks, k) int64


def setting_key(k: int, epsilon: float) -> str:
    return f"k{k}_eps{epsilon:g}"


# ---------------------------------------------------------------- encodings


def _as_int(value, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise EncodingError(f"{name} must be an integer")
    if not math.isfinite(float(value)) or float(value) != int(value):
        raise EncodingError(f"{name} must be an integer")
    return int(value)


def validate_encoding(spec, k: int, epsilon: float, base_dir: Path | None) -> Encoding:
    if not isinstance(spec, dict):
        raise EncodingError("encoding must be a JSON object")
    if _as_int(spec.get("k"), "k") != k:
        raise EncodingError(f"encoding k={spec.get('k')} does not match setting k={k}")
    eps = spec.get("epsilon")
    if isinstance(eps, bool) or not isinstance(eps, (int, float)) or not math.isfinite(float(eps)):
        raise EncodingError("epsilon must be a number")
    if abs(float(eps) - epsilon) > 1e-9:
        raise EncodingError(f"encoding epsilon={eps} does not match setting epsilon={epsilon}")
    blocks = spec.get("blocks")
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= MAX_BLOCKS:
        raise EncodingError(f"blocks must be a list of 1..{MAX_BLOCKS} entries")
    m_list, w_list = [], []
    for j, block in enumerate(blocks):
        if not isinstance(block, dict):
            raise EncodingError(f"block {j} must be an object")
        m = _as_int(block.get("m"), f"blocks[{j}].m")
        w = _as_int(block.get("omega"), f"blocks[{j}].omega")
        if not 2 <= m <= k:
            raise EncodingError(f"blocks[{j}].m={m} outside [2, k]")
        if not 1 <= w <= m - 1:
            raise EncodingError(f"blocks[{j}].omega={w} outside [1, m-1]")
        m_list.append(m)
        w_list.append(w)
    ell = len(m_list)
    m_arr = np.asarray(m_list, dtype=np.int64)
    w_arr = np.asarray(w_list, dtype=np.int64)

    raw_prob = spec.get("block_prob")
    if raw_prob is None:
        prob = np.full(ell, 1.0 / ell)
    else:
        if not isinstance(raw_prob, list) or len(raw_prob) != ell:
            raise EncodingError("block_prob must list one probability per block")
        vals = []
        for v in raw_prob:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)) or float(v) <= 0:
                raise EncodingError("block_prob entries must be finite and > 0")
            vals.append(float(v))
        total = sum(vals)
        if abs(total - 1.0) > 1e-6:
            raise EncodingError(f"block_prob sums to {total}, not 1")
        prob = np.asarray(vals) / total

    maps_file = spec.get("maps_file")
    if maps_file is None:
        maps = np.arange(k, dtype=np.int64)[None, :] % m_arr[:, None]
    else:
        if base_dir is None or not isinstance(maps_file, str):
            raise EncodingError("maps_file must be a relative path inside the submission directory")
        base = base_dir.resolve()
        path = (base_dir / maps_file).resolve()
        try:
            path.relative_to(base)
        except ValueError as exc:
            raise EncodingError("maps_file must stay inside the submission directory") from exc
        if path.suffix != ".npy" or not path.is_file():
            raise EncodingError(f"maps_file {maps_file} is not an existing .npy file")
        arr = np.load(path, allow_pickle=False, mmap_mode="r")
        if arr.ndim != 2 or arr.shape != (ell, k) or not np.issubdtype(arr.dtype, np.integer):
            raise EncodingError(f"maps_file must be an integer array of shape ({ell}, {k})")
        maps = np.array(arr, dtype=np.int64)
        if (maps < 0).any() or (maps >= m_arr[:, None]).any():
            raise EncodingError("map values must lie in [0, m_j)")
    return Encoding(k=k, epsilon=float(epsilon), m=m_arr, omega=w_arr, prob=prob, maps=maps)


def load_submission_encoding(method_dir: Path, k: int, epsilon: float) -> Encoding:
    path = method_dir / f"encoding_{setting_key(k, epsilon)}.json"
    if not path.is_file():
        raise EncodingError(f"missing {path.name}")
    try:
        with open(path, "r", encoding="utf-8") as f:
            spec = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise EncodingError(f"unreadable {path.name}: {exc}") from exc
    return validate_encoding(spec, k, epsilon, method_dir)


def builtin_encoding(name: str, k: int, epsilon: float) -> Encoding:
    if name == "ss":
        omega = max(1, min(k - 1, round(k / (math.exp(epsilon) + 1.0))))
    elif name == "grr":
        omega = 1
    else:
        raise ValueError(name)
    return Encoding(
        k=k,
        epsilon=float(epsilon),
        m=np.asarray([k], dtype=np.int64),
        omega=np.asarray([omega], dtype=np.int64),
        prob=np.asarray([1.0]),
        maps=np.arange(k, dtype=np.int64)[None, :],
    )


# ------------------------------------------------------------ closed forms


def ss_pq(m: int, omega: int, epsilon: float) -> tuple[float, float]:
    e = math.exp(epsilon)
    den = omega * e + m - omega
    p = omega * e / den
    q = (omega * e * (omega - 1) + (m - omega) * omega) / ((m - 1) * den)
    return p, q


def communication_bits(enc: Encoding) -> float:
    ell = len(enc.m)
    index_bits = (ell - 1).bit_length()
    subset_bits = [(math.comb(int(m), int(w)) - 1).bit_length() for m, w in zip(enc.m, enc.omega)]
    return float(index_bits + float(np.dot(enc.prob, subset_bits)))


def attack_success(enc: Encoding) -> float:
    """Exact success of the Bayes-optimal one-report attacker, uniform prior.

    For block j with alphabet m, subset size w and e empty classes:
    (1/k) [e^eps (C(m,w) - C(e,w)) + C(e,w)] / [e^eps C(m-1,w-1) + C(m-1,w)].
    """
    e = math.exp(enc.epsilon)
    k = enc.k
    total = 0.0
    for j in range(len(enc.m)):
        m, w = int(enc.m[j]), int(enc.omega[j])
        sizes = np.bincount(enc.maps[j], minlength=m)
        empty = int((sizes == 0).sum())
        if empty >= w:
            ratio = math.exp(
                math.lgamma(empty + 1) - math.lgamma(w + 1) - math.lgamma(empty - w + 1)
                - (math.lgamma(m) - math.lgamma(w) - math.lgamma(m - w + 1))
            )
        else:
            ratio = 0.0
        dra = (e * (m / w - ratio) + ratio) / (k * (e + (m - w) / w))
        total += float(enc.prob[j]) * dra
    return float(total)


def worst_values(k: int, epsilon: float, n: int) -> dict[str, float]:
    """Value recorded for a failed run; every valid run scores at or below it."""
    e = math.exp(epsilon)
    return {
        "mse": 2.0 * (e + k - 2.0) / (n * (e - 1.0) ** 2),  # twice the GRR variance
        "communication_bits": float(k + (MAX_BLOCKS - 1).bit_length()),
        "attack_success": e / (e + k - 1.0),  # epsilon-LDP ceiling, uniform prior
        "decode_work": float(n * (k - 1) + LSMR_MAXITER * 2 * MAX_BLOCKS * k),
    }


# ------------------------------------------------------- randomize / decode


def population(distribution: str, k: int) -> np.ndarray:
    if distribution == "zipf":
        probs = np.arange(1, k + 1, dtype=np.float64) ** -3.0
        return probs / probs.sum()
    if distribution == "spike":
        probs = np.zeros(k)
        probs[0] = 1.0
        return probs
    raise ValueError(distribution)


def floyd_subsets(rng: np.random.Generator, rows: int, size: int, count: int) -> np.ndarray:
    """Boolean (rows, size) matrix; each row is an independent uniform count-subset of [size]."""
    chosen = np.zeros((rows, size), dtype=bool)
    idx = np.arange(rows)
    for top in range(size - count, size):
        draw = rng.integers(0, top + 1, size=rows)
        taken = chosen[idx, draw]
        chosen[idx, np.where(taken, top, draw)] = True
    return chosen


def randomize_block(rng: np.random.Generator, residues: np.ndarray, m: int, omega: int, p: float) -> np.ndarray:
    """Per-item report counts of SubsetSelection(m, omega) applied to each residue."""
    counts = np.zeros(m, dtype=np.int64)
    if len(residues) == 0:
        return counts
    keep = rng.random(len(residues)) < p
    counts += np.bincount(residues[keep], minlength=m)
    span = np.arange(m - 1)
    rows_per_chunk = max(1, CHUNK_CELLS // (m - 1))
    for group, fill in ((residues[keep], omega - 1), (residues[~keep], omega)):
        if fill == 0 or len(group) == 0:
            continue
        for start in range(0, len(group), rows_per_chunk):
            r = group[start:start + rows_per_chunk]
            chosen = floyd_subsets(rng, len(r), m - 1, fill)
            below = span[None, :] < r[:, None]
            counts[: m - 1] += (chosen & below).sum(axis=0)
            counts[1:] += (chosen & ~below).sum(axis=0)
    return counts


def gls_decode(enc: Encoding, counts: list[np.ndarray], n_block: np.ndarray) -> tuple[np.ndarray, int]:
    """Canonical unbiased decoder: variance-weighted least squares solved with LSMR."""
    k = enc.k
    cols = np.arange(k, dtype=np.int64)
    rows, vals, rhs = [], [], []
    offset = 0
    for j in range(len(enc.m)):
        m, w = int(enc.m[j]), int(enc.omega[j])
        p, q = ss_pq(m, w, enc.epsilon)
        nj = int(n_block[j])
        if nj > 0:
            s_hat = (counts[j] / nj - q) / (p - q)
            rho = q + (p - q) / m
            sw = (p - q) / math.sqrt(rho * (1.0 - rho) / nj)
        else:
            s_hat = np.zeros(m)
            sw = 0.0
        rows.append(offset + enc.maps[j])
        vals.append(np.full(k, sw))
        rhs.append(sw * s_hat)
        offset += m
    design = sparse.csr_matrix(
        (np.concatenate(vals), (np.concatenate(rows), np.tile(cols, len(enc.m)))),
        shape=(offset, k),
    )
    result = lsmr(design, np.concatenate(rhs), atol=LSMR_TOL, btol=LSMR_TOL, maxiter=LSMR_MAXITER)
    return result[0], int(result[2])


def run_experiment(enc: Encoding, exp_name: str, cfg: dict, seed: int, trials: int) -> dict[str, float]:
    k, eps, n = cfg["k"], cfg["epsilon"], N_USERS
    exp_id = zlib.crc32(exp_name.encode("utf-8"))
    base = population(cfg["distribution"], k)
    ell = len(enc.m)
    pq = [ss_pq(int(enc.m[j]), int(enc.omega[j]), eps) for j in range(ell)]
    mses, works = [], []
    for t in range(trials):
        rng_pop = np.random.default_rng(np.random.SeedSequence([seed, exp_id, t, 0]))
        perm = rng_pop.permutation(k)
        probs = np.empty(k)
        probs[perm] = base  # hidden relabelling of the support
        users = rng_pop.choice(k, size=n, p=probs)
        truth = np.bincount(users, minlength=k) / n
        rng = np.random.default_rng(np.random.SeedSequence([seed, exp_id, t, 1]))
        block_of = rng.choice(ell, size=n, p=enc.prob) if ell > 1 else np.zeros(n, dtype=np.int64)
        counts, n_block = [], np.zeros(ell, dtype=np.int64)
        for j in range(ell):
            members = users[block_of == j]
            n_block[j] = len(members)
            counts.append(randomize_block(rng, enc.maps[j][members], int(enc.m[j]), int(enc.omega[j]), pq[j][0]))
        estimate, iterations = gls_decode(enc, counts, n_block)
        if not np.all(np.isfinite(estimate)):
            raise EncodingError("decoder produced non-finite estimates")
        mses.append(float(np.mean((estimate - truth) ** 2)))
        items = float(np.dot(n_block, enc.omega))
        works.append(items + iterations * 2.0 * ell * k)
    return {
        "mse": float(np.mean(mses)),
        "communication_bits": communication_bits(enc),
        "attack_success": attack_success(enc),
        "decode_work": float(np.mean(works)),
    }


def score(enc_loader, exp_name: str, cfg: dict, seed: int, trials: int) -> tuple[dict[str, float], str]:
    worst = worst_values(cfg["k"], cfg["epsilon"], N_USERS)
    try:
        enc = enc_loader()
        values = run_experiment(enc, exp_name, cfg, seed, trials)
    except EncodingError as exc:
        return dict(worst), f"FAILED ({exc})"
    except Exception as exc:  # any other failure of a submission also scores as failed
        traceback.print_exc(file=sys.stderr)
        return dict(worst), f"FAILED ({type(exc).__name__}: {exc})"
    out = {}
    for key in METRICS:
        val = values[key]
        out[key] = float(worst[key]) if not math.isfinite(val) else float(min(max(val, 0.0), worst[key]))
    return out, "ok"


def discover_methods(outputs_dir: Path) -> dict[str, Path]:
    methods = {}
    if outputs_dir.is_dir():
        for path in sorted(outputs_dir.iterdir()):
            if path.is_dir() and not path.name.startswith((".", "_")):
                if path.name in BUILTIN_BASELINES:
                    print(f"[eval] ignoring outputs/{path.name}: reserved for the built-in baseline")
                    continue
                methods[path.name] = path
    return methods


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)
    os.replace(tmp, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--outputs-dir", default="outputs")
    parser.add_argument("--output", default="scoring/scores_train.json")
    parser.add_argument("--seed", type=int, default=SEED, help="audit only: alternative public seed")
    parser.add_argument("--trials-scale", type=float, default=1.0, help="audit only: scale trial counts")
    parser.add_argument("--experiments", nargs="*", default=None, help="audit only: subset of experiments")
    parser.add_argument("--no-baselines", action="store_true", help="audit only: skip built-in baselines")
    args = parser.parse_args()

    methods = discover_methods(Path(args.outputs_dir))
    names = list(EXPERIMENTS) if not args.experiments else [e for e in EXPERIMENTS if e in args.experiments]
    scores: dict = {"_slice": SLICE_NAME, "experiments": {}}
    for exp_name in names:
        cfg = EXPERIMENTS[exp_name]
        trials = max(1, int(round(cfg["trials"] * args.trials_scale)))
        k, eps = cfg["k"], cfg["epsilon"]
        results = {}
        entries = [] if args.no_baselines else [(b, (lambda b=b: builtin_encoding(b, k, eps))) for b in BUILTIN_BASELINES]
        entries += [(name, (lambda d=d: load_submission_encoding(d, k, eps))) for name, d in methods.items()]
        for name, loader in entries:
            values, status = score(loader, exp_name, cfg, args.seed, trials)
            results[name] = values
            print(
                f"[eval:{SLICE_NAME}] {exp_name:28s} {name:24s} mse={values['mse']:.4e} "
                f"bits={values['communication_bits']:.1f} attack={values['attack_success']:.5f} "
                f"work={values['decode_work']:.3e} {status}",
                flush=True,
            )
        scores["experiments"][exp_name] = {"results": results}
    write_json(Path(args.output), scores)


if __name__ == "__main__":
    sys.exit(main())
