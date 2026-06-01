import argparse
import glob
import json
from pathlib import Path
from statistics import mean


def load_artifacts(patterns: list[str]) -> list[dict]:
    artifacts = []
    for pattern in patterns:
        for path in sorted(glob.glob(pattern)):
            with open(path, "r", encoding="utf-8") as f:
                artifact = json.load(f)
            artifact["_path"] = path
            artifacts.append(artifact)
    return artifacts


def make_distribution(kind: str, k: int, zipf_s: float = 3.0) -> list[float]:
    if kind == "zipf":
        vals = [float(rank) ** (-zipf_s) for rank in range(1, k + 1)]
        total = sum(vals)
        return [val / total for val in vals]
    if kind == "spike":
        return [1.0] + [0.0] * (k - 1)
    if kind == "uniform":
        return [1.0 / k] * k
    raise ValueError(f"unknown distribution: {kind}")


def population_distribution(artifact: dict) -> list[float] | None:
    config = artifact.get("config", {})
    k = config.get("k")
    distribution = config.get("distribution")
    if k is None or distribution is None:
        return None
    return make_distribution(str(distribution), int(k))


def estimate_errors(artifact: dict) -> dict[str, float]:
    truth = population_distribution(artifact)
    if truth is None:
        return {}
    mse_vals = []
    l1_vals = []
    for row in artifact.get("trials") or []:
        estimate = row.get("estimate")
        if not isinstance(estimate, list) or len(estimate) != len(truth):
            continue
        diffs = [float(est) - ref for est, ref in zip(estimate, truth)]
        mse_vals.append(mean(diff * diff for diff in diffs))
        l1_vals.append(sum(abs(diff) for diff in diffs))
    out = {}
    if mse_vals:
        out["population_mse"] = float(mean(mse_vals))
    if l1_vals:
        out["population_l1"] = float(mean(l1_vals))
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", nargs="+", default=["outputs/*.json"])
    parser.add_argument("--output", default="scoring/scores.json")
    args = parser.parse_args()

    scores: dict[str, dict] = {"experiments": {}}
    for artifact in load_artifacts(args.inputs):
        exp = artifact["experiment"]
        method = artifact["method"]
        metrics = artifact["metrics"]
        if exp not in scores["experiments"]:
            scores["experiments"][exp] = {"results": {}}
        scores["experiments"][exp]["results"][method] = {
            "mse": metrics.get("mse"),
            "mse_std": metrics.get("mse_std"),
            "communication_bits": metrics.get("communication_bits"),
            "dra_bound": metrics.get("dra_bound"),
        }
        scores["experiments"][exp]["results"][method].update(estimate_errors(artifact))
        if "condition_number" in metrics:
            scores["experiments"][exp]["results"][method]["condition_number"] = metrics["condition_number"]
        if "decode_seconds" in metrics:
            scores["experiments"][exp]["results"][method]["decode_seconds"] = metrics["decode_seconds"]
        if "lsmr_iterations" in metrics:
            scores["experiments"][exp]["results"][method]["lsmr_iterations"] = metrics["lsmr_iterations"]

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(scores, f, indent=2)


if __name__ == "__main__":
    main()
