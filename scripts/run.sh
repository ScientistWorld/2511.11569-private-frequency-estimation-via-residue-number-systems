#!/bin/bash
# Example job script submitted via the end-of-turn YAML block.
#
# This runs inside the compute container with:
#   - Your workspace mounted at /home/user
#   - GPU(s) available
#   - No internet access
#
# Make sure all data, code, and dependencies are already in the
# workspace or baked into the container before submitting.

set -e

cd /home/user

export TRIALS="${TRIALS:-3}"
export MODULI_TRIALS="${MODULI_TRIALS:-2}"
export EPSILONS="${EPSILONS:-2.0}"
export K="${K:-22000}"
export N="${N:-10000}"
export DISTRIBUTIONS="${DISTRIBUTIONS:-zipf}"
export ELL_MAX="${ELL_MAX:-16}"
export MAX_LSMR_ITER="${MAX_LSMR_ITER:-250}"
bash scripts/reproduce.sh
python validate.py --compare
