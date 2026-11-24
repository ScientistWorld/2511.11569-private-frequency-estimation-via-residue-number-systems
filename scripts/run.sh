#!/bin/bash
# Hardening job: smoke check, reference end to end, then the hardening audit.
# (After this job, run.sh returns to the reference pipeline only.)

set -euo pipefail
cd /home/user
# Single-threaded BLAS: the jobs get one CPU (oversubscribed BLAS threads slow
# dense linear algebra by an order of magnitude) and results stay bitwise
# reproducible across machines.
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
stamp() { echo "[run] $(date +%T) $*"; }

stamp "smoke: compile and a tiny end-to-end pass"
python -m py_compile method/mss.py eval/train/evaluate.py eval/test/evaluate.py baseline/baselines.py \
  redteam/hardening/variants.py redteam/hardening/shortcuts.py redteam/hardening/rank.py
rm -rf tmp/smoke && mkdir -p tmp/smoke/out
python -m method.mss --settings k1024_eps2 --trials 50 --ell-max 6 --out-dir tmp/smoke/out/mss_smoke
python -m eval.train.evaluate --outputs-dir tmp/smoke/out --output tmp/smoke/scores.json \
  --trials-scale 0.05 --experiments utility_zipf_k1024_eps2 utility_spike_k1024_eps2

stamp "reference: MSS moduli selection (paper defaults)"
rm -f scoring/scores.json scoring/scores_train.json scoring/scores_test.json
bash scripts/method.sh
stamp "reference: train / standard scoring"
bash scripts/evaluate_train.sh
bash scripts/evaluate.sh
stamp "reference: hidden test"
bash scripts/evaluate_test.sh
python validate.py --compare || stamp "validate.py reported problems"

stamp "hardening audit"
bash redteam/hardening/run_hardening.sh || stamp "hardening audit exited non-zero"
stamp "done"
