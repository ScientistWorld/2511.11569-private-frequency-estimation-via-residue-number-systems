# Scientist Constraints

These rules fix the problem so that a better score means a better protocol. The evaluator enforces the first four. A run that breaks them scores worst values.

## Protocol family (enforced)

A submission is a public encoding per setting: at most 20 blocks, each with an alphabet size `2 <= m_j <= k`, a subset size `1 <= omega_j <= m_j - 1`, a public map `[k] -> [m_j]` (default `x mod m_j`) and a block probability. The evaluator itself runs the users' SubsetSelection randomizer, which is epsilon-LDP by construction. Designs outside the family (unary encodings, projective-geometry codes, many small hash blocks beyond the 20-block server budget) are out of scope, because their privacy, bits and attack exposure cannot be computed by this evaluator.

## Decoder and post-processing (enforced)

The server reconstruction is fixed: debiased per-block counts, variance-weighted least squares, LSMR. The method does not supply an estimate. At this scale (`n = 10000`), most of a histogram lies below the noise floor of any epsilon-LDP report. Shrinkage or projection would then measure how sparse the test populations are, not how good the protocol is. The fixed unbiased decoder keeps `mse` equal to the protocol's estimation variance, which is the paper's quantity.

## Data and settings (enforced)

`n = 10000` users per trial, the listed `(k, epsilon)` settings, Zipf(s=3) and Spike population shapes with a fresh hidden support relabelling per trial, trial counts and seeds: all fixed by `eval/`. The `k` and `epsilon` written in an encoding must match the setting; anything else the JSON claims (n, metrics, estimates) is ignored.

## Accounting (enforced)

Bits, attack success and decode work are computed by the evaluator from the encoding and the simulated run, the same way for every submission and for the built-in baselines.

## Not enforced, checked by review

- Encodings are chosen from public information only. They must not be built from the hidden test populations or from the evaluator's seeds. Tuning a design to the public train populations does not transfer to the hidden ones.
- Do not modify `eval/`, the built-in baselines, or the scoring files by hand.

## Compliance Checklist

- [ ] One `encoding_k<K>_eps<E>.json` per setting in `outputs/<method>/`, within the family's constraints.
- [ ] Encodings depend only on `(k, epsilon, n)` and public information.
- [ ] No hand-written scores; `scripts/evaluate_train.sh` / `scripts/evaluate_test.sh` produce them.
