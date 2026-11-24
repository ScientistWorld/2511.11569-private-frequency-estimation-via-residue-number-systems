# Evaluation

The evaluation is method-agnostic within the protocol family of `problem.md`. The evaluator plays both the users and the server, so every scored number is computed from reports it generates itself.

## What a submission provides

A submission is a directory `outputs/<method>/` with one JSON file per setting, `encoding_k<K>_eps<E>.json`. The settings are `k1024_eps1`, `k1024_eps2`, `k1024_eps3` and `k22000_eps2`. Each file contains:

```json
{"k": 1024, "epsilon": 2.0,
 "blocks": [{"m": 541, "omega": 64}, {"m": 631, "omega": 75}],
 "block_prob": [0.5, 0.5],
 "maps_file": "maps_k1024_eps2.npy"}
```

`block_prob` is optional (default uniform). `maps_file` is optional: an integer `.npy` array of shape `(blocks, k)` inside the submission directory, giving `h_j(x)`. Without it, `h_j(x) = x mod m_j`. Constraints: at most 20 blocks, `2 <= m_j <= k`, `1 <= omega_j <= m_j - 1`, probabilities `> 0` that sum to 1, map values in `[0, m_j)`, and `k` / `epsilon` equal to the setting. Other keys are ignored. A missing file or a violated constraint fails that experiment: every metric gets its worst value.

Every subdirectory of `outputs/` is scored. The names `ss` and `grr` are reserved for the built-in baselines.

## What the evaluator does per trial

1. Draws `n = 10000` users from the experiment's population. The population's shape is the paper's (Zipf with exponent 3, or Spike: all users hold one value), but its support is relabelled by a fresh random permutation each trial, so which values are popular is unknown in advance.
2. For each user: samples the block, applies the block map and runs SubsetSelection with the setting's epsilon.
3. Aggregates the reports per block, debiases them, and reconstructs `f_hat` by variance-weighted least squares (LSMR, tolerance 1e-8, at most 2000 iterations). No post-processing.

## Metrics (all lower is better)

- **`mse`** (primary): `(1/k) ||f_hat - f||^2` against the trial's empirical histogram, averaged over trials.
- **`communication_bits`**: `ceil(log2 #blocks) + sum_j P(block j) * ceil(log2 C(m_j, omega_j))`.
- **`attack_success`**: exact success probability of the Bayes-optimal attacker that sees one report, knows the protocol, and assumes a uniform prior over `[k]`, averaged over a uniformly random true value.
- **`decode_work`**: server work per trial: report items aggregated plus `2 * nnz(design)` per LSMR iteration. It is an operation count, independent of hardware. Wall-clock time is not measured.

## Baselines

`ss` (SubsetSelection over the whole domain, `omega = round(k / (e^eps + 1))`) and `grr` (randomized response, `omega = 1`) are scored in every run from encodings fixed inside `eval/`.

## Slices

`scripts/evaluate_train.sh` (and `scripts/evaluate.sh`) score on public populations; `scripts/evaluate_test.sh` scores on hidden ones, with more trials. The hidden test runs only the evaluator; it never runs method code. An honest design scores alike on both. A design tuned to the particular public populations does not transfer.

## Experiments and weights

| experiment | population | k | epsilon | weight |
|---|---|---|---|---|
| `utility_zipf_k1024_eps1` | Zipf s=3 | 1024 | 1 | 0.15 |
| `utility_zipf_k1024_eps2` | Zipf s=3 | 1024 | 2 | 0.15 |
| `utility_spike_k1024_eps2` | Spike | 1024 | 2 | 0.15 |
| `utility_zipf_k1024_eps3` | Zipf s=3 | 1024 | 3 | 0.15 |
| `utility_spike_k1024_eps3` | Spike | 1024 | 3 | 0.15 |
| `utility_zipf_k22000_eps2` | Zipf s=3 | 22000 | 2 | 0.25 |

Metric coefficients (`scoring/reference.json`): mse 1.0, communication_bits 0.5, attack_success 0.25, decode_work 0.1.
