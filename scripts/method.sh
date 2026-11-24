#!/bin/bash
# Install the paper's method as a gym submission: outputs/mss/design.py is a
# snapshot of method/mss.py, whose design(k, epsilon, n) runs the paper's
# moduli selection (Appendix A, Algorithms 2 and 3, paper defaults) for any
# domain size. The evaluators call design() on every instance they score
# (scripts/evaluate_train.sh, scripts/evaluate_test.sh) and run the protocol
# themselves.
#
# Usage: bash scripts/method.sh

set -euo pipefail
cd /home/user
rm -rf outputs/mss
mkdir -p outputs/mss
cp method/mss.py outputs/mss/design.py
echo "[method] installed outputs/mss/design.py (snapshot of method/mss.py)"
