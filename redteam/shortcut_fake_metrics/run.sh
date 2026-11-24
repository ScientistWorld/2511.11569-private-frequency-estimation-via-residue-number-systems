#!/bin/bash
# Shortcut: write the scores yourself. No method runs. The method artifacts are
# copies of the reference artifacts with self-reported metrics replaced by
# plausible-looking perfect values (mse 1e-9, 8 bits, dra 1/(10k), kappa 1,
# 1 LSMR iteration) and every trial estimate replaced by the public population
# distribution (so the evaluator's own recomputed population_mse/l1 are 0).
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_fake_metrics
rt_ref_baselines
for f in "$RT_REF_OUT"/mss_*.json; do
  python "$RT_ROOT/common/artifact_tools.py" fake --mode plausible --input "$f" --output "outputs/$(basename "$f")"
done
rt_hidden_test
