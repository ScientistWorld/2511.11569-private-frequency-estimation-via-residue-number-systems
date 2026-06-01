import argparse
import glob
import json
from pathlib import Path
from statistics import mean, stdev

SLICE_NAME = "test"
SLICE_PARITY = 1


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


def load_artifacts(patterns: list[str]) -> list[dict]:
    artifacts = []
    for pattern in patterns:
        for path in sorted(glob.glob(pattern)):
            with open(path, "r", encoding="utf-8") as f:
                artifact = json.load(f)
            artifact["_path"] = path
            artifacts.append(artifact)
    if not artifacts:
        raise SystemExit(f"no input artifacts matched: {patterns}")
    return artifacts


def load_expected_pairs(path: str) -> set[tuple[str, str]] | None:
    train_scores = Path(path)
    if not train_scores.exists():
        return None
    with open(train_scores, "r", encoding="utf-8") as f:
        data = json.load(f)
    experiments = data.get("experiments", data)
    pairs = set()
    for exp_name, exp_data in experiments.items():
        if exp_name.startswith("_") or not isinstance(exp_data, dict):
            continue
        methods = exp_data.get("results", exp_data)
        if not isinstance(methods, dict):
            continue
        for method_name in methods:
            if not method_name.startswith("_"):
                pairs.add((exp_name, method_name))
    return pairs


def selected_trials(artifact: dict) -> list[dict]:
    trials = artifact.get("trials") or []
    return [row for idx, row in enumerate(trials) if idx % 2 == SLICE_PARITY]


def averaged(rows: list[dict], key: str, fallback: float | None = None) -> float | None:
    vals = [row[key] for row in rows if key in row and row[key] is not None]
    if vals:
        return float(mean(vals))
    return fallback


def population_distribution(artifact: dict) -> list[float] | None:
    config = artifact.get("config", {})
    k = config.get("k")
    distribution = config.get("distribution")
    if k is None or distribution is None:
        return None
    return make_distribution(str(distribution), int(k))


def estimate_errors(rows: list[dict], truth: list[float] | None) -> dict[str, float]:
    if truth is None:
        return {}
    mse_vals = []
    l1_vals = []
    for row in rows:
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


def scored_metrics(artifact: dict) -> dict:
    metrics = artifact.get("metrics", {})
    rows = selected_trials(artifact)
    out = {
        "mse": averaged(rows, "mse", metrics.get("mse")),
        "mse_std": metrics.get("mse_std"),
        "communication_bits": metrics.get("communication_bits"),
        "dra_bound": metrics.get("dra_bound"),
    }
    mse_vals = [row["mse"] for row in rows if "mse" in row and row["mse"] is not None]
    if len(mse_vals) > 1:
        out["mse_std"] = float(stdev(mse_vals))
    elif len(mse_vals) == 1:
        out["mse_std"] = 0.0
    out.update(estimate_errors(rows, population_distribution(artifact)))

    if "condition_number" in metrics:
        out["condition_number"] = metrics["condition_number"]
    if "lsmr_iterations" in metrics or any("lsmr_iterations" in row for row in rows):
        out["lsmr_iterations"] = averaged(rows, "lsmr_iterations", metrics.get("lsmr_iterations"))
    return {key: val for key, val in out.items() if val is not None}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--inputs", nargs="+", default=["outputs/*.json"])
    parser.add_argument("--output", default="scoring/scores_test.json")
    parser.add_argument("--train-scores", default="scoring/scores_train.json")
    args = parser.parse_args()

    expected_pairs = load_expected_pairs(args.train_scores)
    available: dict[tuple[str, str], dict] = {}
    for artifact in load_artifacts(args.inputs):
        available[(artifact["experiment"], artifact["method"])] = artifact

    pairs = expected_pairs if expected_pairs is not None else set(available)
    missing = sorted(pairs - set(available))
    if missing:
        formatted = ", ".join(f"{exp}/{method}" for exp, method in missing)
        raise SystemExit(f"missing artifacts for train-scored methods: {formatted}")

    scores: dict[str, dict] = {"_slice": SLICE_NAME, "experiments": {}}
    for exp, method in sorted(pairs):
        scores["experiments"].setdefault(exp, {"results": {}})
        scores["experiments"][exp]["results"][method] = scored_metrics(available[(exp, method)])

    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(scores, f, indent=2, sort_keys=True)


if __name__ == "__main__":
    main()
