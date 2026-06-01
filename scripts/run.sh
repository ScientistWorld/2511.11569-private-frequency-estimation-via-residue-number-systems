#!/bin/bash
# Validate the packaged reproduction and rescore the existing artifacts.

set -euo pipefail

cd /home/user

if ! compgen -G "outputs/*.json" > /dev/null; then
  echo "No output artifacts found. Run scripts/reproduce.sh before this validation job." >&2
  exit 1
fi

rm -f scoring/scores.json scoring/scores_train.json scoring/scores_test.json

bash scripts/evaluate.sh outputs/*.json
bash scripts/evaluate_train.sh outputs/*.json
bash scripts/evaluate_test.sh outputs/*.json
python validate.py --compare
python validate.py
