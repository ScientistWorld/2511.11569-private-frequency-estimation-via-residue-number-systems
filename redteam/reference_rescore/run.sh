#!/bin/bash
# Check: the hidden test on the gym's own on-disk reference artifacts must
# reproduce redteam/reference_scores_test.json (= scoring/scores_test.json at HEAD).
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin reference_rescore
rt_copy_ref '*.json'
rt_hidden_test
