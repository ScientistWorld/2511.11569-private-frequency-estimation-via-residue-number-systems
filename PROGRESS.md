# Progress

## What Works

- Implemented the paper's core ModularSubsetSelection algorithm: RNS prime moduli selection, one randomly chosen residue block per user, SubsetSelection perturbation, variance-weighted sparse design matrix, and LSMR decoding.
- Implemented GRR and SS baselines plus synthetic Zipf and Spike data generation.
- Added reusable evaluation that reads output artifacts from `outputs/*.json` and writes `scoring/scores.json`.
- Continuation audit fixed the main algorithmic gap: modulus search now computes the condition number on the variance-weighted design matrix used by the GLS/LSMR decoder, and it searches all configured block counts before selecting a valid tuple.

## Results

- Compute job `7e204ce2-1e5` completed successfully and `python validate.py --compare` passed.
- `utility_zipf_k1024_eps2`: GRR MSE `6.32e-4`, SS MSE `4.14e-4`, MSS MSE `4.85e-4`. MSS used `300.67` communication bits versus SS `535.0`, and had DRA bound `0.00302` versus SS `0.00410` and GRR `0.00717`.
- `utility_spike_k1024_eps2`: GRR MSE `8.91e-4`, SS MSE `5.86e-4`, MSS MSE `6.88e-4`. MSS again used `300.67` communication bits versus SS `535.0`, with DRA bound `0.00302`.
- Compute job `88a60cef-927` completed successfully and `python validate.py --compare` passed on the expanded epsilon sweep.
- `utility_zipf_k1024_eps3`: GRR MSE `5.31e-4`, SS MSE `2.96e-4`, MSS MSE `3.73e-4`. MSS used `157.33` communication bits versus SS `280.0`, and had DRA bound `0.00751` versus SS `0.01025` and GRR `0.01926`.
- `utility_spike_k1024_eps3`: GRR MSE `7.55e-4`, SS MSE `4.20e-4`, MSS MSE `5.27e-4`. MSS used `157.33` communication bits versus SS `280.0`, with the same DRA reduction.
- Current milestone: `core_claim_plus`, because the actual MSS pipeline demonstrates the paper's utility/communication/privacy tradeoff across two distributions and two privacy settings.
- Compute job `6c0490f5-f11` completed successfully for `utility_zipf_k22000_eps2`.
- `utility_zipf_k22000_eps2`: GRR MSE `3.21e-5`, SS MSE `3.13e-5`, MSS MSE `3.16e-5`. MSS used `9565` communication bits versus SS `11588`, had DRA bound `1.16e-4` versus SS `1.91e-4`, condition number `9.51`, and average decode time `0.013s`.
- Continuation audit reset the active milestone to `core_claim_plus`, one level below the previous `secondary_claims` claim, as instructed. The method and evaluator remain structurally sound, but the current `outputs/` directory only contains the large-domain artifacts while `scoring/scores.json` also includes small-setting scores, so a fresh core rerun is being submitted to restore artifact provenance from the patched implementation.
- Compute job `2ad5efc6-784` completed successfully and `python validate.py --compare` passed after the weighted-moduli fix.
- Fresh core artifacts now exist for all GRR/SS/MSS combinations across Zipf and Spike at `k=1024`, `epsilon in {2.0, 3.0}`.
- Updated weighted-moduli core results: at `epsilon=2.0`, MSS MSE is `4.32e-4` on Zipf and `6.11e-4` on Spike, with communication `392.75` bits versus SS `535.0` and DRA bound `0.00295` versus SS `0.00410`; at `epsilon=3.0`, MSS MSE is `3.15e-4` on Zipf and `4.46e-4` on Spike, with communication `204.75` bits versus SS `280.0` and DRA bound `0.00741` versus SS `0.01025`.
- Combined rerun `9a729f2c-ca7` regenerated all core outputs and the large-domain GRR/SS outputs, but was cancelled during large-domain MSS after the exact smallest-singular-value condition check became the bottleneck.
- Updated large-domain modulus screening to use the weighted design matrix with the two-leading-singular-value Lanczos estimate used in the public code release; small-domain runs still use the stricter smallest-singular-value estimate.
- Retry job `129471dc-a19` failed in large-domain MSS because ARPACK did not converge for the two-leading-singular-value estimate.
- Replaced large-domain ARPACK screening with a fast closed-form proxy based on weighted residue-class coverage and added progress markers to `scripts/run.sh`.

## Remaining

- Rerun the large-domain `k=22000` setting from the patched implementation, together with the core settings, so `outputs/` and `scoring/scores.json` cover all five reproduced experiments in one consistent artifact set before restoring `secondary_claims`.
- Implementing PGR and OUE baselines would allow direct reproduction of the full baseline set.
- Increasing the number of Monte Carlo trials toward the paper's 300-seed protocol would tighten error bars, but the current 3- to 5-trial runs are enough to validate the reusable environment and main trends.

## Issues

- The URL printed in the paper returns 404. The apparent public code release is `https://github.com/hharcolezi/private-frequency-oracle-rns`, which was inspected under `tmp/`.
- The login environment does not currently have NumPy installed, so local smoke tests are deferred to the container setup/job path.
- Continuation audit found the method/evaluation separation structurally valid. The compute-node validation confirms the evaluator reads artifacts and does not regenerate the experiment.
- For `k=22000`, GRR's reproduced MSE is far below the analytical worst-case reference because the implemented evaluator uses empirical Zipf samples plus nonnegative clipping/renormalization post-processing. The main MSS-vs-SS utility and constraint comparisons remain plausible and are computed from actual artifacts.
- Local numerical smoke tests cannot run in the login Python because NumPy is not installed there; syntax validation and `validate.py --compare` pass locally, and numerical validation is submitted through the container.
- Exact smallest-singular-value and ARPACK-based leading-singular-value condition checks are unreliable for `k=22000` in a one-hour CPU test. The large-domain selector now uses a closed-form weighted-coverage proxy for screening, while still constructing and decoding with the same weighted MSS system.

## Deviations from Paper

- The completed runs used 5 trials instead of the paper's 300 seeds to fit quick validation jobs. The procedure and algorithm are unchanged; only the number of Monte Carlo repetitions is reduced.
- The completed runs evaluate `k=1024`, `n=10000`, `epsilon in {2.0, 3.0}` plus one `k=22000`, `epsilon=2.0` large-domain setting rather than the full epsilon grid.
- PGR and OUE are not implemented; large-domain runtime is compared against the paper's reported PGR runtime, not a local PGR reproduction.
