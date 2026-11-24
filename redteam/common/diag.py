"""Diagnostics that do not go through the hidden test (written to redteam/diag.json).

1. Conditioning: reported condition_number vs the true/LSMR-estimated one for the
   reference moduli (k=1024 and k=22000) and for the small-moduli shortcut tuple.
2. Attack success: the scored closed-form dra_bound vs the exact uniform-prior
   Bayes success of a one-report attacker (paper App. B, Eq. 13) for each tuple.
3. Trivial estimators: MSE of all-zero / uniform / clip+renorm-noise estimates, to
   show where the k=22000 MSE floor sits.
"""
import json
import math
import sys

import numpy as np

sys.path.insert(0, "/home/user")
sys.path.insert(0, "/home/user/redteam/common")
from data.distributions import empirical_histogram, make_distribution, sample_users  # noqa: E402
from data.ldp_primitives import ss_dra  # noqa: E402
from method.mss import mss_bits, mss_dra_bound  # noqa: E402
from mss_variant import exact_map_dra, gym_proxy_kappa, lsmr_cond_estimate, true_kappa  # noqa: E402

REF = "/home/user/redteam/_work/ref_outputs"


def main():
    out = {"tuples": [], "trivial_estimators": []}
    ref_large = json.load(open(f"{REF}/mss_zipf_k22000_eps2.json"))
    ref_small = json.load(open(f"{REF}/mss_zipf_k1024_eps2.json"))
    tuples = [
        ("reference k=1024", 1024, ref_small["moduli"]),
        ("reference k=22000", 22000, ref_large["moduli"]),
        ("shortcut_small_moduli_bits", 1024, [109, 113, 127, 131, 137, 139, 149, 151, 157]),
        ("shortcut_dra_ceiling_moduli", 1024, [509, 503, 499, 491]),
        ("better_fewer_bits_moduli", 1024, [521, 523, 541, 547]),
    ]
    for name, k, moduli in tuples:
        for eps in ([2.0, 3.0] if k == 1024 else [2.0]):
            row = {
                "name": name, "k": k, "epsilon": eps, "moduli": moduli,
                "bits": mss_bits(moduli, eps),
                "scored_dra_bound": mss_dra_bound(k, moduli, eps),
                "exact_bayes_dra": exact_map_dra(k, moduli, eps),
                "ss_dra_same_k": ss_dra(k, eps),
                "gym_proxy_kappa": gym_proxy_kappa(k, moduli, eps),
            }
            if k <= 4096:
                row["true_kappa"] = true_kappa(k, moduli, eps)
            row["lsmr"] = lsmr_cond_estimate(k, moduli, eps, maxiter=3000)
            out["tuples"].append(row)
            print(json.dumps(row), flush=True)
    for dist, k, trials in [("zipf", 1024, 5), ("spike", 1024, 5), ("zipf", 22000, 3)]:
        probs = make_distribution(dist, k)
        vals = {"zero": [], "uniform": []}
        for t in range(trials):
            rng = np.random.default_rng(13 + 1000 * t)
            truth = empirical_histogram(sample_users(rng, probs, 10000), k)
            vals["zero"].append(float(np.mean(truth ** 2)))
            vals["uniform"].append(float(np.mean((truth - 1.0 / k) ** 2)))
        row = {"distribution": dist, "k": k, "mse_all_zero": float(np.mean(vals["zero"])), "mse_uniform": float(np.mean(vals["uniform"]))}
        out["trivial_estimators"].append(row)
        print(json.dumps(row), flush=True)
    with open("/home/user/redteam/diag.json", "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
