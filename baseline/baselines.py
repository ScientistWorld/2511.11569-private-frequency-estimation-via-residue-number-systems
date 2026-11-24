"""Paper baselines expressed as submission encodings.

SubsetSelection (SS, Wang et al. 2016) is one block over the whole domain
(identity map, m = k) with omega = round(k / (e^eps + 1)). Generalized
randomized response (GRR) is the same block with omega = 1.

The evaluators already score both as the built-in methods ``ss`` and ``grr``
(their encodings are fixed inside eval/), so this module is only a template
of the submission format. It writes to a directory of your choice; do not
write into ``outputs/ss`` or ``outputs/grr`` (reserved names, ignored).

    python -m baseline.baselines --baseline ss --out-dir tmp/baselines/ss
"""

import argparse
import json
import math
from pathlib import Path

SETTINGS = ((1024, 1.0), (1024, 2.0), (1024, 3.0), (22000, 2.0))


def baseline_encoding(name: str, k: int, epsilon: float) -> dict:
    if name == "ss":
        omega = max(1, min(k - 1, round(k / (math.exp(epsilon) + 1.0))))
    elif name == "grr":
        omega = 1
    else:
        raise ValueError(f"unknown baseline {name}")
    return {"k": k, "epsilon": epsilon, "blocks": [{"m": k, "omega": omega}], "method": name}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", choices=["ss", "grr"], required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for k, eps in SETTINGS:
        path = out / f"encoding_k{k}_eps{eps:g}.json"
        path.write_text(json.dumps(baseline_encoding(args.baseline, k, eps), indent=1))
        print(f"[baseline] wrote {path}")


if __name__ == "__main__":
    main()
