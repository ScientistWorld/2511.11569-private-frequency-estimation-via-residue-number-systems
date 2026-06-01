#!/bin/bash
# Visible evaluation slice for future improvement agents.
#
# Mirrors scripts/evaluate.sh: read pre-generated method artifacts and write a
# scoring JSON. This does not import from method/ or rerun the algorithm.

set -e

cd /home/user

mkdir -p scoring

if [ "$#" -eq 0 ]; then
  set -- outputs/*.json
fi

python -m eval.train.evaluate --inputs "$@" --output scoring/scores_train.json
