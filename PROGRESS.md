# Progress

## What Works

- Implemented the paper's core ModularSubsetSelection algorithm: RNS prime moduli selection, one randomly chosen residue block per user, SubsetSelection perturbation, variance-weighted sparse design matrix, and LSMR decoding.
- Implemented GRR and SS baselines plus synthetic Zipf and Spike data generation.
- Added reusable evaluation that reads output artifacts from `outputs/*.json` and writes `scoring/scores.json`.

## Results

- Compute job `7e204ce2-1e5` completed successfully and `python validate.py --compare` passed.
- `utility_zipf_k1024_eps2`: GRR MSE `6.32e-4`, SS MSE `4.14e-4`, MSS MSE `4.85e-4`. MSS used `300.67` communication bits versus SS `535.0`, and had DRA bound `0.00302` versus SS `0.00410` and GRR `0.00717`.
- `utility_spike_k1024_eps2`: GRR MSE `8.91e-4`, SS MSE `5.86e-4`, MSS MSE `6.88e-4`. MSS again used `300.67` communication bits versus SS `535.0`, with DRA bound `0.00302`.
- Current milestone: `core_claim`, because the actual MSS pipeline demonstrates the paper's utility/communication/privacy tradeoff on the minimum synthetic setting.

## Remaining

- Expand to more privacy settings. The next job adds `epsilon=3.0` for both Zipf and Spike to test the claim beyond the minimum setting.
- A larger `k=22000` reproduction remains possible but is lower priority than validating the epsilon sweep at the current domain size.

## Issues

- The URL printed in the paper returns 404. The apparent public code release is `https://github.com/hharcolezi/private-frequency-oracle-rns`, which was inspected under `tmp/`.
- The login environment does not currently have NumPy installed, so local smoke tests are deferred to the container setup/job path.
- Continuation audit found the method/evaluation separation structurally valid. The compute-node validation confirms the evaluator reads artifacts and does not regenerate the experiment.

## Deviations from Paper

- The completed core-claim run used 5 trials instead of the paper's 300 seeds to fit a quick validation job. The procedure and algorithm are unchanged; only the number of Monte Carlo repetitions is reduced.
- The completed run evaluates `k=1024`, `n=10000`, `epsilon=2.0` rather than the full epsilon grid and `k=22000`. The next run adds `epsilon=3.0`.
