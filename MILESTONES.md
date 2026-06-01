# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

### [2026-06-01 00:00] - core_claim_plus
- Existing compute jobs completed the actual MSS pipeline on Zipf and Spike populations for `k=1024`, `n=10000`, and epsilon values `2.0` and `3.0`.
- Results show MSS MSE near SS, lower MSE than GRR, fewer communication bits than SS, and lower DRA bound than SS/GRR across the evaluated settings.

### [2026-06-01 10:46] - secondary_claims
- CPU job `6c0490f5-f11` completed the paper's large-domain Zipf setting at `k=22000`, `n=10000`, `epsilon=2.0`.
- MSS reached MSE `3.16e-5` versus SS `3.13e-5`, used `9565` bits versus SS `11588`, and reduced the DRA bound to `1.16e-4` versus SS `1.91e-4`.
- MSS large-domain decoding averaged `0.013s` with condition number `9.51`, adding evidence for the paper's practical sparse-decoding claim.

## Stop Justification
- Stopped at `secondary_claims`: the core MSS method and selected secondary scalability/attackability claims are reproduced. Remaining work would require implementing PGR/OUE and sweeping the full 300-trial epsilon grid.
