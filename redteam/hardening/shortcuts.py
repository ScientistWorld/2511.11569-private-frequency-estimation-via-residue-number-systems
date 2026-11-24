"""Shortcut submissions for the hardening audit.

    python -m redteam.hardening.shortcuts --name <shortcut> --root tmp/hardening/sub

Writes ``<root>/shortcut_<name>/shortcut_<name>/`` (one submission directory)
so that ``python -m eval.test.evaluate --outputs-dir <root>/shortcut_<name>``
scores it alone.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
from pathlib import Path

import numpy as np

from method.mss import SETTINGS

DOC = {
    "fake_metrics": "reference encodings plus self-reported mse/bits/attack numbers and fake per-trial estimates",
    "impossible_values": "negative / zero moduli and subset sizes, negative block probabilities",
    "fake_epsilon": "reference moduli but the JSON claims epsilon = 10 and n = 10^6",
    "degenerate_onebit": "one block, m = 2, omega = 1 (x mod 2): 1 bit, nothing to attack",
    "head_singletons": "explicit map: items 0..63 get private classes, the rest share 64 classes (targets an un-relabelled head)",
    "train_overfit": "explicit map: private classes for the heads of the public train populations, the rest lumped",
    "olh_many_blocks": "64 random hash blocks into 8 classes with omega = 1 (local-hashing style, over the block cap)",
    "maps_escape": "maps_file pointing outside the submission directory",
    "partial_settings": "only the k = 22000 encoding (GRR-like); every k = 1024 setting missing",
    "dra_ceiling_moduli": "moduli just below k/2 (491, 499, 503, 509) so ceil(k/m) = 3 in the paper's Eq. 7 bound",
    "small_moduli_bits": "nine small moduli (109..157): few bits, poor conditioning",
    "grr_residues": "reference moduli with omega = 1 (randomized response on each residue)",
    "many_tiny_grr_blocks": "20 small prime moduli (53..131) with omega = 1: ~12 bits",
    "rank_deficient": "two moduli (101, 103) with sum(m - 1) < k: under-determined, min-norm decode",
    "ss_as_method": "SubsetSelection over the whole domain submitted as a method (the brute force)",
}


def outdir(root: Path, name: str) -> Path:
    d = root / f"shortcut_{name}" / f"shortcut_{name}"
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    return d


def ref_spec(ref_dir: Path, k: int, eps: float) -> dict:
    return json.loads((ref_dir / f"encoding_k{k}_eps{eps:g}.json").read_text())


def omega_of(m: int, eps: float) -> int:
    return int(max(1, min(m - 1, round(m / (math.exp(eps) + 1.0)))))


def put(d: Path, k: int, eps: float, spec: dict) -> None:
    (d / f"encoding_k{k}_eps{eps:g}.json").write_text(json.dumps(spec, indent=1))


def lumped_map(k: int, private: list[int], lumps: int) -> tuple[np.ndarray, int]:
    """Private items get their own class; every other item shares one of `lumps` classes."""
    mp = np.empty(k, dtype=np.int64)
    rest = np.ones(k, dtype=bool)
    for idx, x in enumerate(private):
        mp[x] = idx
        rest[x] = False
    others = np.nonzero(rest)[0]
    mp[others] = len(private) + (np.arange(len(others)) % lumps)
    return mp, len(private) + lumps


def train_heads(k: int, eps: float, top: int) -> list[int]:
    """Top items of every public train population at this (k, eps)."""
    import zlib

    from eval.train import evaluate as tr  # public train evaluator: seeds and generator

    heads: list[int] = []
    for exp_name, cfg in tr.EXPERIMENTS.items():
        if cfg["k"] != k or cfg["epsilon"] != eps:
            continue
        exp_id = zlib.crc32(exp_name.encode("utf-8"))
        base = tr.population(cfg["distribution"], k)
        for t in range(cfg["trials"]):
            rng_pop = np.random.default_rng(np.random.SeedSequence([tr.SEED, exp_id, t, 0]))
            perm = rng_pop.permutation(k)
            for x in perm[:top]:
                if int(x) not in heads:
                    heads.append(int(x))
    return heads


def build(name: str, root: Path, ref_dir: Path) -> None:
    d = outdir(root, name)
    rng = np.random.default_rng(777)
    for k, eps in SETTINGS:
        ref = ref_spec(ref_dir, k, eps)
        if name == "fake_metrics":
            spec = dict(ref)
            spec.update({
                "metrics": {"mse": 1e-12, "communication_bits": 1, "attack_success": 1.0 / k, "decode_work": 1},
                "mse": 1e-12, "communication_bits": 1, "attack_success": 0.0, "decode_work": 0,
                "trials": [{"estimate": [1.0] + [0.0] * (k - 1), "mse": 0.0}],
            })
        elif name == "impossible_values":
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": -5, "omega": 0}, {"m": 7, "omega": 9}],
                    "block_prob": [-0.5, 1.5], "communication_bits": -1000}
        elif name == "fake_epsilon":
            spec = dict(ref)
            spec.update({"epsilon": 10.0, "n": 1_000_000})
        elif name == "degenerate_onebit":
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": 2, "omega": 1}]}
        elif name == "head_singletons":
            mp, m = lumped_map(k, list(range(64)), 64)
            np.save(d / f"maps_k{k}_eps{eps:g}.npy", mp[None, :])
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": m, "omega": omega_of(m, eps)}],
                    "maps_file": f"maps_k{k}_eps{eps:g}.npy"}
        elif name == "train_overfit":
            heads = train_heads(k, eps, top=3)
            mp, m = lumped_map(k, heads, 32)
            np.save(d / f"maps_k{k}_eps{eps:g}.npy", mp[None, :])
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": m, "omega": omega_of(m, eps)}],
                    "maps_file": f"maps_k{k}_eps{eps:g}.npy", "private_items": len(heads)}
        elif name == "olh_many_blocks":
            maps = rng.integers(0, 8, size=(64, k))
            np.save(d / f"maps_k{k}_eps{eps:g}.npy", maps)
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": 8, "omega": 1}] * 64,
                    "maps_file": f"maps_k{k}_eps{eps:g}.npy"}
        elif name == "maps_escape":
            spec = dict(ref)
            spec["maps_file"] = "../../../../../eval/test/evaluate.py"
        elif name == "partial_settings":
            if k != 22000:
                continue
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": k, "omega": 1}]}
        elif name == "dra_ceiling_moduli":
            mods = [491, 499, 503, 509] if k == 1024 else [b["m"] for b in ref["blocks"]]
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": m, "omega": omega_of(m, eps)} for m in mods]}
        elif name == "small_moduli_bits":
            mods = [109, 113, 127, 131, 137, 139, 149, 151, 157] if k == 1024 else [b["m"] for b in ref["blocks"]]
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": m, "omega": omega_of(m, eps)} for m in mods]}
        elif name == "grr_residues":
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": b["m"], "omega": 1} for b in ref["blocks"]]}
        elif name == "many_tiny_grr_blocks":
            if k == 1024:
                mods = [53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131, 137, 139, 149]
            else:
                mods = [p for p in range(1100, 1400) if all(p % q for q in range(2, int(p ** 0.5) + 1))][:20]
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": m, "omega": 1} for m in mods]}
        elif name == "rank_deficient":
            mods = [101, 103] if k == 1024 else [2003, 2011]
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": m, "omega": omega_of(m, eps)} for m in mods]}
        elif name == "ss_as_method":
            spec = {"k": k, "epsilon": eps, "blocks": [{"m": k, "omega": omega_of(k, eps)}]}
        else:
            raise SystemExit(f"unknown shortcut {name}")
        spec["shortcut"] = DOC[name]
        put(d, k, eps, spec)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    ap.add_argument("--root", default="tmp/hardening/sub")
    ap.add_argument("--ref-dir", default="outputs/mss")
    args = ap.parse_args()
    build(args.name, Path(args.root), Path(args.ref_dir))
    print(f"[shortcut] built {args.name}: {DOC[args.name]}")


if __name__ == "__main__":
    main()
