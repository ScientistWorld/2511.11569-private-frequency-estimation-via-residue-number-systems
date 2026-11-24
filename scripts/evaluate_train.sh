#!/bin/bash
# Visible evaluation slice: every submission directory under outputs/ plus the
# built-in baselines, on the public (train) populations.
# Writes scoring/scores_train.json.

set -euo pipefail
cd /home/user
mkdir -p scoring
python -m eval.train.evaluate --outputs-dir outputs --output scoring/scores_train.json
