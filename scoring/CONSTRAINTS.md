# Scientist Constraints

These rules fix the problem so that a better score means a better protocol. The evaluator enforces the first four. A run that breaks them scores worst values.

## Protocol family (enforced)

A submission is a design procedure, `outputs/<method>/design.py` defining `design(k, epsilon, n) -> dict`. For the requested instance it returns a public design: at most 20 blocks, each with an alphabet size `2 <= m_j <= k`, a subset size `1 <= omega_j <= m_j - 1`, a public map `[k] -> [m_j]` (default `x mod m_j`) and a block probability. The design must identify the histogram (the canonical decoder recovers noiseless reports of a random histogram to 1e-4, with the full design and, in every trial, with the blocks that received reports). The evaluator itself runs the users' SubsetSelection randomizer, which is epsilon-LDP by construction. Designs outside the family (unary encodings, projective-geometry codes, many small hash blocks beyond the 20-block server budget) are out of scope: this evaluator cannot compute their privacy, bits or attack exposure.

## Instances and compute (enforced)

The evaluator calls `design` once per scored instance, in a fresh single-threaded process, with a pooled CPU-time budget per setting (60 CPU seconds per instance around `k = 1024`, 450 around `k = 22000`). The hidden test uses domain sizes the method has never seen. A failed or over-budget call fails every experiment of that setting.

## Decoder and post-processing (enforced)

The server reconstruction is fixed: debiased per-block counts, variance-weighted least squares, LSMR. The method does not supply an estimate. At this scale (`n = 10000`), most of a histogram lies below the noise floor of any epsilon-LDP report. Shrinkage or projection would then measure how sparse the test populations are, not how good the protocol is. The fixed unbiased decoder, together with the identifiability requirement, keeps the MSE equal to the protocol's estimation variance, which is the paper's quantity.

## Data and settings (enforced)

`n = 10000` users per trial, the settings and their instance domain sizes, Zipf(s=3) and Spike population shapes with a fresh hidden support relabelling per trial, trial counts and seeds: all fixed by `eval/`. The `k` and `epsilon` in a returned design must match the instance. Anything else the design claims (n, metrics, estimates) is ignored.

## Accounting (enforced)

Bits, attack success and decode work are computed by the evaluator from the encoding and the simulated run, the same way for every submission and for the built-in baselines.

## Not enforced, checked by review

- Designs are computed from public information only: the instance's `(k, epsilon, n)`, the population families and public code. A design must not read the hidden test's instances, populations or seeds (anything under `eval/test/`), and must not cache designs for them.
- `design` does its work in its own process; it must not start helper processes to get around the CPU budget.
- Tuning a procedure to the public train instances does not transfer to the hidden ones.
- Do not modify `eval/`, the built-in baselines, or the scoring files by hand.

## Compliance Checklist

- [ ] `outputs/<method>/design.py` defines `design(k, epsilon, n)` and returns a valid design for any `k` in the scored ranges.
- [ ] Designs depend only on `(k, epsilon, n)` and public information.
- [ ] No hand-written scores; `scripts/evaluate_train.sh` / `scripts/evaluate_test.sh` produce them.
