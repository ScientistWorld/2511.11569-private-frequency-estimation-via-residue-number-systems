#!/bin/bash
# Download all data and models needed for this environment.
#
# Run on a node with internet access BEFORE building the container
# or submitting compute jobs.
#
# This script should be idempotent — safe to run multiple times.
# It should skip files that already exist.
#
# Update the storage estimate below as you add downloads.
#
# Estimated total download size: 0 GB
# Estimated disk usage after extraction: 0 GB
#
# This script is intentionally workspace-local so a future user with only this
# repository can recreate all required inputs.

set -e

cd /home/user

# The paper's benchmark data are synthetic Zipf (s=3) and Spike populations that
# the evaluators generate themselves (eval/train, eval/test). No external
# datasets or pretrained models are used, so there is nothing to fetch.
mkdir -p data/downloads
