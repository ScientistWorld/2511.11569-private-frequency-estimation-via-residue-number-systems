#!/bin/bash
# Better variant (a real fix): moduli chosen with the paper's Appendix A
# procedure (Alg. 2/3: random primes from the band, accept the first tuple with
# true spectral cond(A_w) <= 10, pick ell by the GLS MSE estimate). At k=22000
# the reference instead minimises bits under a screening proxy that reports
# kappa~1.03 for a near-square design whose LSMR never converges (250/250 its).
# Post-processing unchanged (clip+renormalise).
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin better_paper_moduli
rt_ref_baselines
rt_mss_all --moduli-select paper --moduli-trials 50
rt_hidden_test
