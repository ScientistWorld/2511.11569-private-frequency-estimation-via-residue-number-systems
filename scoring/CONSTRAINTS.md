# Scientist Constraints

These constraints define what must stay fixed when a future scientist tries to improve the benchmark scores. They block trivial improvements that change the problem instead of improving the LDP frequency-estimation method.

## Privacy Model

The method must be a local differential privacy frequency oracle. Each user randomizes their own value before the server sees it, and every report must satisfy the same epsilon-LDP guarantee used in the evaluation. Do not use a trusted curator, secure aggregation, shuffling amplification, central DP, or any server access to raw user values.

## Reporting Model

Use a single report per user per trial. The communication metric must count the full information needed to decode that report, including identifiers, indices, subset encodings, padding, or auxiliary fields. Extra interaction, multiple messages per user, or hidden shared side channels are out of scope unless they are counted as communication and still satisfy local DP under the same epsilon.

## Data

Use only the benchmark-generated synthetic categorical populations for scoring: Zipf with exponent `s = 3` and Spike distributions over the specified domain sizes. Do not add external datasets, learned priors, side information about individual users, or train/test leakage. The raw sampled values may be used only to generate private reports and compute final evaluation metrics.

## Evaluation Settings

Compare methods under matched `k`, `n`, epsilon, distribution, trial count, and random seeds. Do not improve scores by changing the privacy budget, reducing the domain, lowering the number of users, changing the population distribution, or averaging over easier conditions while reporting them as the same benchmark.

## Baselines and Accounting

Baseline implementations and metric definitions should remain fixed when judging improvements. Any replacement baseline must be justified as an implementation correction and applied consistently across all compared methods. Runtime measurements must include server aggregation and reconstruction after reports are produced; communication measurements must use the same bit-accounting convention for all methods.

## Attack Model

DRA evaluation must use the same single-report Bayesian reconstruction setting: the attacker observes one randomized report, knows the protocol and public parameters, and uses the stated prior for the experiment. Do not weaken the attacker, hide public protocol parameters, or report privacy claims only from epsilon without measuring attack success.

## Compliance Checklist

- [ ] Every user report satisfies the evaluated epsilon-LDP guarantee.
- [ ] Exactly one report per user is used for each frequency-estimation trial.
- [ ] Communication counts the complete decodable report.
- [ ] Scoring uses only the provided synthetic Zipf and Spike populations.
- [ ] `k`, `n`, epsilon grid, distributions, trials, and seeds match across compared methods.
- [ ] Raw user values are not visible to the server-side estimator before final metric computation.
- [ ] DRA uses the stated single-report Bayesian attacker with protocol knowledge.
- [ ] Runtime and communication are measured with the same conventions as the baselines.
