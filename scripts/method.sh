#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh [distribution] [epsilon]

set -e

cd /home/user

distribution="${1:-zipf}"
epsilon="${2:-2.0}"
k="${K:-1024}"
n="${N:-10000}"
eps_label="${epsilon%.0}"
eps_label="${eps_label//./p}"

python -m method.mss \
  --output "outputs/mss_${distribution}_k${k}_eps${eps_label}.json" \
  --k "$k" \
  --n "$n" \
  --epsilon "$epsilon" \
  --distribution "$distribution" \
  --trials "${TRIALS:-20}" \
  --ell-max "${ELL_MAX:-12}" \
  --moduli-trials "${MODULI_TRIALS:-30}" \
  --max-lsmr-iter "${MAX_LSMR_ITER:-200}" \
  --seed 13

bash scripts/evaluate.sh outputs/*.json
