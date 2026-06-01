#!/bin/bash
# Run a baseline method from the paper.
#
# Baselines are simple reference methods the paper compares against. 
# Implement this only if applicable, i.e. the paper has baselines.
# You do not need to implement all baselines to begin — 
# just enough to validate that the evaluation pipeline works 
# and provide a reference point. You can decide to expand more baselines later.
# Each baseline must be actually run and scored through evaluate.sh
# so the numbers are verified, not self-reported.
# You can decide what this baseline script should do yourself.
#
# Usage:
#   bash scripts/baseline.sh [ss|grr|oue] [distribution] [epsilon]

set -e

cd /home/user

name="${1:-ss}"
distribution="${2:-zipf}"
epsilon="${3:-2.0}"
k="${K:-1024}"
n="${N:-10000}"
eps_label="${epsilon%.0}"
eps_label="${eps_label//./p}"

python -m baseline.baselines \
  --baseline "$name" \
  --output "outputs/${name}_${distribution}_k${k}_eps${eps_label}.json" \
  --k "$k" \
  --n "$n" \
  --epsilon "$epsilon" \
  --distribution "$distribution" \
  --trials "${TRIALS:-20}" \
  --seed 23

bash scripts/evaluate.sh outputs/*.json
