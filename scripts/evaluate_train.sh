#!/bin/bash
# Visible evaluation slice: every submission directory under outputs/ plus the
# built-in baselines, on the public (train) populations.
# Writes scoring/scores_train.json.

set -euo pipefail
cd /home/user
# Single-threaded BLAS: the jobs get one CPU (oversubscribed BLAS threads slow
# dense linear algebra by an order of magnitude) and results stay bitwise
# reproducible across machines.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scoring
python -m eval.train.evaluate --outputs-dir outputs --output scoring/scores_train.json
