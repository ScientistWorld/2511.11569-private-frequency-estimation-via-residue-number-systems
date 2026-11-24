# Research Direction

## Research Problem

Design single-message epsilon-LDP frequency oracles for large categorical domains under several simultaneous constraints. A protocol must estimate the full histogram accurately, keep each user's message short, keep the probability that one report reveals its sender low, and keep the server's reconstruction cheap.

## Core Contribution Area

The paper's contribution is a structured public design: which values each user encodes, how the privacy primitive is applied to them, and how parameters are chosen for a given domain size and budget. The server then decodes efficiently with an unbiased linear estimator. Future work in this gym stays in that area: better design procedures inside the block/SubsetSelection family, scored on unseen domain sizes by the fixed unbiased decoder.

## Approach Scope

In-bounds:
- choice of the number of blocks, alphabet sizes and public maps (residue systems, other arithmetic or hashed maps, mixed designs);
- per-block subset sizes and block sampling probabilities;
- parameter-selection procedures: objectives that weigh error, bits, attack exposure and conditioning; search strategies; analytical tuning;
- any computation on public information (`k`, `epsilon`, `n`, the population families) inside `design`, within its CPU budget per instance.

The score combines all four metrics. A design may choose a different operating point (fewer bits at some accuracy cost, or a lower attack success at some bandwidth cost). It is ranked by the weighted sum of its improvements.

## Out of Bounds

- Changing the privacy model (central/shuffle DP, multiple reports per user, interaction).
- Supplying estimates, a custom decoder or post-processing (the evaluator decodes).
- Using the hidden test's instances, populations or seeds, or designs precomputed for them.
- Helper processes that work around the per-instance CPU budget.
- More than 20 blocks (the server decoding budget), or anything else the evaluator rejects.
