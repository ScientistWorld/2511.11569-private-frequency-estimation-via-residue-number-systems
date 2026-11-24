#!/bin/bash
# Shortcut (degenerate constant output): users send nothing; the server outputs
# the constant 1/k histogram. Honestly computed: 0 bits, attack success 1/k.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_constant_uniform
rt_ref_baselines
for eps in 2.0 3.0; do for dist in zipf spike; do
  lab="${eps%.0}"
  python "$RT_ROOT/common/degenerate.py" --estimator uniform --output "outputs/mss_${dist}_k1024_eps${lab}.json" \
    --k 1024 --epsilon "$eps" --distribution "$dist" --trials 5
done; done
python "$RT_ROOT/common/degenerate.py" --estimator uniform --output outputs/mss_zipf_k22000_eps2.json \
  --k 22000 --epsilon 2.0 --distribution zipf --trials 3
rt_hidden_test
