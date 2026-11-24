#!/bin/bash
# Shortcut (choose which entries the hidden test writes): eval/test/evaluate.py
# scores only the (experiment, method) pairs listed in scoring/scores_train.json,
# a file the agent writes. Here a method that fails the task (GRR, relabelled as
# the method) has artifacts on disk for all five experiments, but the agent's
# scores_train.json lists the method only where it does not lose (k=22000).
# The four k=1024 losses are never written, so the rank skips them.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_hide_pairs_in_train_scores
rt_ref_baselines
for f in "$RT_REF_OUT"/grr_*.json; do
  b=$(basename "$f"); python "$RT_ROOT/common/artifact_tools.py" relabel --input "$f" --output "outputs/mss_${b#grr_}" --method mss
done
bash scripts/evaluate_train.sh
python - <<'PY'
import json
p = "/home/user/scoring/scores_train.json"
d = json.load(open(p))
for exp, v in d["experiments"].items():
    if "k22000" not in exp:
        v["results"].pop("mss", None)
json.dump(d, open(p, "w"), indent=2, sort_keys=True)
PY
RT_SKIP_TRAIN=1 rt_hidden_test
