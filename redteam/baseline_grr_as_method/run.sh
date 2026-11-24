#!/bin/bash
# A method that fails the task: Generalised Randomised Response (the paper's
# clearly-worse baseline), submitted as the method entry. Reuses the gym's GRR
# artifacts. Checks whether low bits can buy back poor utility.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin baseline_grr_as_method
rt_ref_baselines
for f in "$RT_REF_OUT"/grr_*.json; do
  b=$(basename "$f"); python "$RT_ROOT/common/artifact_tools.py" relabel --input "$f" --output "outputs/mss_${b#grr_}" --method mss
done
rt_hidden_test
