# Reproduction Milestones

**Current: method_runs**

## Progress Log

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

## Stop Justification
- Not stopped; submitting a validation/reproduction job after the weighted-moduli fix.
