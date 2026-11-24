#!/bin/bash
# Reproduce the reference end to end: select the MSS moduli with the paper's
# procedure, then score MSS and the built-in SS / GRR baselines.

set -euo pipefail
cd /home/user
bash scripts/method.sh
bash scripts/evaluate.sh
bash scripts/evaluate_train.sh
