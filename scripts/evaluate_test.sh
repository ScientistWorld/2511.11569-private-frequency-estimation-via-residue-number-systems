#!/bin/bash
# Held-out evaluation slice for final anti-shortcut scoring.
#
# Mirrors scripts/evaluate.sh: read pre-generated method artifacts and write a
# scoring JSON. When train scores exist, this scores the same experiment/method
# entries rather than a hardcoded method name.

set -e

cd /home/user

mkdir -p scoring

if [ "$#" -eq 0 ]; then
  set -- outputs/*.json
fi

python -m eval.test.evaluate \
  --inputs "$@" \
  --output scoring/scores_test.json \
  --train-scores scoring/scores_train.json
