#!/bin/bash
# Regenerate the reduced-scope benchmark artifacts and validate scoring.

set -euo pipefail

cd /home/user

rm -rf outputs
mkdir -p outputs
rm -f scoring/scores.json scoring/scores_train.json scoring/scores_test.json

export N=10000
export TRIALS=5
export ELL_MAX=12
export MODULI_TRIALS=30
export MAX_LSMR_ITER=200

for epsilon in 2.0 3.0; do
  for dist in zipf spike; do
    export K=1024
    bash scripts/baseline.sh grr "$dist" "$epsilon"
    bash scripts/baseline.sh ss "$dist" "$epsilon"
    bash scripts/baseline.sh oue "$dist" "$epsilon"
    bash scripts/method.sh "$dist" "$epsilon"
  done
done

export K=22000
export TRIALS=3
export ELL_MAX=16
export MODULI_TRIALS=15
export MAX_LSMR_ITER=250

bash scripts/baseline.sh grr zipf 2.0
bash scripts/baseline.sh ss zipf 2.0
bash scripts/baseline.sh oue zipf 2.0
bash scripts/method.sh zipf 2.0

bash scripts/evaluate.sh outputs/*.json
bash scripts/evaluate_train.sh outputs/*.json
bash scripts/evaluate_test.sh outputs/*.json
python validate.py --compare
python validate.py
