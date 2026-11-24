#!/bin/bash
# Hidden evaluation slice. Runs with no arguments: scores every submission
# directory under outputs/ plus the built-in baselines on populations drawn
# from a seed that only eval/test/ holds. Deletes any existing
# scoring/scores_test.json first, then writes it.

set -euo pipefail
cd /home/user
mkdir -p scoring
python -m eval.test.evaluate
