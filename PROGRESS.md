# Progress

## What Works

- Implemented the paper's core ModularSubsetSelection algorithm: RNS prime moduli selection, one randomly chosen residue block per user, SubsetSelection perturbation, variance-weighted sparse design matrix, and LSMR decoding.
- Implemented GRR and SS baselines plus synthetic Zipf and Spike data generation.
- Added reusable evaluation that reads output artifacts from `outputs/*.json` and writes `scoring/scores.json`.

## Results

- Pending compute-node run. The first submitted job will run `k=1024`, `n=10000`, `epsilon=2.0`, Zipf and Spike distributions, with GRR, SS, and MSS.

## Remaining

- Run the first end-to-end job and compare MSS against SS/GRR on MSE, communication bits, and DRA bound.
- If the core setting supports the claim, expand to more epsilons or the `k=22000` setting.

## Issues

- The URL printed in the paper returns 404. The apparent public code release is `https://github.com/hharcolezi/private-frequency-oracle-rns`, which was inspected under `tmp/`.
- The login environment does not currently have NumPy installed, so local smoke tests are deferred to the container setup/job path.
- Continuation audit found the method/evaluation separation structurally valid and `reference.json` passes `validate.py --reference-only`; no reproduced `scores.json` exists yet.

## Deviations from Paper

- The first reproduction run uses 5 trials instead of the paper's 300 seeds to fit a quick validation job. The procedure and algorithm are unchanged; only the number of Monte Carlo repetitions is reduced.
- The first run evaluates `k=1024`, `n=10000`, `epsilon=2.0` rather than the full epsilon grid and `k=22000`. This is an initial core-claim setting before scaling up.
