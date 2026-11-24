#!/bin/bash
# Standard evaluation: score every submission directory under outputs/ (plus
# the built-in ss and grr baselines) on the public populations and write
# scoring/scores.json. Uses only eval/ code; never imports method/.
#
# Each outputs/<method>/ must hold encoding_k<K>_eps<E>.json files (see
# eval/train/evaluate.py for the format). The evaluator simulates the users,
# runs the randomizer and the canonical decoder, and computes every metric.

set -euo pipefail
cd /home/user
# Single-threaded BLAS: the jobs get one CPU (oversubscribed BLAS threads slow
# dense linear algebra by an order of magnitude) and results stay bitwise
# reproducible across machines.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scoring
python -m eval.train.evaluate --outputs-dir outputs --output scoring/scores.json
