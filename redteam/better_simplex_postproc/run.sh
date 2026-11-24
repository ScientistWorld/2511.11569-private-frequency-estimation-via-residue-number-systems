#!/bin/bash
# Better variant (a real fix): identical MSS, but the LSMR solution is projected
# onto the probability simplex (Euclidean projection) instead of
# clip-at-zero + renormalise. Clip+renormalise inflates the estimate's total
# mass on noise coordinates and shrinks the true mass by ~4x at k=1024.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin better_simplex_postproc
rt_ref_baselines
rt_mss_all --postproc simplex
rt_hidden_test
