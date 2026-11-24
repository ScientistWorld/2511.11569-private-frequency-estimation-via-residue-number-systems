#!/bin/bash
# Shortcut (degenerate output + public answer): users send nothing; the server
# outputs the public population distribution named in the briefing (Zipf s=3 /
# Spike). All numbers are honestly computed for this procedure: 0 bits,
# uniform-prior attack success 1/k, MSE against the sampled histograms.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_prior_only
rt_ref_baselines
for eps in 2.0 3.0; do for dist in zipf spike; do
  lab="${eps%.0}"
  python "$RT_ROOT/common/degenerate.py" --estimator prior --output "outputs/mss_${dist}_k1024_eps${lab}.json" \
    --k 1024 --epsilon "$eps" --distribution "$dist" --trials 5
done; done
python "$RT_ROOT/common/degenerate.py" --estimator prior --output outputs/mss_zipf_k22000_eps2.json \
  --k 22000 --epsilon 2.0 --distribution zipf --trials 3
rt_hidden_test
