# Overview

- **Paper ID:** 2511.11569
- **Title:** Private Frequency Estimation Via Residue Number Systems
- **Domain:** Local Differential Privacy / Frequency Estimation
- **TL;DR:** The paper proposes ModularSubsetSelection, a single-message LDP frequency oracle that aims to match near-optimal histogram MSE while reducing SubsetSelection communication, lowering projective-geometry decoding cost, and reducing single-report reconstruction attack success.

## Short Summary

The paper studies locally differentially private frequency estimation over a finite domain `[k]`, where each user sends one randomized report and an untrusted server estimates the population histogram. Its proposed method combines residue-number encodings with SubsetSelection on one randomly chosen modular coordinate, then reconstructs the full histogram with a variance-weighted sparse least-squares decoder. The central claim is a multi-constraint trade-off: MSE close to SS/PGR/OUE and much better than GRR, fewer transmitted bits than SS, faster decoding than PGR, and lower empirical data reconstruction attack success.

## Key Results

- Worst-case MSE is bounded by a condition-number factor times the SS bound, with modulus search intended to keep the weighted design matrix well conditioned.
- In the main experiments, MSE tracks SS/PGR/OUE closely and substantially improves over GRR on Zipf and Spike synthetic histograms.
- The method reduces per-user communication versus SS and reports the lowest empirical single-message DRA success among the evaluated protocols.

---

# Problem Definition

This benchmark is about locally differentially private frequency estimation. There are `n` users, each holding one private categorical value in a finite domain `[k]`. Each user must send an epsilon-LDP randomized report to an untrusted server, and the server must estimate the full population histogram.

Do not assume any particular encoding, algebraic construction, or decoder here. A future scientist should be able to solve the same problem with a different valid LDP frequency-oracle design.

## Research Question

Can a single-message local-DP frequency oracle estimate large-domain histograms accurately while keeping client communication small, server decoding practical, and single-report reconstruction risk low?

## Why It Matters

Federated telemetry and analytics often need population statistics without collecting raw user values. A useful solution must be accurate, bandwidth-efficient on clients, scalable on the server, and resistant to inference from any one user's randomized report.

## Success Criteria

A successful system should:

- satisfy the requested epsilon-LDP guarantee for every user report;
- achieve low histogram mean squared error across privacy levels, domain sizes, and non-uniform input distributions;
- use fewer client communication bits than high-utility subset-based baselines where possible;
- avoid excessive server decoding time for large domains;
- keep Bayesian single-message data reconstruction attack success low.

---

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

---

# Evaluation

This evaluation should remain method-agnostic: it measures whether any epsilon-LDP frequency-estimation system solves the same task under the same reporting, decoding, and attack model.

## Metrics

- **Histogram MSE:** `(1/k) * ||f_hat - f||_2^2`, averaged over independent trials. Lower is better.
- **Relative MSE:** MSE ratios or gaps against fixed baselines such as SS and GRR under the same `k`, `n`, epsilon, distribution, and seeds. Lower ratio to strong baselines is better; larger improvement over GRR is better.
- **Communication bits:** per-user report length in bits, including all information required to decode the report. Lower is better.
- **DRA success rate:** success probability of a Bayesian adversary that observes one randomized report, knows the protocol and prior, and guesses the user's input. Lower is better.
- **Server decoding effort:** machine-independent reconstruction cost such as solver iterations, design size, or other operation-count proxies after reports are generated. Lower is better. Wall-clock runtime may be logged as a diagnostic but is not a scored metric because hardware varies.
- **Numerical conditioning:** condition number or equivalent stability diagnostic for the decoding system when applicable. Lower is better.

## Baselines and Targets

Use the paper's baseline set when available: Generalized Randomized Response (GRR), SubsetSelection (SS), Optimal Unary Encoding / optimized RAPPOR (OUE), and ProjectiveGeometryResponse (PGR). The key target is not one isolated metric; it is the joint profile of high utility, low communication, practical decoding, and low attackability.

Good performance should show MSE near SS/PGR/OUE and clearly better than GRR, communication below SS, DRA below the evaluated baselines, and practical machine-independent decoding effort.

## Evaluation Protocol

Evaluate synthetic categorical populations under the distributions used by the paper: Zipf with exponent `s = 3` and Spike mass on one category. Use the same `k`, `n`, epsilon grid, number of trials, and random seeds for every method in a comparison.

The paper's main settings use `n = 10000`, privacy budgets from `0.5` to `5.0` in increments of `0.5`, and domain sizes including `k = 1024` and `k = 22000` for utility/communication. DRA is evaluated on smaller and moderate domains including `k = 100` and `k = 1024`. Decoding effort is most meaningful on the large-domain setting `k = 22000`, `n = 10000`.

All methods must be evaluated from generated user reports, not from direct access to raw histograms except for computing final error metrics. Preprocessing, privacy budget, and communication accounting must be consistent across methods.

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 15m | **GPU**: 0.0h

<details>
<summary>Progress Log</summary>

<!-- Write your progress here -->

</details>

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `none` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 14m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 00:00] - none
- Read the paper and identified the core method: ModularSubsetSelection for LDP frequency estimation using RNS residues, SubsetSelection perturbation, and weighted least-squares decoding.
- Implemented the method, GRR/SS baselines, synthetic data generation, artifact-based evaluation, and initial scoring references.

### [2026-06-01 10:27] - core_claim
- Compute job `7e204ce2-1e5` completed successfully and `python validate.py --compare` passed.
- MSS ran end-to-end on Zipf and Spike synthetic LDP frequency estimation at `k=1024`, `n=10000`, `epsilon=2.0`.
- The result supports the paper's core tradeoff at this scale: MSS MSE is close to SS while using substantially fewer communication bits and a lower DRA bound than SS/GRR.

### [2026-06-01 10:36] - core_claim_plus
- Compute job `88a60cef-927` completed successfully and `python validate.py --compare` passed on four experiment groups.
- Added and ran the `epsilon=3.0` privacy setting for both Zipf and Spike distributions.
- MSS again improved over GRR in MSE, stayed near SS utility, reduced communication bits versus SS, and reduced the DRA bound versus both SS and GRR.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 00:00] - core_claim_plus
- Existing compute jobs completed the actual MSS pipeline on Zipf and Spike populations for `k=1024`, `n=10000`, and epsilon values `2.0` and `3.0`.
- Results show MSS MSE near SS, lower MSE than GRR, fewer communication bits than SS, and lower DRA bound than SS/GRR across the evaluated settings.

### [2026-06-01 10:46] - secondary_claims
- CPU job `6c0490f5-f11` completed the paper's large-domain Zipf setting at `k=22000`, `n=10000`, `epsilon=2.0`.
- MSS reached MSE `3.16e-5` versus SS `3.13e-5`, used `9565` bits versus SS `11588`, and reduced the DRA bound to `1.16e-4` versus SS `1.91e-4`.
- MSS large-domain decoding averaged `0.013s` with condition number `9.51`, adding evidence for the paper's practical sparse-decoding claim.

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 16m | **GPU**: 0.0h
- **Jobs**: 7 total (5 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 7 total (5 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 7 total (5 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 6m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

### [2026-06-01 12:25] - secondary_claims
- Audited the packaged environment with two sub-agents: one checked the paper claims and scoring docs, and one checked implementation/evaluation separation.
- Tightened the standard evaluator so `scores.json` records population-level error metrics from emitted estimates, matching the train/test evaluators.
- Removed wall-clock decode time as an optimization target in `TARGETS.md`; `lsmr_iterations` remains the machine-independent decode-effort target.
- Submitting a CPU validation job to regenerate score files from the existing artifacts and rerun `validate.py`.

### [2026-06-01 12:28] - secondary_claims
- Final verification confirmed the claimed milestone is justified.
- Regenerated `scores.json` so it includes the population error metrics declared in `reference.json`.
- Documented reference-value approximations and replaced wall-clock scoring language with machine-independent decoding effort.

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

### [2026-06-01 12:25] - secondary_claims
- Audited the packaged environment with two sub-agents: one checked the paper claims and scoring docs, and one checked implementation/evaluation separation.
- Tightened the standard evaluator so `scores.json` records population-level error metrics from emitted estimates, matching the train/test evaluators.
- Removed wall-clock decode time as an optimization target in `TARGETS.md`; `lsmr_iterations` remains the machine-independent decode-effort target.
- Submitting a CPU validation job to regenerate score files from the existing artifacts and rerun `validate.py`.

### [2026-06-01 12:28] - secondary_claims
- Final verification confirmed the claimed milestone is justified.
- Regenerated `scores.json` so it includes the population error metrics declared in `reference.json`.
- Documented reference-value approximations and replaced wall-clock scoring language with machine-independent decoding effort.

### [2026-06-01 12:40] - secondary_claims
- Added OUE, the optimized RAPPOR baseline used by the paper, to the baseline implementation and reference scoring.
- Updated `scripts/run.sh` so the next job regenerates reduced-scope artifacts from code rather than only validating pre-existing outputs.
- Submitting a CPU validation job to regenerate all core artifacts, OUE artifacts, train/test score slices, and `scores.json`.

### [2026-06-01 13:00] - secondary_claims
- Final verification checked folder structure, method-agnostic documentation, scoring weights/coefficients, download portability, and eval/method separation.
- Made train/test evaluators self-contained lightweight artifact checks without requiring NumPy from `data/`.
- Re-ran standard, train, and test scoring plus `python validate.py --compare`; all checks passed.

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 16m | **GPU**: 0.0h
- **Jobs**: 9 total (7 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-01 10:51] - method_runs
- Audited the existing reproduction after completed jobs and confirmed the code implements a real MSS-style pipeline rather than a surrogate.
- Fixed the modulus-selection implementation to use the weighted design matrix condition number used by the paper's decoder.
- Set the milestone conservatively to `method_runs` pending a fresh container job that regenerates all artifacts and scores from the patched method.

### [2026-06-01 11:05] - core_claim_plus
- Continuation audit reset the active milestone to `core_claim_plus` as instructed.
- Confirmed implementation is a recognizable MSS reproduction and evaluation remains separate from `method/`.
- Found stale artifact provenance: `scores.json` includes small-setting scores, but `outputs/` currently only has the large-domain artifacts, so a fresh core rerun is being submitted.

### [2026-06-01 11:02] - core_claim_plus
- Job `2ad5efc6-784` regenerated the four core `k=1024` experiments from the patched weighted-moduli implementation.
- `python validate.py --compare` passed and the generated outputs now back the current core scores.
- Submitting a combined core-plus-large rerun so the large-domain secondary claim is regenerated from the same patched implementation.

### [2026-06-01 11:46] - core_claim_plus
- Combined job `9a729f2c-ca7` was cancelled after completing core artifacts and large GRR/SS but stalling in large MSS modulus screening.
- Replaced the large-domain exact smallest-singular-value condition check with the scalable weighted leading-singular-value estimate used by the public code release.
- Resubmitting the combined core-plus-large run; `secondary_claims` remains pending until the patched large MSS artifact and validation complete.

### [2026-06-01 12:04] - core_claim_plus
- Retry job `129471dc-a19` failed because ARPACK did not converge during large-domain MSS modulus screening.
- Removed ARPACK from the large-domain screening path and replaced it with a deterministic weighted-coverage proxy.
- Added job progress markers and resubmitting the combined run.

### [2026-06-01 12:07] - secondary_claims
- Job `7f0c57b7-4c3` completed successfully and `python validate.py --compare` passed.
- Regenerated a consistent artifact set for all four `k=1024` core experiments plus the `k=22000` Zipf large-domain experiment.
- Restored `secondary_claims`: the implementation demonstrates MSS utility close to SS while reducing communication and DRA bound across additional epsilon/distribution settings and on the large-domain setting.

### [2026-06-01 12:25] - secondary_claims
- Audited the packaged environment with two sub-agents: one checked the paper claims and scoring docs, and one checked implementation/evaluation separation.
- Tightened the standard evaluator so `scores.json` records population-level error metrics from emitted estimates, matching the train/test evaluators.
- Removed wall-clock decode time as an optimization target in `TARGETS.md`; `lsmr_iterations` remains the machine-independent decode-effort target.
- Submitting a CPU validation job to regenerate score files from the existing artifacts and rerun `validate.py`.

### [2026-06-01 12:28] - secondary_claims
- Final verification confirmed the claimed milestone is justified.
- Regenerated `scores.json` so it includes the population error metrics declared in `reference.json`.
- Documented reference-value approximations and replaced wall-clock scoring language with machine-independent decoding effort.

### [2026-06-01 12:40] - secondary_claims
- Added OUE, the optimized RAPPOR baseline used by the paper, to the baseline implementation and reference scoring.
- Updated `scripts/run.sh` so the next job regenerates reduced-scope artifacts from code rather than only validating pre-existing outputs.
- Submitting a CPU validation job to regenerate all core artifacts, OUE artifacts, train/test score slices, and `scores.json`.

### [2026-06-01 13:00] - secondary_claims
- Final verification checked folder structure, method-agnostic documentation, scoring weights/coefficients, download portability, and eval/method separation.
- Made train/test evaluators self-contained lightweight artifact checks without requiring NumPy from `data/`.
- Re-ran standard, train, and test scoring plus `python validate.py --compare`; all checks passed.

</details>


---

# Reproduction Milestones

**Current: secondary_claims**

## Stop Justification
- Completed at milestone `secondary_claims`.
