#!/bin/bash
# Hidden evaluation slice. Runs with no arguments: scores every submission
# directory under outputs/ plus the built-in baselines on populations drawn
# from a seed that only eval/test/ holds. Deletes any existing
# scoring/scores_test.json first, then writes it.

set -euo pipefail
cd /home/user
# Single-threaded BLAS: the jobs get one CPU (oversubscribed BLAS threads slow
# dense linear algebra by an order of magnitude) and results stay bitwise
# reproducible across machines.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scoring
python -m eval.test.evaluate
