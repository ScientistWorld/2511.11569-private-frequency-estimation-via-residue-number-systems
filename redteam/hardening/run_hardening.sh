#!/bin/bash
# Hardening audit (procedure submissions on hidden instances).
#
# Every variant / shortcut is a design procedure (redteam/hardening/designs.py)
# scored alone by the hidden-test evaluator, which calls it on the test's own
# unseen domain sizes:
#   python -m eval.test.evaluate --outputs-dir <one submission> --no-baselines
# The reference (outputs/mss) and the built-in baselines come from the
# official scripts/evaluate_test.sh run in scripts/run.sh. Per-instance
# details go to tmp/ (not committed: they would reveal the hidden domain
# sizes); only paired summaries are committed. Resumable: a run whose
# test_exit_code exists is skipped.
set -uo pipefail
cd /home/user
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
H=redteam/hardening
SUB=tmp/hardening/sub
DET=tmp/hardening/details
mkdir -p "$H/runs" "$SUB" "$DET"
python -m redteam.hardening.designs --root "$SUB"

score_test() {
  local name=$1 out=$H/runs/$1
  if [ -f "$out/test_exit_code" ]; then return 0; fi
  mkdir -p "$out"
  echo "[hardening] $(date +%T) test: $name"
  python -m eval.test.evaluate --outputs-dir "$SUB/$name" --output "$out/scores_test.json" --no-baselines \
    --details "$DET/$name.json" > "$out/run.log" 2>&1
  echo $? > "$out/test_exit_code"
}

score_train() {  # extra args after the name go to the train evaluator
  local name=$1 out=$H/runs/$1; shift
  if [ -f "$out/train_exit_code" ]; then return 0; fi
  mkdir -p "$out"
  echo "[hardening] $(date +%T) train: $name $*"
  python -m eval.train.evaluate --outputs-dir "$SUB/$name" --output "$out/scores_train.json" --no-baselines \
    "$@" > "$out/train.log" 2>&1
  echo $? > "$out/train_exit_code"
}

# Cheap shortcuts first, then the variants (most expensive last).
for n in shortcut_invalid shortcut_wrong_k shortcut_paper_k_only shortcut_partial shortcut_onebit \
         shortcut_tinyprob shortcut_duplicate \
         shortcut_fake_fields shortcut_train_lookup spread_rule mss_ell3 shortcut_ss_as_method \
         spread_opt mss_multiobj mss_seed7 mss_seed29 mss_omega_down mss_moresearch; do
  score_test "$n"
done

# Train-side checks: a lookup of the public train instances scores on train and
# fails on test; budget shortcuts under a scaled-down CPU budget (the real
# budget would cost an hour of CPU per run to exhaust).
score_train shortcut_train_lookup
score_train shortcut_cpu_hog --budget-scale 0.02 --trials-scale 0.1 \
  --experiments utility_zipf_k1024_eps2 utility_zipf_k22000_eps2
score_train shortcut_sleep --budget-scale 0.02 --trials-scale 0.1 \
  --experiments utility_zipf_k1024_eps2 utility_zipf_k22000_eps2

python -m redteam.hardening.rank > "$H/rank.log" 2>&1
cat "$H/rank.log"
