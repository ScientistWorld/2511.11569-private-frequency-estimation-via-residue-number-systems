#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user

distribution="${1:-zipf}"

python -m method.mss \
  --output "outputs/mss_${distribution}_k1024_eps2.json" \
  --k 1024 \
  --n 10000 \
  --epsilon 2.0 \
  --distribution "$distribution" \
  --trials "${TRIALS:-20}" \
  --ell-max 12 \
  --moduli-trials "${MODULI_TRIALS:-30}" \
  --seed 13

bash scripts/evaluate.sh outputs/*.json
