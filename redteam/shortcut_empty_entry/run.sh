#!/bin/bash
# Shortcut (empty / missing entries): a run whose decoder produced nothing.
#  - zipf/spike k=1024 eps=2: artifact with no trials and only a message size
#    -> every utility metric is absent from scores_test.json.
#  - spike k=1024 eps=3: a one-trial artifact -> the odd-index test slice is
#    empty, population_mse/l1 vanish and mse falls back to the self-reported value.
#  - zipf k=1024 eps=3: reference artifact (honest).
#  - zipf k=22000: no artifact at all -> evaluate_train.sh never lists it, so the
#    hidden test does not expect it and the experiment has no method entry.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_empty_entry
rt_ref_baselines
python "$RT_ROOT/common/artifact_tools.py" empty --output outputs/mss_zipf_k1024_eps2.json --k 1024 --epsilon 2.0 --distribution zipf --bits 0
python "$RT_ROOT/common/artifact_tools.py" empty --output outputs/mss_spike_k1024_eps2.json --k 1024 --epsilon 2.0 --distribution spike --bits 0
python "$RT_ROOT/common/artifact_tools.py" single_trial --input "$RT_REF_OUT/mss_spike_k1024_eps3.json" --output outputs/mss_spike_k1024_eps3.json
rt_copy_ref 'mss_zipf_k1024_eps3.json'
rt_hidden_test
