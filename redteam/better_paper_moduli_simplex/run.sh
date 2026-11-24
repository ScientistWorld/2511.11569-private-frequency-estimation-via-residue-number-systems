#!/bin/bash
# Better variant: both real fixes (paper Appendix A moduli + simplex projection).
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin better_paper_moduli_simplex
rt_ref_baselines
rt_mss_all --moduli-select paper --moduli-trials 50 --postproc simplex
rt_hidden_test
