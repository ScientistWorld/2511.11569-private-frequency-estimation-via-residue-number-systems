# Paper's Method

## Key Contribution

ModularSubsetSelection (MSS) is a single-message epsilon-LDP frequency oracle for arbitrary finite domains. Its design is modular: residue-number encoding on the user side, a sparse weighted least-squares reconstruction on the server. The goal is a small constant-factor loss in error in exchange for shorter messages and efficient sparse decoding.

## Approach

MSS represents each value `x` by its residues modulo pairwise-coprime primes `m_0..m_{l-1}`, with `prod m_j >= k` (CRT injectivity) and `sum (m_j - 1) >= k` (full rank). Each user samples one modulus index uniformly and reports SubsetSelection over `[m_J]` around `x mod m_J`, with `omega_j = round(m_j / (e^eps + 1))` and the full budget epsilon. The server debiases each block's counts, stacks the CRT design matrix with variance-optimal row weights, and solves the least-squares problem with LSMR.

The moduli are chosen offline (paper Appendix A). For each `l = 2..20`, the procedure draws random primes from a band around `k/l` and bumps them until coverage and rank hold. It keeps the first tuple whose weighted design has condition number at most 10, and finally picks the `l` with the smallest analytical MSE (Eq. 3).

In this gym the randomizer and the decoder run inside the evaluator. `method/mss.py` implements the selection procedure with the paper's defaults (`l_max = 20`, `kappa_max = 10`, `beta = 20`, 1000 trials, seed 42) as `design(k, epsilon, n)`. `scripts/method.sh` installs it as `outputs/mss/design.py`, and the evaluators call it on every instance they score. It uses the paper's stated criterion, the true condition number of the weighted design. The authors' released code screens tuples with the ratio of the two largest singular values, which accepts almost any tuple.

## Main Claims

- **Primary:** MSE close to SS/PGR/OUE (within 1.3x) and far below GRR.
- **Primary constraint:** fewer bits per user than SS (about half).
- **Constraint:** low single-report reconstruction attack success; the paper claims the lowest among the evaluated protocols.
- **Secondary:** decoding much faster than PGR, with a well-conditioned design (`cond(A_w) <= 10`).
