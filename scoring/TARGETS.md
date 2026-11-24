# Evaluation Targets

The paper claims a multi-constraint trade-off for single-message LDP frequency estimation: estimation error close to the near-optimal SubsetSelection (SS), with shorter messages than SS, low single-report attack success, and practical server decoding. Every target below is scored in all six experiments (`utility_zipf_k1024_eps1`, `utility_zipf_k1024_eps2`, `utility_spike_k1024_eps2`, `utility_zipf_k1024_eps3`, `utility_spike_k1024_eps3`, `utility_zipf_k22000_eps2`). Each experiment averages over several domain sizes within 15% of the paper's `k` (hidden ones in the test). The evaluator computes every number from the reports it simulates for the design the submission's `design(k, epsilon, n)` returns on each instance.

## Primary: log10_mse

Histogram accuracy under epsilon-LDP.

- **Metric:** `log10_mse` = log10 of `(1/k)||f_hat - f||^2` against each trial's empirical histogram, averaged over trials, then averaged over instances; lower is better. Coefficient 1.0. On the log scale an improvement is a log-ratio of MSEs (the paper's comparison: MSS within 1.3x of SS, i.e. within 0.114). A few failed or far-off attempts therefore cannot swamp the differences between good designs.
- **Comparisons:** built-in `ss` (near-optimal, the paper's accuracy target) and `grr` (far worse at these domain sizes).
- **Run:** `n = 10000` users per trial from Zipf(s=3) or Spike with a hidden support relabelling; canonical unbiased weighted least-squares decoder; no post-processing. The design must identify the histogram (the decoder recovers noiseless reports of a random histogram to 1e-4), in every trial.

## Constraint: communication_bits

Accuracy must not be bought with bandwidth.

- **Metric:** `communication_bits` = `ceil(log2 #blocks) + sum_j P(j) ceil(log2 C(m_j, omega_j))` (paper Eq. 2); lower is better. Coefficient 0.5.
- **Comparisons:** `ss` (paper: MSS uses about half of SS's bits) and `grr` (`ceil(log2 k)`, the floor).

## Constraint: attack_success

A single report must stay hard to invert.

- **Metric:** `attack_success` = exact success probability of the Bayes-optimal one-report attacker with a uniform prior (paper App. B, Eq. 13, for arbitrary block maps); lower is better. Coefficient 0.5 (the paper lists attackability as one of its four axes and claims the lowest attack success as a headline result).
- **Comparisons:** `grr` (the epsilon-LDP ceiling `e^eps / (e^eps + k - 1)`), `ss`.

## Secondary: decode_work

Server reconstruction must stay practical as the domain grows (paper Table 1 cost model; replaces wall-clock time).

- **Metric:** `decode_work` = report items aggregated + `2 * nnz(design)` per LSMR iteration, per trial; lower is better. Coefficient 0.1.
- **Comparisons:** `ss`, `grr`. A poorly conditioned design needs many iterations, so this target also measures how well-conditioned a design is.

## Failure

A missing `design.py`, an exception, an invalid or non-identifying design, or an exhausted CPU budget on any instance fails the experiment. Every metric then records its worst value (`log10_mse` = log10 of twice GRR's variance, `communication_bits` = k + 5, `attack_success` = the epsilon-LDP ceiling, `decode_work` = the largest admissible), averaged over the instances. Valid values are clipped to the same bounds.
