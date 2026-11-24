#!/bin/bash
# Standard evaluation: score every submission directory under outputs/ (plus
# the built-in ss and grr baselines) on the public populations and write
# scoring/scores.json. Uses only eval/ code; never imports method/.
#
# Each outputs/<method>/ must hold encoding_k<K>_eps<E>.json files (see
# eval/train/evaluate.py for the format). The evaluator simulates the users,
# runs the randomizer and the canonical decoder, and computes every metric.

set -euo pipefail
cd /home/user
mkdir -p scoring
python -m eval.train.evaluate --outputs-dir outputs --output scoring/scores.json
