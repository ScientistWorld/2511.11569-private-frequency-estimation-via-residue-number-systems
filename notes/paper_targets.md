# Paper Targets: 2511.11569

## Core Claim

ModularSubsetSelection is intended to occupy a better operating point for single-message LDP frequency estimation: MSE close to SS/PGR/OUE and far better than GRR, lower communication than SS, faster decoding than PGR, and lower single-report DRA success than evaluated baselines.

## Main Experimental Conditions

- Synthetic distributions: Zipf with `s = 3` and Spike.
- Main utility: `n = 10000`, `k = 1024` and `k = 22000`, epsilon grid `0.5, 1.0, ..., 5.0`, averaged over many trials in the paper.
- Communication: compare per-user bits for MSS versus SS across epsilon for `k = 1024` and `k = 22000`.
- Runtime: compare server decoding against PGR at `k = 22000`, `n = 10000`, and epsilon values from `2.0` to `5.0`.
- Attackability: empirical DRA on Zipf and Spike, especially `k = 100` and `k = 1024`, under the single-message Bayesian attacker.

## Scoring Experiments To Mirror

- `utility_mse_vs_baselines`: MSE for candidate method plus SS and GRR, with PGR/OUE included if available.
- `communication_bits_vs_ss`: full per-user report bits and ratio to SS.
- `dra_attackability`: empirical single-report reconstruction success versus GRR/SS and other available baselines.
- `server_runtime_vs_pgr`: decoding wall time and speedup versus PGR when implemented.
- `conditioning_sanity`: condition number or comparable stability diagnostic when applicable.

## Milestone Implication

`core_claim` requires at least utility, communication, and DRA measurements. Runtime and conditioning strengthen the reproduction and support higher milestones when implemented consistently.
