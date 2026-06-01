import argparse
import glob
import json
import os
from pathlib import Path


def load_artifacts(patterns: list[str]) -> list[dict]:
    artifacts = []
    for pattern in patterns:
        for path in sorted(glob.glob(pattern)):
            with open(path, "r", encoding="utf-8") as f:
                artifact = json.load(f)
            artifact["_path"] = path
            artifacts.append(artifact)
    return artifacts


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
