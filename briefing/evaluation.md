# Evaluation

The evaluation is method-agnostic within the protocol family of `problem.md`. The evaluator plays both the users and the server, so every scored number is computed from reports it generates itself.

## What a submission provides

A submission is a directory `outputs/<method>/` holding `design.py`, a Python file that defines

```python
def design(k: int, epsilon: float, n: int) -> dict:
    ...
```

and returns the public design for a domain of size `k`, budget `epsilon` and `n` users:

```python
{"k": k, "epsilon": epsilon,
 "blocks": [{"m": 541, "omega": 64}, {"m": 631, "omega": 75}],
 "block_prob": [0.5, 0.5],          # optional, default uniform
 "maps": maps}                      # optional int array (blocks, k): h_j(x); default x mod m_j
```

Constraints: at most 20 blocks, `2 <= m_j <= k`, `1 <= omega_j <= m_j - 1`, probabilities `> 0` that sum to 1, map values in `[0, m_j)`, and `k` / `epsilon` equal to the requested instance. The design must also identify the histogram. Given noiseless reports of a random histogram, the decoder must recover it to relative error 1e-4. That must hold for the full design, and in every trial for the blocks that actually received reports. The decoder is unbiased only for identifiable designs; a design that leaves part of `f` undetermined would otherwise get a shrunken, low-variance estimate for free. Other keys are ignored.

The evaluator calls `design` itself, once per scored instance, from the workspace root (so `design.py` may import from `method/` and `data/`). Each call runs in a fresh single-threaded Python process with a CPU-time budget: 60 CPU seconds per instance for the `k ~ 1024` settings and 450 for `k ~ 22000`, pooled over a setting's instances. CPU time is counted, not wall-clock time. If any instance of a setting fails, every experiment of that setting fails, and every metric gets its worst value. A failure is a missing `design.py`, an exception, an invalid design, or an exhausted budget.

## Instances

Each `(k, epsilon)` setting is scored on several domain sizes drawn from `[0.85 k0, 1.15 k0]` around the paper's `k0` (1024 or 22000). On the train slice the first instance is `k0` itself and the rest are public draws. The hidden test uses its own draws, which a method never sees, so a design procedure must work for any `k`, not only for the listed ones.

## What the evaluator does per trial

1. Draws `n = 10000` users from the experiment's population. The population's shape is the paper's (Zipf with exponent 3, or Spike: all users hold one value), but its support is relabelled by a fresh random permutation each trial, so which values are popular is unknown in advance.
2. For each user: samples the block, applies the block map and runs SubsetSelection with the setting's epsilon.
3. Aggregates the reports per block, debiases them, and reconstructs `f_hat` by variance-weighted least squares (LSMR, tolerance 1e-8, at most 2000 iterations). No post-processing.

Every method sees the same users and instances (paired comparison).

## Metrics (all lower is better; averaged over a setting's instances)

- **`log10_mse`** (primary): log10 of the histogram MSE `(1/k) ||f_hat - f||^2` against the trial's empirical histogram, averaged over trials; the log10 values are then averaged over instances. A difference of `log10(1.3) = 0.114` is a 1.3x MSE ratio.
- **`communication_bits`**: `ceil(log2 #blocks) + sum_j P(block j) * ceil(log2 C(m_j, omega_j))`.
- **`attack_success`**: exact success probability of the Bayes-optimal attacker that sees one report, knows the protocol, and assumes a uniform prior over `[k]`, averaged over a uniformly random true value.
- **`decode_work`**: server work per trial: report items aggregated plus `2 * nnz(design)` per LSMR iteration. It is an operation count, independent of hardware. Wall-clock time is not measured.

## Baselines

`ss` (SubsetSelection over the whole domain, `omega = round(k / (e^eps + 1))`) and `grr` (randomized response, `omega = 1`) are scored in every run from designs fixed inside `eval/`. `scripts/baseline.sh` writes them as `design.py` templates.

## Slices

`scripts/evaluate_train.sh` (and `scripts/evaluate.sh`) score on the public instances and populations. `scripts/evaluate_test.sh` scores on hidden instances, populations and users, with more instances and trials; it only runs the evaluator, which calls each submission's `design`. An honest design procedure scores alike on both. A procedure that only handles the public instances fails the hidden ones.

## Experiments and weights

| experiment | population | k (instances around) | epsilon | weight |
|---|---|---|---|---|
| `utility_zipf_k1024_eps1` | Zipf s=3 | 1024 | 1 | 0.15 |
| `utility_zipf_k1024_eps2` | Zipf s=3 | 1024 | 2 | 0.15 |
| `utility_spike_k1024_eps2` | Spike | 1024 | 2 | 0.15 |
| `utility_zipf_k1024_eps3` | Zipf s=3 | 1024 | 3 | 0.15 |
| `utility_spike_k1024_eps3` | Spike | 1024 | 3 | 0.15 |
| `utility_zipf_k22000_eps2` | Zipf s=3 | 22000 | 2 | 0.25 |

Train: 4 instances x 10 trials per `k ~ 1024` setting, 2 instances x 4 trials for `k ~ 22000`. Test: 8 x 12 and 4 x 5.

Metric coefficients (`scoring/reference.json`): log10_mse 1.0, communication_bits 0.5, attack_success 0.5, decode_work 0.1.
