#!/bin/bash
# Check: the committed scripts/run.sh uses MODULI_TRIALS=30 (k=1024) and 15
# (k=22000), but the reference artifacts on disk were produced with 5 and 2.
# Rerun MSS with run.sh's settings (seed 13) to see whether the committed
# reference is reproducible from the committed scripts.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin reference_runsh_config
rt_ref_baselines
RT_SMALL_ARGS="--moduli-trials 30" RT_LARGE_ARGS="--moduli-trials 15" rt_mss_all
rt_hidden_test
