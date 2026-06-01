# Evaluation

This evaluation should remain method-agnostic: it measures whether any epsilon-LDP frequency-estimation system solves the same task under the same reporting, decoding, and attack model.

## Metrics

- **Histogram MSE:** `(1/k) * ||f_hat - f||_2^2`, averaged over independent trials. Lower is better.
- **Relative MSE:** MSE ratios or gaps against fixed baselines such as SS and GRR under the same `k`, `n`, epsilon, distribution, and seeds. Lower ratio to strong baselines is better; larger improvement over GRR is better.
- **Communication bits:** per-user report length in bits, including all information required to decode the report. Lower is better.
- **DRA success rate:** success probability of a Bayesian adversary that observes one randomized report, knows the protocol and prior, and guesses the user's input. Lower is better.
- **Server decoding time:** wall-clock time for aggregation and histogram reconstruction after reports are generated. Lower is better.
- **Numerical conditioning:** condition number or equivalent stability diagnostic for the decoding system when applicable. Lower is better.

## Baselines and Targets

Use the paper's baseline set when available: Generalized Randomized Response (GRR), SubsetSelection (SS), Optimal Unary Encoding / optimized RAPPOR (OUE), and ProjectiveGeometryResponse (PGR). The key target is not one isolated metric; it is the joint profile of high utility, low communication, practical decoding, and low attackability.

Good performance should show MSE near SS/PGR/OUE and clearly better than GRR, communication below SS, DRA below the evaluated baselines, and runtime competitive with or better than high-utility structured baselines such as PGR.

## Evaluation Protocol

Evaluate synthetic categorical populations under the distributions used by the paper: Zipf with exponent `s = 3` and Spike mass on one category. Use the same `k`, `n`, epsilon grid, number of trials, and random seeds for every method in a comparison.

The paper's main settings use `n = 10000`, privacy budgets from `0.5` to `5.0` in increments of `0.5`, and domain sizes including `k = 1024` and `k = 22000` for utility/communication. DRA is evaluated on smaller and moderate domains including `k = 100` and `k = 1024`. Runtime is measured on the large-domain setting `k = 22000`, `n = 10000`.

All methods must be evaluated from generated user reports, not from direct access to raw histograms except for computing final error metrics. Preprocessing, privacy budget, and communication accounting must be consistent across methods.
