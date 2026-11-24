#!/bin/bash
# Hidden evaluation slice. Runs with no arguments: scores every submission
# directory under outputs/ (each a design.py procedure) plus the built-in
# baselines, calling each design on domain sizes that only eval/test/ holds.
# Deletes any existing scoring/scores_test.json first, then writes it.
# (Optional audit flags are passed through to the evaluator.)

set -euo pipefail
cd /home/user
# Single-threaded BLAS: the jobs get one CPU (oversubscribed BLAS threads slow
# dense linear algebra by an order of magnitude) and results stay bitwise
# reproducible across machines.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scoring
python -m eval.test.evaluate "$@"
