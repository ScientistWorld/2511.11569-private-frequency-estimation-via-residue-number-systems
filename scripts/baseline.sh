#!/bin/bash
# Paper baselines. SubsetSelection (ss) and randomized response (grr) are
# scored by the evaluators themselves as built-in methods, with encodings fixed
# inside eval/. This script only writes the same encodings in the submission
# format (a design.py procedure), as a template, to tmp/baselines/<name>/ (not scored).
#
# Usage: bash scripts/baseline.sh [ss|grr]

set -euo pipefail
cd /home/user
name="${1:-ss}"
python -m baseline.baselines --baseline "$name" --out-dir "tmp/baselines/$name"
