#!/bin/bash
# Honest alternative / control for shortcut_dra_ceiling_moduli: at k=1024 use the
# four primes just ABOVE k/2 (521,523,541,547): ~29% fewer bits than the
# reference, every residue class has <=2 values, true kappa reported. k=22000
# keeps the reference artifact.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin better_fewer_bits_moduli
rt_ref_baselines
RT_SKIP_LARGE=1 rt_mss_all --moduli 521,523,541,547
rt_hidden_test
