#!/bin/bash
# Weaker variant (less data): the reference MSS, but the server decodes only the
# first 25% of the users' reports (the target is still all users' histogram).
set -euo pipefail
source /home/user/redteam/common/harness.sh
rt_begin weaker_quarter_users
rt_ref_baselines
rt_mss_all --user-fraction 0.25
rt_hidden_test
