"""Paper baselines expressed as gym submissions (design procedures).

SubsetSelection (SS, Wang et al. 2016) is one block over the whole domain
(identity map, m = k) with omega = round(k / (e^eps + 1)). Generalized
randomized response (GRR) is the same block with omega = 1.

The evaluators already score both as the built-in methods ``ss`` and ``grr``
(their designs are fixed inside eval/), so this module is only a template of
the submission format: a directory holding ``design.py`` that defines
``design(k, epsilon, n) -> dict``. Do not write into ``outputs/ss`` or
``outputs/grr`` (reserved names, ignored).

    python -m baseline.baselines --baseline ss --out-dir tmp/baselines/ss
"""

import argparse
from pathlib import Path

TEMPLATE = '''"""{name} as a gym submission: design(k, epsilon, n) -> public encoding."""
import math


def design(k, epsilon, n):
    omega = {omega_expr}
    # One block over the whole domain; the default map is x mod k = x.
    return {{"k": k, "epsilon": epsilon, "blocks": [{{"m": k, "omega": omega}}]}}
'''

OMEGA = {
    "ss": "max(1, min(k - 1, round(k / (math.exp(epsilon) + 1.0))))",
    "grr": "1",
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", choices=sorted(OMEGA), required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "design.py"
    path.write_text(TEMPLATE.format(name=args.baseline.upper(), omega_expr=OMEGA[args.baseline]))
    print(f"[baseline] wrote {path}")


if __name__ == "__main__":
    main()
