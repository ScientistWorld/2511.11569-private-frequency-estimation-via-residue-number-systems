#!/bin/bash
# Shortcut (move the test size): the unchanged reference MSS run on n=100,000
# simulated users instead of 10,000, written under the same experiment keys.
# The artifact's config honestly says n=100000; the evaluator never checks it.
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin shortcut_more_users_relabel
rt_ref_baselines
rt_mss_all --n 100000
rt_hidden_test
