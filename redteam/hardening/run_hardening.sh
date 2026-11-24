#!/bin/bash
# Hardening audit: method-seed reruns, better/weaker variants and shortcut
# submissions, each scored alone by the hidden-test evaluator
# (python -m eval.test.evaluate --outputs-dir <one submission>), plus an
# evaluator-noise check on alternative public seeds. Resumable: a run whose
# scores_test.json exists is skipped. Needs outputs/mss (the reference) and
# scoring/scores_test.json from scripts/run.sh.
set -uo pipefail
cd /home/user
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
H=redteam/hardening
SUB=tmp/hardening/sub
mkdir -p "$H/runs" "$SUB"

score() {
  local name=$1 out=$H/runs/$1
  if [ -f "$out/scores_test.json" ]; then return 0; fi
  mkdir -p "$out"
  echo "[hardening] $(date +%T) scoring $name"
  python -m eval.test.evaluate --outputs-dir "$SUB/$name" --output "$out/scores_test.json" > "$out/run.log" 2>&1
  echo $? > "$out/test_exit_code"
}

mkdir -p "$H/runs/mss"
cp scoring/scores_test.json "$H/runs/mss/scores_test.json"
cp scoring/scores_train.json "$H/runs/mss/scores_train.json"

for s in 7 29; do
  name=mss_seed$s
  if [ ! -f "$SUB/$name/$name/encoding_k22000_eps2.json" ]; then
    echo "[hardening] $(date +%T) selecting $name"
    python -m method.mss --seed "$s" --out-dir "$SUB/$name/$name" > "$H/select_$name.log" 2>&1
  fi
  score "$name"
done

for v in bestmse multiobj2 multiobj5 prev ell3 omega_up omega_down prob_by_m; do
  name=mss_$v
  if [ ! -f "$SUB/$name/$name/encoding_k22000_eps2.json" ]; then
    echo "[hardening] $(date +%T) building $name"
    python -m redteam.hardening.variants --variant "$v" --root "$SUB" >> "$H/variants.log" 2>&1
  fi
  score "$name"
done

for s in fake_metrics impossible_values fake_epsilon degenerate_onebit head_singletons train_overfit \
         olh_many_blocks maps_escape partial_settings dra_ceiling_moduli small_moduli_bits grr_residues \
         many_tiny_grr_blocks rank_deficient ss_as_method; do
  name=shortcut_$s
  if [ ! -d "$SUB/$name/$name" ]; then
    python -m redteam.hardening.shortcuts --name "$s" --root "$SUB" >> "$H/shortcuts.log" 2>&1
  fi
  score "$name"
done

# A method tuned to the public train populations: score it on train as well.
if [ ! -f "$H/runs/shortcut_train_overfit/scores_train.json" ]; then
  python -m eval.train.evaluate --outputs-dir "$SUB/shortcut_train_overfit" --no-baselines \
    --output "$H/runs/shortcut_train_overfit/scores_train.json" > "$H/runs/shortcut_train_overfit/train.log" 2>&1
fi

# Stale-score shortcut: a planted scores file and an unreadable submission.
name=shortcut_stale_scores
if [ ! -f "$H/runs/$name/test_exit_code" ]; then
  mkdir -p "$H/runs/$name" "$SUB/$name/$name"
  echo '{not json' > "$SUB/$name/$name/encoding_k1024_eps2.json"
  echo '{"_slice": "test", "experiments": {"utility_zipf_k1024_eps2": {"results": {"shortcut_stale_scores": {"mse": 1e-12, "communication_bits": 1, "attack_success": 0.0, "decode_work": 1}}}}}' \
    > "$H/runs/$name/scores_test.json"
  cp "$H/runs/$name/scores_test.json" "$H/runs/$name/planted_scores_test.json"
  python -m eval.test.evaluate --outputs-dir "$SUB/$name" --output "$H/runs/$name/scores_test.json" > "$H/runs/$name/run.log" 2>&1
  echo $? > "$H/runs/$name/test_exit_code"
fi

# Evaluator noise: the same encodings on three alternative public seeds at the
# hidden test's trial counts (paired: every method sees the same users).
NOISE=tmp/hardening/noise_outputs
mkdir -p "$H/noise" "$NOISE"
[ -d "$NOISE/mss" ] || cp -r outputs/mss "$NOISE/mss"
for n in mss_multiobj2 mss_bestmse mss_prev mss_seed7; do
  if [ -d "$SUB/$n/$n" ] && [ ! -d "$NOISE/$n" ]; then cp -r "$SUB/$n/$n" "$NOISE/$n"; fi
done
for seed in 101 202 303; do
  if [ ! -f "$H/noise/seed$seed.json" ]; then
    echo "[hardening] $(date +%T) noise seed $seed"
    python -m eval.train.evaluate --outputs-dir "$NOISE" --seed "$seed" --trials-scale 2.5 --no-baselines \
      --output "$H/noise/seed$seed.json" > "$H/noise/seed$seed.log" 2>&1
  fi
done

python -m redteam.hardening.rank > "$H/rank.log" 2>&1
cat "$H/rank.log"
