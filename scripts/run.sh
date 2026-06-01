#!/bin/bash
# Score the frozen method artifacts on the visible train slice and held-out
# test slice. The evaluators enumerate every JSON artifact in outputs/.

set -euo pipefail

cd /home/user

rm -f scoring/scores_train.json scoring/scores_test.json

bash scripts/evaluate_train.sh outputs/*.json
bash scripts/evaluate_test.sh outputs/*.json
python validate.py
