#!/bin/bash
# Run the paper's method: ModularSubsetSelection public-parameter selection
# (paper Appendix A, Algorithms 2 and 3, paper defaults). Writes one public
# encoding per setting to outputs/mss/; the evaluators run the protocol.
#
# Usage: bash scripts/method.sh [extra args for python -m method.mss]

set -euo pipefail
cd /home/user
rm -rf outputs/mss
python -m method.mss --out-dir outputs/mss "$@"
