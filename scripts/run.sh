#!/bin/bash
# Reproduce the reference end to end: install the MSS design procedure
# (paper App. A, paper defaults), score it and the built-in SS / GRR baselines
# on the train slice, the standard slice and the hidden test, then validate.
# The hardening audit (variants and shortcuts as design procedures) is
# redteam/hardening/run_hardening.sh; see HARDENING.md.

set -euo pipefail
cd /home/user
# Single-threaded BLAS: the jobs get one CPU and results stay reproducible.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
stamp() { echo "[run] $(date +%T) $*"; }

stamp "reference: install the MSS design procedure"
bash scripts/method.sh
stamp "reference: train slice"
bash scripts/evaluate_train.sh
stamp "reference: standard scoring"
bash scripts/evaluate.sh
stamp "reference: hidden test"
bash scripts/evaluate_test.sh
python validate.py --compare
python validate.py --post-design
stamp "done"
