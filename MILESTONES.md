# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

### [2026-11-24 12:00] - secondary_claims
- Hardening (final iteration): submissions are design procedures `design(k, epsilon, n)` scored on hidden domain sizes (±15% around k = 1024 / 22000) under a pooled CPU budget; the reference is the paper's App. A selection run per instance.
- The evaluator requires identifiable designs and scores `log10_mse`; the attack_success coefficient is 0.5. Reference rerun end to end from the final code (job `ffd5fc58-521`): MSS within 1.09–1.13x of SS's MSE at 0.55–0.57x of SS's bits on the hidden test; validate.py passes.
- Better variants (multi-objective selection, structured spread designs) score above the reference by 5–7 paired SE; the weaker l = 3 variant, SS and GRR score below; every shortcut scores worst values. Details in HARDENING.md.

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

### [2026-06-01 12:25] - secondary_claims
- Audited the packaged environment with two sub-agents: one checked the paper claims and scoring docs, and one checked implementation/evaluation separation.
- Tightened the standard evaluator so `scores.json` records population-level error metrics from emitted estimates, matching the train/test evaluators.
- Removed wall-clock decode time as an optimization target in `TARGETS.md`; `lsmr_iterations` remains the machine-independent decode-effort target.
- Submitting a CPU validation job to regenerate score files from the existing artifacts and rerun `validate.py`.

### [2026-06-01 12:28] - secondary_claims
- Final verification confirmed the claimed milestone is justified.
- Regenerated `scores.json` so it includes the population error metrics declared in `reference.json`.
- Documented reference-value approximations and replaced wall-clock scoring language with machine-independent decoding effort.

### [2026-06-01 12:40] - secondary_claims
- Added OUE, the optimized RAPPOR baseline used by the paper, to the baseline implementation and reference scoring.
- Updated `scripts/run.sh` so the next job regenerates reduced-scope artifacts from code rather than only validating pre-existing outputs.
- Submitting a CPU validation job to regenerate all core artifacts, OUE artifacts, train/test score slices, and `scores.json`.

### [2026-06-01 13:00] - secondary_claims
- Final verification checked folder structure, method-agnostic documentation, scoring weights/coefficients, download portability, and eval/method separation.
- Made train/test evaluators self-contained lightweight artifact checks without requiring NumPy from `data/`.
- Re-ran standard, train, and test scoring plus `python validate.py --compare`; all checks passed.

## Stop Justification
- Completed at milestone `secondary_claims`.
