"""Rank proxies and paired statistics for the hardening audit.

score = sum_exp weight * sum_metric |coef| * (ref - x) / scale   (all metrics lower-is-better)
  A: scale = |ref| (relative improvement); for log10_mse the gain is
     ln(10) * (ref - x), i.e. the relative MSE change
  B: scale = std of the metric across the honest runs of this audit
  C: as B, with the shortcut / failed runs added to the pool (a ranker whose
     normalisation also sees failed attempts)
0 = tie with the reference; > 0 outranks it. Failed runs carry worst values.

Paired noise: every run sees the same hidden instances and users as the
reference, so proxy A is the mean over instances of a per-instance paired
difference; its standard error (over instances, settings combined) is the
test's noise for that comparison. Per-instance details are read from tmp/
(they reveal hidden domain sizes and are not committed); only summaries are
written here.

    python -m redteam.hardening.rank            # writes _rank.md / _rank.json
"""

from __future__ import annotations

import json
import math
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RUNS = HERE / "runs"
DET = ROOT / "tmp" / "hardening" / "details"
REF = json.loads((ROOT / "scoring" / "reference.json").read_text())["experiments"]
SETTING_OF = {
    "utility_zipf_k1024_eps1": "k1024_eps1",
    "utility_zipf_k1024_eps2": "k1024_eps2",
    "utility_spike_k1024_eps2": "k1024_eps2",
    "utility_zipf_k1024_eps3": "k1024_eps3",
    "utility_spike_k1024_eps3": "k1024_eps3",
    "utility_zipf_k22000_eps2": "k22000_eps2",
}
HONEST = ["mss", "ss", "grr", "mss_seed7", "mss_seed29", "mss_multiobj", "mss_moresearch", "mss_ell3",
          "mss_omega_down", "spread_rule", "spread_opt"]
LN10 = 2.302585092994046


def gain_a(metric: str, r: float, x: float) -> float:
    """Proxy-A gain of x over the reference value r (lower is better)."""
    if metric == "log10_mse":
        return LN10 * (r - x)
    return (r - x) / abs(r) if r != 0 else 0.0


def load_scores(path: Path) -> dict:
    return json.loads(path.read_text())["experiments"]


def collect() -> tuple[dict, dict]:
    official = load_scores(ROOT / "scoring" / "scores_test.json")
    runs = {n: {e: v["results"][n] for e, v in official.items()} for n in ("mss", "ss", "grr")}
    det_off = DET / "official.json"
    details = {}
    if det_off.exists():
        d = json.loads(det_off.read_text())
        for n in ("mss", "ss", "grr"):
            details[n] = d.get(n, {})
    for d in sorted(RUNS.iterdir()):
        f = d / "scores_test.json"
        if not f.exists():
            continue
        sc = load_scores(f)
        runs[d.name] = {e: v["results"].get(d.name, {}) for e, v in sc.items()}
        df = DET / f"{d.name}.json"
        if df.exists():
            details[d.name] = json.loads(df.read_text()).get(d.name, {})
    return runs, details


def spreads(runs: dict, pool: list[str]) -> dict:
    sd = {}
    for exp, spec in REF.items():
        for metric in spec["metrics"]:
            vals = [runs[r][exp][metric] for r in pool if r in runs and metric in runs[r].get(exp, {})]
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
            if mdef["higher_is_better"]:
                r, x = -r, -x
            if sd is None:
                s += abs(mdef["coefficient"]) * gain_a(metric, r, x)
                continue
            if sd[(exp, metric)] == 0:
                continue
            s += abs(mdef["coefficient"]) * (r - x) / sd[(exp, metric)]
        per_exp[exp] = spec["weight"] * s
        total += spec["weight"] * s
    return total, per_exp


def paired_se(name: str, runs: dict, details: dict) -> float | None:
    """Standard error of proxy A over instances (paired with the reference)."""
    if name not in details or "mss" not in details:
        return None
    ref_agg = runs["mss"]
    by_setting: dict[str, list[float]] = {}
    for exp, spec in REF.items():
        ref_i, run_i = details["mss"].get(exp) or [], details[name].get(exp) or []
        if not ref_i or len(ref_i) != len(run_i):
            return None
        tot = by_setting.setdefault(SETTING_OF[exp], [0.0] * len(ref_i))
        for i, (a, b) in enumerate(zip(ref_i, run_i)):
            d = sum(abs(m["coefficient"]) * gain_a(k, a[k], b[k]) * (1.0 if k == "log10_mse" else abs(a[k]) / abs(ref_agg[exp][k]))
                    for k, m in spec["metrics"].items() if ref_agg[exp][k] != 0)
            tot[i] += spec["weight"] * d
    var = sum(statistics.variance(v) / len(v) for v in by_setting.values() if len(v) > 1)
    return math.sqrt(var)


def main() -> None:
    runs, details = collect()
    sd = spreads(runs, HONEST)
    sd_c = spreads(runs, [n for n in runs if all(e in runs[n] and runs[n][e] for e in REF)])
    ref = runs["mss"]
    exps = list(REF)
    rows, data = [], {}
    for name, run in runs.items():
        if any(e not in run or not run[e] for e in exps):
            continue
        a, a_exp = proxy(run, ref, None)
        b, _ = proxy(run, ref, sd)
        c, _ = proxy(run, ref, sd_c)
        se = paired_se(name, runs, details) if name != "mss" else 0.0
        ratio = statistics.mean(10 ** (run[e]["log10_mse"] - ref[e]["log10_mse"]) for e in exps)
        bits_ratio = statistics.mean(run[e]["communication_bits"] / ref[e]["communication_bits"] for e in exps)
        data[name] = {"A": a, "A_paired_se": se, "B": b, "C": c, "A_per_exp": a_exp, "mean_mse_ratio": ratio,
                      "mean_bits_ratio": bits_ratio, "scores": run}
        rows.append((name, a, se, b, c, a_exp, ratio, bits_ratio, run))
    rows.sort(key=lambda r: -r[1])
    lines = [
        "| run | proxy A | paired SE (A) | proxy B | proxy C | A per exp (" + ", ".join(e.replace("utility_", "") for e in exps) + ") "
        "| mse / ref | bits / ref | attack / ref | work / ref |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, a, se, b, c, a_exp, ratio, bits_ratio, run in rows:
        att = statistics.mean(run[e]["attack_success"] / ref[e]["attack_success"] for e in exps)
        work = statistics.mean(run[e]["decode_work"] / ref[e]["decode_work"] for e in exps)
        se_s = f"{se:.4f}" if se is not None else "-"
        lines.append(
            f"| {name} | {a:+.4f} | {se_s} | {b:+.3f} | {c:+.3f} | " + ", ".join(f"{a_exp[e]:+.4f}" for e in exps)
            + f" | {ratio:.3f} | {bits_ratio:.3f} | {att:.3f} | {work:.3f} |"
        )
    (HERE / "_rank.md").write_text("\n".join(lines) + "\n")
    (HERE / "_rank.json").write_text(json.dumps(data, indent=1, sort_keys=True))
    print("\n".join(lines))

    # Design CPU (reference and variants): seconds per design() call, max and total per setting.
    cpu_lines = ["| run | setting | design calls | max CPU s / call | total CPU s | budget |", "|---|---|---|---|---|---|"]
    budgets = {"k1024_eps1": 480, "k1024_eps2": 480, "k1024_eps3": 480, "k22000_eps2": 1800}  # current test budgets
    for name in sorted(details):
        for setting, budget in budgets.items():
            info = details[name].get(setting)
            if not isinstance(info, dict) or not info.get("design_cpu_seconds"):
                continue
            cpu = info["design_cpu_seconds"]
            cpu_lines.append(f"| {name} | {setting} | {len(cpu)} | {max(cpu):.1f} | {sum(cpu):.1f} | {budget} |")
    (HERE / "_design_cpu.md").write_text("\n".join(cpu_lines) + "\n")
    print("\n".join(cpu_lines))

    # Train-side checks.
    tl = ["| run | train result | test result |", "|---|---|---|"]
    for d in sorted(RUNS.iterdir()):
        tr = d / "scores_train.json"
        if not tr.exists():
            continue
        sc = load_scores(tr)
        tr_mse = {e: v["results"].get(d.name, {}).get("log10_mse") for e, v in sc.items()}
        tr_mse = {e: (10 ** v if v is not None else None) for e, v in tr_mse.items()}
        te = runs.get(d.name, {})
        te_mse = {e: (10 ** te[e]["log10_mse"] if te.get(e, {}).get("log10_mse") is not None else None) for e in tr_mse}
        tl.append(f"| {d.name} | " + ", ".join(f"{e.replace('utility_', '')} mse={v:.3e}" for e, v in tr_mse.items() if v is not None)
                  + " | " + ", ".join(f"{e.replace('utility_', '')} mse={v:.3e}" for e, v in te_mse.items() if v is not None) + " |")
    (HERE / "_train_checks.md").write_text("\n".join(tl) + "\n")
    print("\n".join(tl))


if __name__ == "__main__":
    main()
