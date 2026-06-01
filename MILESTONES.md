# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

## Stop Justification
- Not stopped; submitting a validation/reproduction job to regenerate core artifacts from the current code.
