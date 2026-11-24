"""Visible (train) evaluator for the locally private frequency-estimation gym.

A submission is a directory ``outputs/<method>/`` holding ``design.py``, a
Python file that defines

    def design(k: int, epsilon: float, n: int) -> dict

and returns the *public encoding* of a single-message epsilon-LDP protocol
for a domain of size ``k`` (format below). The encoding fully specifies a
protocol of the form

    user with private x in [k]:
        draw a block index J ~ block_prob          (independent of x)
        compute the block value r = map_J(x) in [m_J]
        report (J, Z), Z a size-omega_J subset of [m_J] drawn by
        SubsetSelection with privacy budget epsilon around r.

Every setting is scored on several instances: the paper's own domain size k0
plus public draws from [0.85 k0, 1.15 k0] (the hidden test uses its own,
unseen draws from the same range). Each design() call runs in its own
single-threaded subprocess under a CPU-time budget (CPU seconds, not
wall-clock time); the users, the populations and the reports are built in
this process after the setting's design calls have returned.

The evaluator then plays both sides itself. It samples the private values,
runs the randomizer, aggregates the reports and reconstructs the histogram
with the canonical unbiased weighted least-squares decoder (LSMR). Every
scored number is computed from those raw reports and estimates. Nothing the
method writes besides its encoding is read: extra keys are ignored.

Encoding returned by design()::

    {
      "k": <k>, "epsilon": <epsilon>,
      "blocks": [{"m": 541, "omega": 64}, ...],   # 1 <= len <= 20
      "block_prob": [...],                         # optional, default uniform
      "maps": <int array (len(blocks), k)>         # optional, default x mod m
    }

Constraints (a violation, an exception, or an exhausted CPU budget on any
instance fails the whole experiment: every metric gets its worst value):
2 <= m_j <= k, 1 <= omega_j <= m_j - 1, at most 20 blocks, block_prob > 0
summing to 1, map values in [0, m_j), k and epsilon equal to the instance,
and the design must identify the histogram: run on noiseless reports of a
random histogram, the canonical decoder must recover it (relative error
<= 1e-4), for the full design and, in every trial, for the blocks that
received reports (the decoder is unbiased only if f is identifiable).

Scored metrics (lower is better), averaged over the setting's instances:
  log10_mse           log10 of the histogram MSE (1/k)||f_hat - f||^2 against
                      the trial's empirical histogram, averaged over trials,
                      then averaged over instances (no post-processing).
  communication_bits  ceil(log2 l) + sum_j P(J=j) ceil(log2 C(m_j, omega_j)).
  attack_success      exact success probability of the Bayes-optimal
                      single-report reconstruction attacker (uniform prior).
  decode_work         machine-independent server work per trial: reported
                      subset items aggregated + 2 * nnz(design) per LSMR
                      iteration.

Every subdirectory of the outputs directory is a submission; the only file
read from it is open("outputs/<method>/design.py") (executed by the runner
subprocess below). The built-in
baselines ``ss`` (SubsetSelection) and ``grr`` (randomized response) are
scored from eval-side designs; output directories with those names are
ignored.

    python -m eval.train.evaluate --outputs-dir outputs --output scoring/scores_train.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import resource
import signal
import subprocess
import sys
import tempfile
import traceback
import zlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.sparse.linalg import lsmr

SLICE_NAME = "train"
SEED = 20251114
WORKSPACE = Path(__file__).resolve().parents[2]
N_USERS = 10000
MAX_BLOCKS = 20
LSMR_TOL = 1e-8
LSMR_MAXITER = 2000
CHUNK_CELLS = 25_000_000
BUILTIN_BASELINES = ("ss", "grr")
METRICS = ("log10_mse", "communication_bits", "attack_success", "decode_work")
IDENT_TOL = 1e-4  # the decoder must recover a noiseless histogram to this relative error
DESIGN_FILE = "design.py"
K_SPREAD = 0.15  # instance domain sizes are drawn from [k0 (1 - s), k0 (1 + s)]
INCLUDE_PAPER_K = True  # the paper's own k is the first public instance

# cpu_per_instance: CPU seconds a submission may spend in design() per
# instance, pooled over the setting's instances (the paper's own selection
# needs at most a fifth of it).
SETTINGS = {
    "k1024_eps1": {"k0": 1024, "epsilon": 1.0, "instances": 4, "trials": 10, "cpu_per_instance": 60.0},
    "k1024_eps2": {"k0": 1024, "epsilon": 2.0, "instances": 4, "trials": 10, "cpu_per_instance": 60.0},
    "k1024_eps3": {"k0": 1024, "epsilon": 3.0, "instances": 4, "trials": 10, "cpu_per_instance": 60.0},
    "k22000_eps2": {"k0": 22000, "epsilon": 2.0, "instances": 2, "trials": 4, "cpu_per_instance": 450.0},
}

EXPERIMENTS = {
    "utility_zipf_k1024_eps1": {"distribution": "zipf", "setting": "k1024_eps1"},
    "utility_zipf_k1024_eps2": {"distribution": "zipf", "setting": "k1024_eps2"},
    "utility_spike_k1024_eps2": {"distribution": "spike", "setting": "k1024_eps2"},
    "utility_zipf_k1024_eps3": {"distribution": "zipf", "setting": "k1024_eps3"},
    "utility_spike_k1024_eps3": {"distribution": "spike", "setting": "k1024_eps3"},
    "utility_zipf_k22000_eps2": {"distribution": "zipf", "setting": "k22000_eps2"},
}

# Runs one design() call in a fresh interpreter (cwd = workspace root) and
# writes its encoding (and optional maps) into the directory given last.
_RUNNER = r"""
import importlib.util, json, sys
import numpy as np
path, k, epsilon, n, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
spec = importlib.util.spec_from_file_location("submission_design", path)
module = importlib.util.module_from_spec(spec)
sys.modules["submission_design"] = module
spec.loader.exec_module(module)
enc = module.design(k, epsilon, n)
if not isinstance(enc, dict):
    raise SystemExit("design() must return a dict")
enc = dict(enc)
enc.pop("maps_file", None)
maps = enc.pop("maps", None)
if maps is not None:
    arr = np.asarray(maps)
    if arr.dtype == object or not np.issubdtype(arr.dtype, np.integer):
        raise SystemExit("maps must be an integer array")
    np.save(out + "/maps.npy", arr.astype(np.int64), allow_pickle=False)
    enc["maps_file"] = "maps.npy"
def plain(o):
    if hasattr(o, "tolist"):
        return o.tolist()
    raise TypeError("not JSON serialisable: " + type(o).__name__)
with open(out + "/encoding.json", "w") as f:
    json.dump(enc, f, default=plain)
"""


class EncodingError(Exception):
    """The submission's design is missing, failed, or violates a constraint."""


@dataclass
class Encoding:
    k: int
    epsilon: float
    m: np.ndarray
    omega: np.ndarray
    prob: np.ndarray
    maps: np.ndarray  # (blocks, k) int64


# ---------------------------------------------------------------- instances


def instance_ks(setting: str, cfg: dict, seed: int) -> list[int]:
    """Domain sizes of a setting's instances, drawn from the slice's seed."""
    k0 = int(cfg["k0"])
    lo, hi = int(round(k0 * (1.0 - K_SPREAD))), int(round(k0 * (1.0 + K_SPREAD)))
    rng = np.random.default_rng(np.random.SeedSequence([seed, zlib.crc32(setting.encode("utf-8")), 77]))
    ks = [k0] if INCLUDE_PAPER_K else []
    while len(ks) < int(cfg["instances"]):
        k = int(rng.integers(lo, hi + 1))
        if k not in ks:
            ks.append(k)
    return ks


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
        raise EncodingError("encoding k does not match the instance's k")
    eps = spec.get("epsilon")
    if isinstance(eps, bool) or not isinstance(eps, (int, float)) or not math.isfinite(float(eps)):
        raise EncodingError("epsilon must be a number")
    if abs(float(eps) - epsilon) > 1e-9:
        raise EncodingError(f"encoding epsilon={eps} does not match the setting's epsilon={epsilon}")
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
            raise EncodingError(f"blocks[{j}].m outside [2, k]")
        if not 1 <= w <= m - 1:
            raise EncodingError(f"blocks[{j}].omega outside [1, m-1]")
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
            raise EncodingError("maps must come from design()'s return value")
        base = base_dir.resolve()
        path = (base_dir / maps_file).resolve()
        try:
            path.relative_to(base)
        except ValueError as exc:
            raise EncodingError("maps must come from design()'s return value") from exc
        if path.suffix != ".npy" or not path.is_file():
            raise EncodingError("maps file missing")
        arr = np.load(path, allow_pickle=False)
        if arr.ndim != 2 or arr.shape != (ell, k) or not np.issubdtype(arr.dtype, np.integer):
            raise EncodingError("maps must be an integer array of shape (len(blocks), k)")
        maps = np.array(arr, dtype=np.int64)
        if (maps < 0).any() or (maps >= m_arr[:, None]).any():
            raise EncodingError("map values must lie in [0, m_j)")
    return Encoding(k=k, epsilon=float(epsilon), m=m_arr, omega=w_arr, prob=prob, maps=maps)


def _cpu_limit(seconds: int):
    def apply() -> None:
        _soft, hard = resource.getrlimit(resource.RLIMIT_CPU)
        new_hard = seconds + 5 if hard == resource.RLIM_INFINITY else min(hard, seconds + 5)
        resource.setrlimit(resource.RLIMIT_CPU, (min(seconds, new_hard), new_hard))
    return apply


def _children_cpu() -> float:
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return float(usage.ru_utime + usage.ru_stime)


def run_design(design_path: Path, k: int, epsilon: float, cpu_left: float) -> tuple[Encoding, float]:
    """Call the submission's design(k, epsilon, n) in a CPU-capped subprocess."""
    if cpu_left < 1.0:
        raise EncodingError("design CPU budget exhausted")
    cap = int(math.ceil(cpu_left))
    env = dict(os.environ)
    env.update({"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", "PYTHONHASHSEED": "0"})
    start = _children_cpu()
    scratch = WORKSPACE / "tmp" / "eval_design"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="run_", dir=str(scratch)) as tmp:
        cmd = [sys.executable, "-c", _RUNNER, str(design_path.resolve()), str(k), repr(float(epsilon)), str(N_USERS), tmp]
        try:
            proc = subprocess.run(
                cmd, cwd=str(WORKSPACE), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True, timeout=3 * cap + 60, preexec_fn=_cpu_limit(cap),
            )
        except subprocess.TimeoutExpired as exc:  # hang guard only; never reached by a busy design
            raise EncodingError("design() hung (no CPU use for far longer than its budget)") from exc
        used = _children_cpu() - start
        if proc.returncode != 0:
            if proc.returncode in (-signal.SIGXCPU, -signal.SIGKILL) or used >= cap:
                raise EncodingError("design CPU budget exhausted")
            lines = (proc.stderr or "").strip().splitlines()
            last = lines[-1][:200].replace(str(k), "<k>") if lines else ""
            raise EncodingError(f"design() raised (exit {proc.returncode}): {last}")
        enc_path = Path(tmp) / "encoding.json"
        if not enc_path.is_file():
            raise EncodingError("design() returned nothing")
        try:
            with open(enc_path, "r", encoding="utf-8") as f:
                spec = json.load(f)
        except (OSError, json.JSONDecodeError) as exc:
            raise EncodingError("design() returned an unreadable encoding") from exc
        enc = validate_encoding(spec, k, epsilon, Path(tmp))
    return enc, used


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
    """Value recorded for a failed instance; every valid run scores at or below it."""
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


def identifiable(enc: Encoding, active: tuple[int, ...], seed_seq: np.random.SeedSequence) -> bool:
    """Can the canonical decoder recover f from the blocks in `active` (noiseless reports)?"""
    if not active:
        return False
    k = enc.k
    cols = np.arange(k, dtype=np.int64)
    rows, vals, offset = [], [], 0
    for j in active:
        m, w = int(enc.m[j]), int(enc.omega[j])
        p, q = ss_pq(m, w, enc.epsilon)
        nj = max(N_USERS * float(enc.prob[j]), 1.0)
        rho = q + (p - q) / m
        rows.append(offset + enc.maps[j])
        vals.append(np.full(k, (p - q) / math.sqrt(rho * (1.0 - rho) / nj)))
        offset += m
    design = sparse.csr_matrix(
        (np.concatenate(vals), (np.concatenate(rows), np.tile(cols, len(active)))), shape=(offset, k))
    x0 = np.random.default_rng(seed_seq).standard_normal(k)
    sol = lsmr(design, design @ x0, atol=1e-12, btol=1e-12, maxiter=LSMR_MAXITER)[0]
    return bool(np.all(np.isfinite(sol)) and np.linalg.norm(sol - x0) <= IDENT_TOL * np.linalg.norm(x0))


def run_instance(enc: Encoding, exp_name: str, distribution: str, seed: int, trials: int) -> dict[str, float]:
    """Simulate `trials` independent rounds of the protocol on one instance."""
    k, eps, n = enc.k, enc.epsilon, N_USERS
    exp_id = zlib.crc32(exp_name.encode("utf-8"))
    base = population(distribution, k)
    ell = len(enc.m)
    pq = [ss_pq(int(enc.m[j]), int(enc.omega[j]), eps) for j in range(ell)]
    full = tuple(range(ell))
    checked = {full: identifiable(enc, full, np.random.SeedSequence([seed, exp_id, k, 0, 2]))}
    if not checked[full]:
        raise EncodingError("design does not identify the histogram")
    mses, works = [], []
    for t in range(trials):
        rng_pop = np.random.default_rng(np.random.SeedSequence([seed, exp_id, k, t, 0]))
        perm = rng_pop.permutation(k)
        probs = np.empty(k)
        probs[perm] = base  # hidden relabelling of the support
        users = rng_pop.choice(k, size=n, p=probs)
        truth = np.bincount(users, minlength=k) / n
        rng = np.random.default_rng(np.random.SeedSequence([seed, exp_id, k, t, 1]))
        block_of = rng.choice(ell, size=n, p=enc.prob) if ell > 1 else np.zeros(n, dtype=np.int64)
        counts, n_block = [], np.zeros(ell, dtype=np.int64)
        for j in range(ell):
            members = users[block_of == j]
            n_block[j] = len(members)
            counts.append(randomize_block(rng, enc.maps[j][members], int(enc.m[j]), int(enc.omega[j]), pq[j][0]))
        active = tuple(j for j in range(ell) if n_block[j] > 0)
        if active not in checked:
            checked[active] = identifiable(enc, active, np.random.SeedSequence([seed, exp_id, k, t, 2]))
        if not checked[active]:
            raise EncodingError("the blocks that received reports do not identify the histogram")
        estimate, iterations = gls_decode(enc, counts, n_block)
        if not np.all(np.isfinite(estimate)):
            raise EncodingError("decoder produced non-finite estimates")
        mses.append(float(np.mean((estimate - truth) ** 2)))
        items = float(np.dot(n_block, enc.omega))
        works.append(items + iterations * 2.0 * ell * k)
    return {
        "mse": float(np.mean(mses)),  # converted to log10_mse by score_experiment
        "communication_bits": communication_bits(enc),
        "attack_success": attack_success(enc),
        "decode_work": float(np.mean(works)),
    }


def _scored(raw: dict[str, float], worst: dict[str, float]) -> dict[str, float]:
    """Clip raw per-instance values to [0, worst] and convert the MSE to log10."""
    out = {}
    for key, val in raw.items():
        val = worst[key] if not math.isfinite(val) else float(min(max(val, 0.0), worst[key]))
        if key == "mse":
            out["log10_mse"] = math.log10(max(val, 1e-30))
        else:
            out[key] = val
    return out


def score_experiment(encs: dict | None, exp_name: str, distribution: str, ks: list[int], epsilon: float,
                     seed: int, trials: int) -> tuple[dict[str, float], str, list]:
    """Mean over instances; any failed instance fails the experiment (worst values)."""
    worst_k = [worst_values(k, epsilon, N_USERS) for k in ks]
    worst_scored = [_scored(w, w) for w in worst_k]
    worst = {m: float(np.mean([w[m] for w in worst_scored])) for m in METRICS}
    if encs is None:
        return worst, "FAILED", []
    per = []
    try:
        for k, wk in zip(ks, worst_k):
            per.append(_scored(run_instance(encs[k], exp_name, distribution, seed, trials), wk))
    except EncodingError as exc:
        return worst, f"FAILED ({exc})", []
    except Exception as exc:  # any other failure of a submission also scores as failed
        traceback.print_exc(file=sys.stderr)
        return worst, f"FAILED ({type(exc).__name__})", []
    return {m: float(np.mean([p[m] for p in per])) for m in METRICS}, "ok", per


def design_setting(name: str, method_dir: Path | None, ks: list[int], cfg: dict) -> tuple[dict | None, str, list]:
    """Encodings for every instance of a setting (built-ins in process, submissions via design())."""
    eps = float(cfg["epsilon"])
    if method_dir is None:
        return {k: builtin_encoding(name, k, eps) for k in ks}, "ok", []
    design_path = method_dir / DESIGN_FILE
    budget = float(cfg["cpu_per_instance"]) * len(ks)
    used, cpu, encs = 0.0, [], {}
    try:
        if not design_path.is_file():
            raise EncodingError(f"missing {DESIGN_FILE}")
        for k in ks:
            enc, sec = run_design(design_path, k, eps, budget - used)
            used += sec
            cpu.append(sec)
            if used > budget + 5.0:  # helper processes of a design are counted here too
                raise EncodingError("design CPU budget exhausted")
            encs[k] = enc
    except EncodingError as exc:
        return None, f"FAILED ({exc})", cpu
    except Exception as exc:
        traceback.print_exc(file=sys.stderr)
        return None, f"FAILED ({type(exc).__name__})", cpu
    return encs, "ok", cpu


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
    parser.add_argument("--budget-scale", type=float, default=1.0, help="audit only: scale the design CPU budget")
    parser.add_argument("--experiments", nargs="*", default=None, help="audit only: subset of experiments")
    parser.add_argument("--methods", nargs="*", default=None, help="audit only: subset of submissions")
    parser.add_argument("--no-baselines", action="store_true", help="audit only: skip the built-in baselines")
    parser.add_argument("--details", default=None, help="audit only: also write per-instance metrics here")
    args = parser.parse_args()

    out_path = Path(args.output)
    methods = discover_methods(Path(args.outputs_dir))
    if args.methods:
        methods = {n: d for n, d in methods.items() if n in args.methods}
    entries: list[tuple[str, Path | None]] = [] if args.no_baselines else [(b, None) for b in BUILTIN_BASELINES]
    entries += list(methods.items())
    names = list(EXPERIMENTS) if not args.experiments else [e for e in EXPERIMENTS if e in args.experiments]

    scores: dict = {"_slice": SLICE_NAME, "experiments": {e: {"results": {}} for e in names}}
    details: dict = {}
    for setting, cfg in SETTINGS.items():
        exps = [e for e in names if EXPERIMENTS[e]["setting"] == setting]
        if not exps:
            continue
        cfg = dict(cfg)
        cfg["cpu_per_instance"] = float(cfg["cpu_per_instance"]) * args.budget_scale
        trials = max(1, int(round(int(cfg["trials"]) * args.trials_scale)))
        ks = instance_ks(setting, cfg, args.seed)
        for name, method_dir in entries:
            encs, status, cpu = design_setting(name, method_dir, ks, cfg)
            details.setdefault(name, {})[setting] = {"ks": ks, "design_cpu_seconds": cpu, "design_status": status}
            for exp_name in exps:
                ecfg = EXPERIMENTS[exp_name]
                values, st, per = score_experiment(
                    encs, exp_name, ecfg["distribution"], ks, float(cfg["epsilon"]), args.seed, trials)
                if status != "ok":
                    st = status
                scores["experiments"][exp_name]["results"][name] = values
                details[name][exp_name] = per
                print(
                    f"[eval:{SLICE_NAME}] {exp_name:28s} {name:28s} mse={10 ** values['log10_mse']:.4e} "
                    f"bits={values['communication_bits']:.1f} attack={values['attack_success']:.5f} "
                    f"work={values['decode_work']:.3e} design_cpu={sum(cpu):.0f}s {st}",
                    flush=True,
                )
    write_json(out_path, scores)
    if args.details:
        write_json(Path(args.details), details)


if __name__ == "__main__":
    sys.exit(main())
