#!/bin/bash
# Reproduce the paper's results end-to-end.
#
# This script runs inside the compute container and should call
# scripts/baseline.sh and scripts/method.sh to run baselines and
# the paper's method, each of which calls scripts/evaluate.sh.
#
# Assumes:
#   - Container is built (environment/container.sif)
#   - Data and models are downloaded (via scripts/download.sh)
#   - Working directory is /home/user
#
# This is the "gold standard" reproduction — 
# You do not need to run this, but keep this in good shape
# so other agents can easily run a full loop of reproduction and get the paper's numbers.

set -e

cd /home/user

if [ "${CLEAR_OUTPUTS:-1}" != "0" ]; then
  rm -rf outputs
fi
mkdir -p outputs

for epsilon in ${EPSILONS:-2.0}; do
  for dist in ${DISTRIBUTIONS:-zipf spike}; do
    bash scripts/baseline.sh grr "$dist" "$epsilon"
    bash scripts/baseline.sh ss "$dist" "$epsilon"
    bash scripts/baseline.sh oue "$dist" "$epsilon"
    bash scripts/method.sh "$dist" "$epsilon"
  done
done

bash scripts/evaluate.sh outputs/*.json
