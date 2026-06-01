# Paper's Method

## Key Contribution

The paper introduces ModularSubsetSelection (MSS), a single-message epsilon-LDP frequency oracle for estimating histograms over arbitrary finite domains. The contribution is a modular divide-and-conquer protocol that trades a small constant-factor utility cost for lower client communication, efficient sparse decoding, and reduced single-report attackability.

## Approach

MSS represents each domain value by residues under a tuple of pairwise-coprime moduli. Each user samples one modulus index uniformly, computes the corresponding residue, and applies SubsetSelection over that smaller residue domain using the full privacy budget. The report contains the sampled modulus index and the noisy subset.

The server aggregates noisy subset counts per modulus, debiases each residue histogram with the SubsetSelection inclusion probabilities, builds a CRT-derived sparse design matrix, and solves a variance-weighted least-squares problem, typically with LSMR and optional ridge regularization. Moduli are selected offline to satisfy CRT coverage, full-rank requirements, and a target condition number for the weighted design matrix.

## Main Claims

- **Primary:** MSS achieves histogram MSE close to near-optimal frequency oracles such as SS/PGR/OUE and far below GRR in the evaluated regimes.
- **Primary constraint:** MSS uses fewer per-user communication bits than standard SS.
- **Primary constraint:** MSS has lower empirical Bayesian data reconstruction attack success than the evaluated LDP protocols.
- **Secondary:** MSS decodes faster than PGR in the paper's large-domain runtime comparison.
- **Secondary:** The modulus-selection procedure keeps the weighted design matrix sufficiently well conditioned, supporting the theoretical MSE bound.
