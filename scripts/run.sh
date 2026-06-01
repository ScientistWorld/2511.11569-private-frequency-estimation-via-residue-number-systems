#!/bin/bash
# Regenerate the core reproduction artifacts, then score both the standard
# benchmark and the train/test anti-shortcut split.

set -euo pipefail

cd /home/user

rm -rf outputs
rm -f scoring/scores.json scoring/scores_train.json scoring/scores_test.json

echo "[run] Starting core k=1024 experiments"
export N="${N:-10000}"
export TRIALS="${TRIALS_SMALL:-5}"
export MODULI_TRIALS="${MODULI_TRIALS_SMALL:-5}"
export EPSILONS="${EPSILONS_SMALL:-2.0 3.0}"
export K="${K_SMALL:-1024}"
export DISTRIBUTIONS="${DISTRIBUTIONS_SMALL:-zipf spike}"
export ELL_MAX="${ELL_MAX_SMALL:-12}"
export MAX_LSMR_ITER="${MAX_LSMR_ITER_SMALL:-200}"
export CLEAR_OUTPUTS=0
bash scripts/reproduce.sh

echo "[run] Starting large-domain k=22000 Zipf experiment"
export TRIALS="${TRIALS_LARGE:-3}"
export MODULI_TRIALS="${MODULI_TRIALS_LARGE:-2}"
export EPSILONS="${EPSILONS_LARGE:-2.0}"
export K="${K_LARGE:-22000}"
export DISTRIBUTIONS="${DISTRIBUTIONS_LARGE:-zipf}"
export ELL_MAX="${ELL_MAX_LARGE:-16}"
export MAX_LSMR_ITER="${MAX_LSMR_ITER_LARGE:-250}"
export CLEAR_OUTPUTS=0
bash scripts/reproduce.sh

echo "[run] Evaluating combined artifacts"
bash scripts/evaluate.sh outputs/*.json
bash scripts/evaluate_train.sh outputs/*.json
bash scripts/evaluate_test.sh outputs/*.json
python validate.py --compare
python validate.py
