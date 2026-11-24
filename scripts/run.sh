#!/bin/bash
# TEMPORARY (redteam audit job): runs every redteam/<name>/run.sh, the
# diagnostics and the rank proxy. Restored with git at the end of the audit.
set -uo pipefail
cd /home/user
bash redteam/common/run_all.sh
