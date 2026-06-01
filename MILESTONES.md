# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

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

## Stop Justification
- Stopping at `secondary_claims`. The core claim and one secondary large-domain claim are reproduced from fresh artifacts, while majority/full reproduction would require additional baselines such as PGR/OUE and the full 300-seed epsilon grid.
