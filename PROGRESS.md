# Progress

## What Works

- Implemented the paper's core ModularSubsetSelection algorithm: RNS prime moduli selection, one randomly chosen residue block per user, SubsetSelection perturbation, variance-weighted sparse design matrix, and LSMR decoding.
- Implemented GRR and SS baselines plus synthetic Zipf and Spike data generation.
- Added reusable evaluation that reads output artifacts from `outputs/*.json` and writes `scoring/scores.json`.

## Results

- Compute job `7e204ce2-1e5` completed successfully and `python validate.py --compare` passed.
- `utility_zipf_k1024_eps2`: GRR MSE `6.32e-4`, SS MSE `4.14e-4`, MSS MSE `4.85e-4`. MSS used `300.67` communication bits versus SS `535.0`, and had DRA bound `0.00302` versus SS `0.00410` and GRR `0.00717`.
- `utility_spike_k1024_eps2`: GRR MSE `8.91e-4`, SS MSE `5.86e-4`, MSS MSE `6.88e-4`. MSS again used `300.67` communication bits versus SS `535.0`, with DRA bound `0.00302`.
- Compute job `88a60cef-927` completed successfully and `python validate.py --compare` passed on the expanded epsilon sweep.
- `utility_zipf_k1024_eps3`: GRR MSE `5.31e-4`, SS MSE `2.96e-4`, MSS MSE `3.73e-4`. MSS used `157.33` communication bits versus SS `280.0`, and had DRA bound `0.00751` versus SS `0.01025` and GRR `0.01926`.
- `utility_spike_k1024_eps3`: GRR MSE `7.55e-4`, SS MSE `4.20e-4`, MSS MSE `5.27e-4`. MSS used `157.33` communication bits versus SS `280.0`, with the same DRA reduction.
- Current milestone: `core_claim_plus`, because the actual MSS pipeline demonstrates the paper's utility/communication/privacy tradeoff across two distributions and two privacy settings.
- Next submitted job targets `utility_zipf_k22000_eps2`, the paper's large-domain runtime setting, to strengthen the secondary decoding claim.

## Remaining

- The submitted large-domain job should add `k=22000` Zipf results and runtime evidence.
- Increasing the number of Monte Carlo trials toward the paper's 300-seed protocol would tighten error bars, but the current 5-trial runs are enough to validate the reusable environment and core trend.

## Issues

- The URL printed in the paper returns 404. The apparent public code release is `https://github.com/hharcolezi/private-frequency-oracle-rns`, which was inspected under `tmp/`.
- The login environment does not currently have NumPy installed, so local smoke tests are deferred to the container setup/job path.
- Continuation audit found the method/evaluation separation structurally valid. The compute-node validation confirms the evaluator reads artifacts and does not regenerate the experiment.

## Deviations from Paper

- The completed runs used 5 trials instead of the paper's 300 seeds to fit quick validation jobs. The procedure and algorithm are unchanged; only the number of Monte Carlo repetitions is reduced.
- The completed runs evaluate `k=1024`, `n=10000`, `epsilon in {2.0, 3.0}` rather than the full epsilon grid and `k=22000`.
