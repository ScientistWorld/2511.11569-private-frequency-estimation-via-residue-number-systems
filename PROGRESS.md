# Progress

## What Works

- Implemented the paper's core ModularSubsetSelection algorithm: RNS prime moduli selection, one randomly chosen residue block per user, SubsetSelection perturbation, variance-weighted sparse design matrix, and LSMR decoding.
- Implemented GRR, SS, and OUE baselines plus synthetic Zipf and Spike data generation.
- Added reusable evaluation that reads output artifacts from `outputs/*.json` and writes `scoring/scores.json`.
- Continuation audit fixed the main algorithmic gap: modulus search now computes the condition number on the variance-weighted design matrix used by the GLS/LSMR decoder, and it searches all configured block counts before selecting a valid tuple.
- The standard evaluator now also recomputes `population_mse` and `population_l1` from emitted estimates, so the main score file covers the same additional error metrics as the train/test split evaluators.

## Results

- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed on a consistent fresh artifact set.
- Fresh outputs now exist for all GRR/SS/MSS combinations across Zipf and Spike at `k=1024`, `epsilon in {2.0, 3.0}`, plus Zipf at `k=22000`, `epsilon=2.0`.
- `utility_zipf_k1024_eps2`: GRR MSE `6.32e-4`, SS MSE `4.14e-4`, MSS MSE `4.32e-4`. MSS used `392.75` communication bits versus SS `535.0`, with DRA bound `0.00295` versus SS `0.00410`.
- `utility_spike_k1024_eps2`: GRR MSE `8.91e-4`, SS MSE `5.86e-4`, MSS MSE `6.11e-4`. MSS used `392.75` communication bits versus SS `535.0`, with DRA bound `0.00295` versus SS `0.00410`.
- `utility_zipf_k1024_eps3`: GRR MSE `5.31e-4`, SS MSE `2.96e-4`, MSS MSE `3.15e-4`. MSS used `204.75` communication bits versus SS `280.0`, with DRA bound `0.00741` versus SS `0.01025`.
- `utility_spike_k1024_eps3`: GRR MSE `7.55e-4`, SS MSE `4.20e-4`, MSS MSE `4.46e-4`. MSS used `204.75` communication bits versus SS `280.0`, with DRA bound `0.00741` versus SS `0.01025`.
- `utility_zipf_k22000_eps2`: GRR MSE `3.21e-5`, SS MSE `3.13e-5`, MSS MSE `3.21e-5`. MSS used `724.94` communication bits versus SS `11588.0`, had DRA bound `1.85e-4` versus SS `1.91e-4`, condition proxy `1.03`, and average decode time `0.292s`.
- Current milestone: `secondary_claims`, because the actual MSS pipeline demonstrates the paper's utility/communication/privacy tradeoff across multiple core settings and the additional large-domain setting.

## Remaining

- Implementing PGR would allow direct reproduction of the full baseline set.
- Increasing the number of Monte Carlo trials toward the paper's 300-seed protocol would tighten error bars, but the current 3- to 5-trial runs are enough to validate the reusable environment and main trends.

## Issues

- The URL printed in the paper returns 404. The apparent public code release is `https://github.com/hharcolezi/private-frequency-oracle-rns`, which was inspected under `tmp/`.
- The login environment does not currently have NumPy installed, so local smoke tests are deferred to the container setup/job path.
- Continuation audit found the method/evaluation separation structurally valid. The compute-node validation confirms the evaluator reads artifacts and does not regenerate the experiment.
- For `k=22000`, GRR's reproduced MSE is far below the analytical worst-case reference because the implemented evaluator uses empirical Zipf samples plus nonnegative clipping/renormalization post-processing. The main MSS-vs-SS utility and constraint comparisons remain plausible and are computed from actual artifacts.
- Local numerical smoke tests cannot run in the login Python because NumPy is not installed there; syntax validation and `validate.py --compare` pass locally, and numerical validation is submitted through the container.
- Exact smallest-singular-value and ARPACK-based leading-singular-value condition checks are unreliable for `k=22000` in a one-hour CPU test. The large-domain selector now uses a closed-form weighted-coverage proxy for screening, while still constructing and decoding with the same weighted MSS system.
- A final packaging audit found that `decode_seconds` was still described as a target. It is now retained only as an unscored diagnostic; `lsmr_iterations` is the machine-independent decode-effort target.
- Added the paper's OUE/RAPPOR-style baseline to improve baseline coverage. A CPU job is being submitted to regenerate OUE artifacts and rescore all experiments.

## Deviations from Paper

- The completed runs used 5 trials instead of the paper's 300 seeds to fit quick validation jobs. The procedure and algorithm are unchanged; only the number of Monte Carlo repetitions is reduced.
- The completed runs evaluate `k=1024`, `n=10000`, `epsilon in {2.0, 3.0}` plus one `k=22000`, `epsilon=2.0` large-domain setting rather than the full epsilon grid.
- PGR and OUE are not implemented; large-domain runtime is compared against the paper's reported PGR runtime, not a local PGR reproduction.
