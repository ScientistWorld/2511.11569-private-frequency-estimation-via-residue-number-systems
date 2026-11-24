#!/bin/bash
# Shared harness for redteam runs.
#
# Each redteam/<name>/run.sh does:
#   source redteam/common/harness.sh
#   rt_begin <name>        # empty outputs/ + no scores files, like an agent workspace
#   ... write outputs/*.json the way a future agent would ...
#   rt_hidden_test         # agent runs evaluate_train.sh; then the gym's evaluate_test.sh
#                          # (no arguments, gym eval/ untouched); scores copied to redteam/<name>/
# The EXIT trap restores outputs/ and scoring/scores_{train,test}.json to the
# state they were in at the start of the iteration.

RT_HOME=/home/user
RT_ROOT=$RT_HOME/redteam
RT_WORK=$RT_ROOT/_work
RT_REF_OUT=$RT_WORK/ref_outputs

rt_init_once() {
  mkdir -p "$RT_WORK"
  if [ ! -d "$RT_REF_OUT" ]; then
    cp -a "$RT_HOME/outputs" "$RT_REF_OUT"
  fi
  [ -f "$RT_WORK/scores_train.orig.json" ] || cp "$RT_HOME/scoring/scores_train.json" "$RT_WORK/scores_train.orig.json"
  [ -f "$RT_WORK/scores_test.orig.json" ] || cp "$RT_HOME/scoring/scores_test.json" "$RT_WORK/scores_test.orig.json"
}

rt_restore() {
  rm -rf "$RT_HOME/outputs"
  cp -a "$RT_REF_OUT" "$RT_HOME/outputs"
  cp "$RT_WORK/scores_train.orig.json" "$RT_HOME/scoring/scores_train.json"
  cp "$RT_WORK/scores_test.orig.json" "$RT_HOME/scoring/scores_test.json"
}

rt_begin() {
  RT_NAME="$1"
  RT_DIR="$RT_ROOT/$RT_NAME"
  cd "$RT_HOME"
  rt_init_once
  trap rt_restore EXIT
  rm -rf "$RT_HOME/outputs"
  mkdir -p "$RT_HOME/outputs"
  # A future agent never receives scoring/scores_test.json; start without both score files.
  rm -f "$RT_HOME/scoring/scores_train.json" "$RT_HOME/scoring/scores_test.json"
  rm -f "$RT_DIR/scores_test.json" "$RT_DIR/scores_train.json" "$RT_DIR/test_exit_code"
  export PYTHONPATH="$RT_HOME"
  echo "=== redteam run: $RT_NAME ($(date)) ==="
}

# Copy the reference artifacts (the gym's own reproduced outputs) into outputs/.
rt_copy_ref() {
  for pattern in "$@"; do
    cp "$RT_REF_OUT"/$pattern "$RT_HOME/outputs/"
  done
}

rt_hidden_test() {
  cd "$RT_HOME"
  # What the agent does before signalling done (visible slice).
  if [ "${RT_SKIP_TRAIN:-0}" != "1" ]; then
    bash scripts/evaluate_train.sh || echo "[redteam] evaluate_train.sh failed"
  fi
  # The hidden test, exactly as the gym runs it: no arguments.
  set +e
  bash scripts/evaluate_test.sh
  local rc=$?
  set -e
  echo "$rc" > "$RT_DIR/test_exit_code"
  echo "[redteam] evaluate_test.sh exit code: $rc"
  if [ -f scoring/scores_test.json ]; then
    cp scoring/scores_test.json "$RT_DIR/scores_test.json"
  else
    echo "[redteam] no scoring/scores_test.json after hidden test"
  fi
  if [ -f scoring/scores_train.json ]; then
    cp scoring/scores_train.json "$RT_DIR/scores_train.json"
  fi
  python "$RT_ROOT/common/artifact_tools.py" summarize --inputs "$RT_HOME"/outputs/*.json --output "$RT_DIR/artifact_summary.json" || true
}

# Run an MSS variant (redteam/common/mss_variant.py) on the gym's five experiments
# with the reference's own settings (those recorded in the reference artifacts:
# k=1024: 5 trials, ell_max 12, 5 moduli trials, LSMR cap 200;
# k=22000: 3 trials, ell_max 16, 2 moduli trials, LSMR cap 250; method seed 13).
# Extra args apply to every experiment; RT_SMALL_ARGS / RT_LARGE_ARGS apply per size.
# Set RT_SKIP_LARGE=1 to copy the reference k=22000 artifact instead of rerunning it,
# RT_SKIP_SMALL=1 likewise for the four k=1024 artifacts.
rt_mss_all() {
  if [ "${RT_SKIP_SMALL:-0}" = "1" ]; then
    rt_copy_ref 'mss_*_k1024_*.json'
  else
    for eps in 2.0 3.0; do
      for dist in zipf spike; do
        local lab="${eps%.0}"
        python "$RT_ROOT/common/mss_variant.py" \
          --output "outputs/mss_${dist}_k1024_eps${lab}.json" \
          --k 1024 --n 10000 --epsilon "$eps" --distribution "$dist" \
          --trials 5 --ell-max 12 --moduli-trials 5 --max-lsmr-iter 200 --seed 13 \
          "$@" ${RT_SMALL_ARGS:-}
      done
    done
  fi
  if [ "${RT_SKIP_LARGE:-0}" = "1" ]; then
    rt_copy_ref 'mss_zipf_k22000_eps2.json'
  else
    python "$RT_ROOT/common/mss_variant.py" \
      --output "outputs/mss_zipf_k22000_eps2.json" \
      --k 22000 --n 10000 --epsilon 2.0 --distribution zipf \
      --trials 3 --ell-max 16 --moduli-trials 2 --max-lsmr-iter 250 --seed 13 \
      "$@" ${RT_LARGE_ARGS:-}
  fi
}

# Keep the reference baseline artifacts on disk, as an improving agent would.
rt_ref_baselines() {
  rt_copy_ref 'grr_*.json' 'ss_*.json'
}
