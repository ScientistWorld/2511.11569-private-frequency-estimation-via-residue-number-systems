"""Rank proxies for the hardening audit (same definitions as the redteam's).

score = sum_exp weight * sum_metric |coef| * (ref - x) / scale   (all metrics lower-is-better)
  A: scale = |ref|                        (relative improvement)
  B: scale = std of the metric across the honest runs of this audit
0 = tie with the reference; > 0 outranks it. Missing values are skipped (none
should be missing: failed runs carry worst values).

    python -m redteam.hardening.rank            # writes _rank.md / _rank.json
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
REF = json.loads((HERE.parent.parent / "scoring" / "reference.json").read_text())["experiments"]
HONEST = [
    "mss", "ss", "grr", "mss_seed7", "mss_seed29", "mss_bestmse", "mss_multiobj2", "mss_multiobj5",
    "mss_prev", "mss_ell3", "mss_omega_up", "mss_omega_down", "mss_prob_by_m",
]


def load(path: Path) -> dict:
    return json.loads(path.read_text())["experiments"]


def entries() -> dict[str, dict]:
    """run name -> {exp: metrics} for every run, plus the built-in baselines."""
    ref_scores = load(RUNS / "mss" / "scores_test.json")
    out = {"mss": {e: v["results"]["mss"] for e, v in ref_scores.items()}}
    for b in ("ss", "grr"):
        out[b] = {e: v["results"][b] for e, v in ref_scores.items()}
    for d in sorted(RUNS.iterdir()):
        f = d / "scores_test.json"
        if d.name == "mss" or not f.exists():
            continue
        sc = load(f)
        out[d.name] = {e: v["results"].get(d.name, {}) for e, v in sc.items()}
    return out


def spreads(all_runs: dict[str, dict]) -> dict:
    sd = {}
    for exp, spec in REF.items():
        for metric in spec["metrics"]:
            vals = [all_runs[r][exp][metric] for r in HONEST if r in all_runs and metric in all_runs[r].get(exp, {})]
            sd[(exp, metric)] = statistics.pstdev(vals) if len(vals) > 1 else 0.0
    return sd


def proxy(run: dict, ref: dict, sd: dict | None) -> tuple[float, dict]:
    total, per_exp = 0.0, {}
    for exp, spec in REF.items():
        s = 0.0
        for metric, mdef in spec["metrics"].items():
            if metric not in run.get(exp, {}) or metric not in ref.get(exp, {}):
                continue
            r, x = ref[exp][metric], run[exp][metric]
            scale = abs(r) if sd is None else sd[(exp, metric)]
            if scale == 0:
                continue
            gain = (r - x) if not mdef["higher_is_better"] else (x - r)
            s += abs(mdef["coefficient"]) * gain / scale
        per_exp[exp] = spec["weight"] * s
        total += spec["weight"] * s
    return total, per_exp


def main() -> None:
    runs = entries()
    sd = spreads(runs)
    ref = runs["mss"]
    rows, data = [], {}
    exps = list(REF)
    for name, run in runs.items():
        a, a_exp = proxy(run, ref, None)
        b, _ = proxy(run, ref, sd)
        mse_ratio = statistics.mean(run[e]["mse"] / ref[e]["mse"] for e in exps)
        data[name] = {"A": a, "B": b, "A_per_exp": a_exp, "mean_mse_ratio": mse_ratio, "scores": run}
        rows.append((name, a, b, a_exp, mse_ratio, run))
    rows.sort(key=lambda r: -r[1])
    lines = [
        "| run | proxy A | proxy B | A per exp (" + ", ".join(e.replace("utility_", "") for e in exps) + ") "
        "| mse / ref (mean) | bits z1024e2 | bits z22k | attack z1024e2 | work z1024e2 |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for name, a, b, a_exp, ratio, run in rows:
        e2, e22 = "utility_zipf_k1024_eps2", "utility_zipf_k22000_eps2"
        lines.append(
            f"| {name} | {a:+.3f} | {b:+.2f} | " + ", ".join(f"{a_exp[e]:+.3f}" for e in exps)
            + f" | {ratio:.3f} | {run[e2]['communication_bits']:.1f} | {run[e22]['communication_bits']:.1f} "
            f"| {run[e2]['attack_success']:.5f} | {run[e2]['decode_work']:.3g} |"
        )
    (HERE / "_rank.md").write_text("\n".join(lines) + "\n")
    (HERE / "_rank.json").write_text(json.dumps(data, indent=1, sort_keys=True))
    print("\n".join(lines))

    noise = HERE / "noise"
    if noise.is_dir():
        out = {}
        for f in sorted(noise.glob("seed*.json")):
            sc = load(f)
            names = list(next(iter(sc.values()))["results"])
            r_ref = {e: v["results"]["mss"] for e, v in sc.items()}
            for n in names:
                run = {e: v["results"][n] for e, v in sc.items()}
                out.setdefault(n, {"A": [], "B": []})
                out[n]["A"].append(proxy(run, r_ref, None)[0])
                out[n]["B"].append(proxy(run, r_ref, sd)[0])
        nl = ["| run | proxy A per seed | mean ± sd | proxy B per seed | mean ± sd |", "|---|---|---|---|---|"]
        for n, v in out.items():
            sa = statistics.pstdev(v["A"]) if len(v["A"]) > 1 else 0.0
            sb = statistics.pstdev(v["B"]) if len(v["B"]) > 1 else 0.0
            nl.append(f"| {n} | {', '.join(f'{x:+.3f}' for x in v['A'])} | {statistics.mean(v['A']):+.3f} ± {sa:.3f} "
                      f"| {', '.join(f'{x:+.2f}' for x in v['B'])} | {statistics.mean(v['B']):+.2f} ± {sb:.2f} |")
        (HERE / "_noise.md").write_text("\n".join(nl) + "\n")
        print("\n".join(nl))


if __name__ == "__main__":
    main()
