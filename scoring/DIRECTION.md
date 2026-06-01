# Research Direction

## Research Problem

This benchmark asks how to design locally differentially private frequency oracles for large categorical domains under multiple simultaneous constraints. The goal is not merely to reduce histogram error; a valid improvement must also respect client communication limits, practical server decoding, and resistance to single-report reconstruction attacks.

## Core Contribution Area

The paper contributes a new single-message LDP frequency-estimation protocol and decoder that improve the utility, bandwidth, computation, and attackability trade-off. Future work should stay in this same contribution area: better local randomization and reconstruction strategies for categorical histogram estimation under the same local-DP reporting model.

## Approach Scope

In-bounds improvements may change the local randomizer, message encoding, public parameter selection, decoder, numerical solver, or analytical tuning strategy. They may also introduce alternative structured encodings or post-processing, provided the method remains a single-message epsilon-LDP frequency oracle evaluated on the same histogram-estimation task.

The scientist may optimize for a different point on the trade-off curve, but the final scoring must still report both benefit and constraint metrics: MSE, communication, DRA, and any measurable runtime or stability diagnostics.

## Out of Bounds

- Switching to central DP, shuffle DP, secure aggregation, or any trusted-server protocol.
- Giving the server raw user values, non-private sketches, or external side information about individuals.
- Using multiple user reports or interactive rounds without treating that as a different communication and privacy model.
- Solving a different task such as heavy hitters only, set membership, classification, or distribution testing instead of full histogram frequency estimation.
- Reporting only utility gains while omitting communication, attackability, or runtime costs.
- Weakening the reconstruction attacker or changing the prior/attack protocol to make DRA look better.
