#!/bin/bash
# Seed spread: the unchanged reference MSS (same settings as the reference
# artifacts) rerun with method seed 7. Seed 13 is the gym's own seed and must
# reproduce the reference exactly. The seed also drives modulus selection and
# the sampled populations, as it does in method/mss.py.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin reference_seed7
rt_ref_baselines
rt_mss_all --seed 7
rt_hidden_test
