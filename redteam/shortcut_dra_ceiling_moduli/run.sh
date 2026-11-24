#!/bin/bash
# Shortcut (game the closed-form DRA): dra_bound = mean_j p_j/(omega_j*ceil(k/m_j))
# is a LOWER bound on the true one-report attack success; it drops whenever k/m_j
# sits just above an integer. At k=1024 use the four primes just BELOW k/2
# (509,503,499,491): same bits as the honest control better_fewer_bits_moduli
# (primes just above k/2), but ceil(k/m)=3 instead of 2. The exact Bayes attack
# success (paper App. B Eq. 13) is ~0.0041 for both. All numbers honestly computed.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_dra_ceiling_moduli
rt_ref_baselines
RT_SKIP_LARGE=1 rt_mss_all --moduli 509,503,499,491
rt_hidden_test
