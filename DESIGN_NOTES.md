# Train/Test Evaluation Design Notes

## Checks

- Read `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` side by side. The train script calls `eval.train.evaluate` and writes `scoring/scores_train.json`; the test script calls `eval.test.evaluate` and writes `scoring/scores_test.json`.
- Checked for hardcoded method defaults. Both scripts enumerate artifact files through the same `outputs/*.json` interface and do not hardcode a method name.
- Checked train/test leakage by grepping for cross-imports between `eval/train/` and `eval/test/`. No cross-imports were present or added.
- Confirmed `scoring/scores_train.json` and `scoring/scores_test.json` do not exist.
- Ran `bash -n` on both train/test scripts.

## Changes

- Added two estimate-derived utility metrics to both train and test slices: `population_mse` and `population_l1`. These are recomputed from each selected trial's emitted histogram estimate and the public experiment configuration, rather than trusting only precomputed scalar metrics in the artifact.
- Added matching metric definitions and required descriptions in `scoring/reference.json`.
- Removed wall-clock `decode_seconds` from the train/test slice outputs. `lsmr_iterations` remains the scored decode-effort proxy because it is machine-independent.
- Set `decode_seconds` to zero coefficient in `scoring/reference.json` as a compatibility-only legacy diagnostic for existing score artifacts; it should not influence ResearchGym ranking.

## Runtime Concerns For Next Iteration

- The large-domain experiment currently has only three trials in `scripts/run.sh`, so the held-out test parity receives one trial. The split is valid but noisy; increasing large-domain trials would make the train/test gap more reliable if runtime allows.
- `mse` still comes from per-trial artifact values because the artifacts do not store the sampled empirical histogram. The new population-level metrics reduce, but do not eliminate, the risk of a method spoofing scalar trial MSE values.
- Constraint metrics such as `communication_bits` and `dra_bound` are still read from method artifacts because protocol-specific recomputation is not possible for arbitrary future methods without a stricter output contract.
- Top-level `scripts/evaluate.sh` still emits legacy `decode_seconds` in `scoring/scores.json`; the train/test evaluators no longer score it.
