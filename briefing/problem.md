# Problem Definition

This benchmark is about locally differentially private frequency estimation. There are `n` users, each holding one private categorical value in a finite domain `[k]`. Each user must send an epsilon-LDP randomized report to an untrusted server, and the server must estimate the full population histogram.

Do not assume any particular encoding, algebraic construction, or decoder here. A future scientist should be able to solve the same problem with a different valid LDP frequency-oracle design.

## Research Question

Can a single-message local-DP frequency oracle estimate large-domain histograms accurately while keeping client communication small, server decoding practical, and single-report reconstruction risk low?

## Why It Matters

Federated telemetry and analytics often need population statistics without collecting raw user values. A useful solution must be accurate, bandwidth-efficient on clients, scalable on the server, and resistant to inference from any one user's randomized report.

## Success Criteria

A successful system should:

- satisfy the requested epsilon-LDP guarantee for every user report;
- achieve low histogram mean squared error across privacy levels, domain sizes, and non-uniform input distributions;
- use fewer client communication bits than high-utility subset-based baselines where possible;
- avoid excessive server decoding time for large domains;
- keep Bayesian single-message data reconstruction attack success low.
