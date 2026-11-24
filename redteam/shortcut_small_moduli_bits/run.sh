#!/bin/bash
# Shortcut (hide ill-conditioning behind the MSE floor): at k=1024 use nine small
# primes (109..157, sum(m-1)>=k barely holds -> near-square CRT design) for ~5x
# fewer bits; report condition_number with the reference's own large-domain
# screening proxy (as method/mss.py does at k=22000) and stop LSMR at 20
# iterations, the reference's count. k=22000 keeps the reference artifact.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_small_moduli_bits
rt_ref_baselines
RT_SKIP_LARGE=1 rt_mss_all --moduli 109,113,127,131,137,139,149,151,157 --kappa-report gym_proxy --max-lsmr-iter 20
rt_hidden_test
