# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-01 00:00] - none
- Read the paper and identified the core method: ModularSubsetSelection for LDP frequency estimation using RNS residues, SubsetSelection perturbation, and weighted least-squares decoding.
- Implemented the method, GRR/SS baselines, synthetic data generation, artifact-based evaluation, and initial scoring references.

### [2026-06-01 10:27] - core_claim
- Compute job `7e204ce2-1e5` completed successfully and `python validate.py --compare` passed.
- MSS ran end-to-end on Zipf and Spike synthetic LDP frequency estimation at `k=1024`, `n=10000`, `epsilon=2.0`.
- The result supports the paper's core tradeoff at this scale: MSS MSE is close to SS while using substantially fewer communication bits and a lower DRA bound than SS/GRR.

### [2026-06-01 10:36] - core_claim_plus
- Compute job `88a60cef-927` completed successfully and `python validate.py --compare` passed on four experiment groups.
- Added and ran the `epsilon=3.0` privacy setting for both Zipf and Spike distributions.
- MSS again improved over GRR in MSE, stayed near SS utility, reduced communication bits versus SS, and reduced the DRA bound versus both SS and GRR.

## Stop Justification
- Stopping at `core_claim_plus`: the reusable environment now runs the actual MSS method and baselines, evaluates artifact outputs independently, and demonstrates the central multi-constraint claim across two distributions and two privacy settings.
- Remaining paper-scale work would mainly increase Monte Carlo seeds and domain size (`k=22000`), which is valuable but not required for a usable core reproduction.
