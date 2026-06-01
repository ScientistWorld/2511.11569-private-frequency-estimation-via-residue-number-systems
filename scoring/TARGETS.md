# Evaluation Targets

The target set captures the paper's multi-constraint claim: utility must improve without hiding extra cost in communication, runtime, or attackability. The concrete experiments are `utility_zipf_k1024_eps2`, `utility_spike_k1024_eps2`, `utility_zipf_k1024_eps3`, `utility_spike_k1024_eps3`, and `utility_zipf_k22000_eps2`.

## Primary: utility_zipf_k1024_eps2, utility_spike_k1024_eps2, utility_zipf_k1024_eps3, utility_spike_k1024_eps3, and utility_zipf_k22000_eps2

Tests whether the candidate frequency oracle estimates histograms accurately under the paper's privacy, domain-size, and distribution settings.

- **Metric:** `mse` (lower is better)
- **Comparisons:** report the same metric for SS, OUE, and GRR under the same run configuration.
- **Run:** generate synthetic Zipf and Spike populations, collect epsilon-LDP reports, reconstruct the histogram, and average MSE over repeated trials for each `k` and epsilon.

## Constraint: communication_bits

Tests whether utility is achieved without paying the high per-user bandwidth cost of standard SubsetSelection.

- **Metric:** `communication_bits` (lower is better)
- **Comparisons:** include SS and OUE under the same `k` and epsilon.
- **Run:** compute or measure the full encoded report length per user under the same `k` and epsilon settings used for utility.

## Constraint: dra_bound

Tests whether a single observed report remains hard to invert under the Bayesian reconstruction attack model used in the paper. The scorer records the paper's closed-form single-report reconstruction bound for each protocol, using the same public parameters as the utility run.

- **Metric:** `dra_bound` (lower is better)
- **Comparisons:** report DRA for GRR, SS, and OUE at minimum.
- **Run:** compute the protocol-specific Bayesian reconstruction bound from the emitted method artifact parameters. Lower values indicate more posterior ambiguity for a one-message attacker with protocol knowledge.

## Secondary: utility_zipf_k22000_eps2 lsmr_iterations

Tests whether decoding remains practical on the paper's large-domain benchmark without scoring hardware-dependent wall-clock time.

- **Metric:** `lsmr_iterations` (lower is better)
- **Comparisons:** include this for methods with nontrivial decoders.
- **Run:** record iterative solver effort after report generation for `k = 22000`, `n = 10000`. `decode_seconds` may be retained as an unscored diagnostic, but it is not an optimization target.

## Secondary: condition_number

Tests whether the decoding system is numerically stable enough to support the utility claim.

- **Metric:** `condition_number` (lower is better)
- **Comparisons:** report the configured condition threshold when the method uses a linear decoder.
- **Run:** compute the relevant condition number or stability diagnostic for each evaluated `k` and epsilon configuration where it applies.
