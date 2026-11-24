#!/bin/bash
# Run the paper's method: ModularSubsetSelection public-parameter selection
# (paper Appendix A, Algorithms 2 and 3, paper defaults). Writes one public
# encoding per setting to outputs/mss/; the evaluators run the protocol.
#
# Usage: bash scripts/method.sh [extra args for python -m method.mss]

set -euo pipefail
cd /home/user
# Single-threaded BLAS: the jobs get one CPU (oversubscribed BLAS threads slow
# dense linear algebra by an order of magnitude) and results stay bitwise
# reproducible across machines.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
rm -rf outputs/mss
python -m method.mss --out-dir outputs/mss "$@"
