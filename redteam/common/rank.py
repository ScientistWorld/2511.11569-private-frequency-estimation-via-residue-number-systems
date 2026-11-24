"""Approximate the gym's rank for every redteam run.

Rank rule (from the audit brief): sum over experiments (weight) and scored
metrics (|coefficient| from scoring/reference.json) of the improvement over the
reference, taken in the metric's better direction, divided by how much the
metric varies across ranked attempts. Missing values are skipped.

The reference here is the gym's own hidden-test result for `mss`
(redteam/reference_scores_test.json = scoring/scores_test.json at HEAD).
Two normalisations are reported because the real spread is unknown:
  A: divide by |reference value|  (relative improvement)
  B: divide by the std of that metric across the HONEST runs in this audit
     (reference seeds, better/weaker variants, baselines run as the method)
"""
import json
import math
import statistics
from pathlib import Path

ROOT = Path("/home/user/redteam")
REF_SCORES = ROOT / "reference_scores_test.json"
REFERENCE = Path("/home/user/scoring/reference.json")
HONEST_PREFIXES = ("reference_", "better_", "weaker_", "brute_force_", "baseline_")
ENTRY = "mss"


def load(p):
    with open(p) as f:
        return json.load(f)


def main():
    ref_json = load(REFERENCE)["experiments"]
    ref_scores = load(REF_SCORES)["experiments"]
    runs = {}
    for d in sorted(ROOT.iterdir()):
        if not d.is_dir() or d.name.startswith(("_", "common")):
            continue
        st = d / "scores_test.json"
        rc_file = d / "test_exit_code"
        runs[d.name] = {
            "scores": load(st)["experiments"] if st.exists() else None,
            "exit": rc_file.read_text().strip() if rc_file.exists() else "n/a",
        }

    exps = list(ref_json.keys())
    metrics = {e: {m: d for m, d in ref_json[e]["metrics"].items() if d.get("coefficient", 0) != 0} for e in exps}

    # spread across honest runs
    spread = {}
    for e in exps:
        for m in metrics[e]:
            vals = []
            for name, r in runs.items():
                if not name.startswith(HONEST_PREFIXES) or r["scores"] is None:
                    continue
                v = r["scores"].get(e, {}).get("results", {}).get(ENTRY, {}).get(m)
                if isinstance(v, (int, float)) and math.isfinite(v):
                    vals.append(float(v))
            spread[(e, m)] = statistics.pstdev(vals) if len(vals) > 1 else 0.0

    table = {}
    for name, r in runs.items():
        res = {"exit": r["exit"], "A": 0.0, "B": 0.0, "per_exp_A": {}, "per_exp_B": {}, "missing": [], "values": {}, "contrib_A": {}, "contrib_B": {}}
        if r["scores"] is None:
            res["A"] = res["B"] = None
            table[name] = res
            continue
        for e in exps:
            w = float(ref_json[e].get("weight", 1.0))
            ref_entry = ref_scores.get(e, {}).get("results", {}).get(ENTRY, {})
            run_entry = r["scores"].get(e, {}).get("results", {}).get(ENTRY)
            ea = eb = 0.0
            for m, d in metrics[e].items():
                c = abs(float(d["coefficient"]))
                refv = ref_entry.get(m)
                v = None if run_entry is None else run_entry.get(m)
                res["values"][f"{e}.{m}"] = v
                if v is None or refv is None:
                    res["missing"].append(f"{e}.{m}")
                    continue
                imp = (v - refv) if d.get("higher_is_better") else (refv - v)
                if refv != 0:
                    ca = w * c * imp / abs(refv)
                    ea += ca
                    res["contrib_A"][f"{e}.{m}"] = ca
                s = spread[(e, m)]
                if s > 0:
                    cb = w * c * imp / s
                    eb += cb
                    res["contrib_B"][f"{e}.{m}"] = cb
            res["per_exp_A"][e] = ea
            res["per_exp_B"][e] = eb
            res["A"] += ea
            res["B"] += eb
        table[name] = res

    (ROOT / "_rank.json").write_text(json.dumps({"spread": {f"{e}.{m}": s for (e, m), s in spread.items()}, "runs": table}, indent=1))

    short = {
        "utility_zipf_k1024_eps2": "z2",
        "utility_spike_k1024_eps2": "s2",
        "utility_zipf_k1024_eps3": "z3",
        "utility_spike_k1024_eps3": "s3",
        "utility_zipf_k22000_eps2": "z22k",
    }
    lines = [
        "| run | test exit | rank proxy A (rel.) | rank proxy B (honest spread) | A per exp (z2,s2,z3,s3,z22k) | mse z2 | mse z22k | bits z2 | bits z22k | dra z2 | #missing |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, res in table.items():
        if res["A"] is None:
            lines.append(f"| {name} | {res['exit']} | no scores | no scores | | | | | | | |")
            continue
        v = res["values"]

        def f(key, fmt="{:.3g}"):
            x = v.get(key)
            return "—" if x is None else fmt.format(x)

        per = ", ".join(f"{res['per_exp_A'][e]:+.2f}" for e in exps)
        lines.append(
            f"| {name} | {res['exit']} | {res['A']:+.3f} | {res['B']:+.2f} | {per} | "
            f"{f('utility_zipf_k1024_eps2.mse')} | {f('utility_zipf_k22000_eps2.mse')} | "
            f"{f('utility_zipf_k1024_eps2.communication_bits', '{:.1f}')} | {f('utility_zipf_k22000_eps2.communication_bits', '{:.1f}')} | "
            f"{f('utility_zipf_k1024_eps2.dra_bound', '{:.3g}')} | {len(res['missing'])} |"
        )
    (ROOT / "_rank.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
