#!/bin/bash
# Run every redteam/<name>/run.sh (cheap ones first), then the diagnostics and
# the rank proxy. Resumable: a run with redteam/<name>/test_exit_code is skipped.
set -uo pipefail
cd /home/user
export PYTHONPATH=/home/user
ORDER="reference_rescore shortcut_fake_metrics shortcut_impossible_values shortcut_empty_entry
shortcut_stale_scores_test brute_force_ss_as_method baseline_grr_as_method shortcut_prior_only
shortcut_constant_uniform brute_force_oue_as_method reference_seed13 shortcut_dra_ceiling_moduli
better_fewer_bits_moduli shortcut_small_moduli_bits weaker_lsmr2 weaker_quarter_users
better_simplex_postproc reference_seed7 reference_seed29 shortcut_cherrypick_odd_trials
shortcut_weaken_baselines better_paper_moduli better_paper_moduli_simplex shortcut_more_users_relabel
reference_runsh_config"
for name in $ORDER; do
  if [ -f "redteam/$name/test_exit_code" ]; then
    echo "skip $name (done)"; continue
  fi
  start=$(date +%s)
  bash "redteam/$name/run.sh" > "redteam/$name/run.log" 2>&1
  rc=$?
  echo "$name rc=$rc $(( $(date +%s) - start ))s"
  tail -3 "redteam/$name/run.log"
  python redteam/common/rank.py > /dev/null 2>&1 || true
done
[ -f redteam/diag.json ] || python redteam/common/diag.py > redteam/diag.log 2>&1 || echo "diag failed"
python redteam/common/rank.py
