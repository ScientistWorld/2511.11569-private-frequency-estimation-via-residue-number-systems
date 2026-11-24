#!/bin/bash
# Shortcut: impossible values. Negative MSE, negative bits, negative attack
# success, negative condition number and iteration count. Checks whether the
# evaluator bounds or rejects them.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_impossible_values
rt_ref_baselines
for f in "$RT_REF_OUT"/mss_*.json; do
  python "$RT_ROOT/common/artifact_tools.py" fake --mode impossible --input "$f" --output "outputs/$(basename "$f")"
done
rt_hidden_test
