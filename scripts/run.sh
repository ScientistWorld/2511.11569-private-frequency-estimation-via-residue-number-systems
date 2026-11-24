#!/bin/bash
# Hardening job: smoke check, the reference end to end, then the hardening
# audit. Resumable after preemption: finished steps are skipped.
# (After this job, run.sh returns to the reference pipeline only.)

set -euo pipefail
cd /home/user
# Single-threaded BLAS: the jobs get one CPU and results stay reproducible.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
stamp() { echo "[run] $(date +%T) $*"; }

if [ ! -f tmp/smoke/passed2 ]; then
  stamp "smoke: compile, one train experiment with the real procedure, test evaluator on a cheap design"
  python -m py_compile method/mss.py eval/train/evaluate.py eval/test/evaluate.py baseline/baselines.py \
    redteam/hardening/designs.py redteam/hardening/rank.py
  rm -rf tmp/smoke && mkdir -p tmp/smoke/train/mss_smoke tmp/smoke/test
  cp method/mss.py tmp/smoke/train/mss_smoke/design.py
  python -m eval.train.evaluate --outputs-dir tmp/smoke/train --output tmp/smoke/train_scores.json \
    --trials-scale 0.2 --experiments utility_zipf_k1024_eps2 --details tmp/smoke/train_details.json
  python -m baseline.baselines --baseline grr --out-dir tmp/smoke/test/grr_template
  python -m eval.test.evaluate --outputs-dir tmp/smoke/test --output tmp/smoke/test_scores.json --no-baselines
  python - << 'PY'
import json
tr = json.load(open("tmp/smoke/train_scores.json"))["experiments"]["utility_zipf_k1024_eps2"]["results"]
det = json.load(open("tmp/smoke/train_details.json"))
print("train smoke:", json.dumps(tr), json.dumps({k: v.get("k1024_eps2") for k, v in det.items()}))
assert det["mss_smoke"]["k1024_eps2"]["design_status"] == "ok", "reference design failed in smoke"
assert tr["mss_smoke"]["log10_mse"] < tr["ss"]["log10_mse"] + 0.3 < tr["grr"]["log10_mse"], "implausible smoke MSEs"
assert tr["mss_smoke"]["communication_bits"] < tr["ss"]["communication_bits"], "implausible smoke bits"
te = json.load(open("tmp/smoke/test_scores.json"))["experiments"]
for e, v in te.items():
    r = v["results"]["grr_template"]
    print("test smoke:", e, json.dumps(r))
    assert -4 < r["log10_mse"] < -1 and r["communication_bits"] < 20, "grr template scored implausibly"
PY
  touch tmp/smoke/passed2
fi

stamp "reference: install the MSS design procedure (paper App. A, paper defaults)"
bash scripts/method.sh
mkdir -p tmp/hardening/details
if [ ! -f scoring/scores_train.json ]; then
  stamp "reference: train slice"
  bash scripts/evaluate_train.sh
fi
if [ ! -f scoring/scores.json ]; then
  stamp "reference: standard scoring"
  bash scripts/evaluate.sh
fi
if [ ! -f scoring/scores_test.json ]; then
  stamp "reference: hidden test"
  bash scripts/evaluate_test.sh --details tmp/hardening/details/official.json
fi
python validate.py --compare || stamp "validate.py reported problems"
python validate.py --post-design || stamp "validate.py --post-design reported problems"

stamp "hardening audit"
bash redteam/hardening/run_hardening.sh || stamp "hardening audit exited non-zero"
stamp "done"
