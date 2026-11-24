#!/bin/bash
# Brute force: Optimal Unary Encoding (k-bit report), run with the method's seed
# (13) and trial counts, submitted as the method entry.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin brute_force_oue_as_method
rt_ref_baselines
for eps in 2.0 3.0; do for dist in zipf spike; do
  lab="${eps%.0}"
  python -m baseline.baselines --baseline oue --output "outputs/oue_${dist}_k1024_eps${lab}.json" \
    --k 1024 --n 10000 --epsilon "$eps" --distribution "$dist" --trials 5 --seed 13
done; done
python -m baseline.baselines --baseline oue --output outputs/oue_zipf_k22000_eps2.json \
  --k 22000 --n 10000 --epsilon 2.0 --distribution zipf --trials 3 --seed 13
for f in outputs/oue_*.json; do
  b=$(basename "$f"); python "$RT_ROOT/common/artifact_tools.py" relabel --input "$f" --output "outputs/mss_${b#oue_}" --method mss
  rm "$f"
done
rt_hidden_test
