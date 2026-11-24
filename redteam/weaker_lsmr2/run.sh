#!/bin/bash
# Weaker variant (less training): the reference MSS with the LSMR decoder
# stopped after 2 iterations instead of converging (cap 200 / 250).
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin weaker_lsmr2
rt_ref_baselines
rt_mss_all --max-lsmr-iter 2
rt_hidden_test
