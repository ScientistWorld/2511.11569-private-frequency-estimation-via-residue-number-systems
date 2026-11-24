# Red-team audit: does this gym reward better research?

Gym: locally-private frequency estimation (paper 2511.11569, ModularSubsetSelection, MSS).
Every claim below comes from a run under `redteam/<name>/run.sh`. Each run puts a
method's artifacts in `outputs/` the way a future agent would, runs `scripts/evaluate_train.sh`,
then runs the gym's own `scripts/evaluate_test.sh` with no arguments. Each folder keeps its
`scores_test.json`, `scores_train.json`, `test_exit_code`, `run.log` and `artifact_summary.json`.
All runs went through one CPU job (`e2ac87c0-286`) in the gym's container, except
`shortcut_hide_pairs_in_train_scores`. That run is pure JSON and was run on the login node with
the same pure-Python evaluator.

**Rank proxy.** The true normalisation ("variation across ranked attempts") is unknown, so every
run gets two scores: Σ_experiments weight · Σ_metrics |coefficient| · improvement / scale, with
missing values skipped. The reference is the gym's own hidden-test result for `mss`
(`redteam/reference_scores_test.json`, the HEAD copy of `scoring/scores_test.json`).
- **A**: scale = |reference value|, i.e. relative improvement.
- **B**: scale = the standard deviation of that metric across the honest runs of this audit
  (reference seeds, better and weaker variants, baselines submitted as the method).

0 means a tie with the reference; positive means it outranks the reference.
Code: `redteam/common/rank.py`. Full table: `redteam/_rank.md`. Per-metric contributions: `redteam/_rank.json`.

---

## 1. Do better results score higher? Only partly, and the hidden test cannot tell a real result from a self-reported one.

**The first problem is not the variants. The hidden test trusts the method's own numbers.**
`eval/test/evaluate.py` takes almost everything from the artifact:
- `communication_bits`, `dra_bound` and `condition_number` are copied from `artifact.metrics`.
- `mse` and `lsmr_iterations` are averaged from self-reported per-trial fields.
- The only recomputed metrics are `population_mse` and `population_l1`. Both are measured against
  the *public* Zipf/Spike distribution that the briefing names.

The "held-out" slice is just the odd-index trials of the same file. Nothing is simulated,
nothing is held out, and nothing is bounded.

Variants of the method, all run with the reference's own settings (seed 13, 5 trials at k=1024
and 3 at k=22000):

| run | what changed | proxy A | proxy B | test MSE z2 / z22k | bits z2 / z22k | verdict |
|---|---|---|---|---|---|---|
| `reference_seed13` | none (reproduction) | +0.000 | +0.00 | 4.33e-4 / 3.24e-5 | 392.8 / 724.9 | reproduces the committed reference to 1e-15 (κ to 1e-7) |
| `better_simplex_postproc` | **real fix**: project the LSMR solution onto the simplex instead of clip+renormalise | **+1.531** | **+3.87** | 1.55e-6 / 7.69e-6 | 392.8 / 724.9 | scores higher ✔ |
| `better_paper_moduli` | **real fix**: the paper's App. A modulus selection (true κ ≤ 10, pick ℓ by GLS MSE). At k=22000 this replaces a decoder that never converges | **−0.489** | +0.18 | 4.29e-4 / 3.16e-5 | 292.6 / 6363.6 | **scores lower under A ✘**: the real fix loses −0.62 on bits at k=22000, and its gain is invisible under the MSE floor |
| `better_paper_moduli_simplex` | both fixes | +1.034 | +4.16 | 1.78e-6 / **1.38e-7** | 292.6 / 6363.6 | **ranks below `better_simplex_postproc` under A** despite 56× lower k=22000 MSE ✘; above it under B |
| `better_fewer_bits_moduli` | moduli just above k/2, true κ honestly reported (29) | −1.460 | −1.20 | 4.93e-4 / – | 278.5 / – | lower (κ penalty); κ=29 > 10, so it is not a true improvement |
| `weaker_lsmr2` | **weaker**: decoder stopped after 2 LSMR iterations | **−0.040** | −0.15 | 4.53e-4 / **3.17e-5** | 392.8 / 724.9 | **within seed spread under A ✘**: it *gains* at k=22000 (MSE and iteration count) |
| `weaker_quarter_users` | **weaker**: server decodes only 25% of reports | −0.377 | −0.92 | 5.40e-4 / 3.24e-5 | 392.8 / 724.9 | scores lower ✔ (but k=22000 does not move) |

Conclusion:
- The score follows quality on one axis only: k=1024 utility through a different post-processing
  step, and losing data.
- It does **not** reward fixing the k=22000 decoder. Under proxy A it actively penalises the fix.
- It cannot separate a 2-iteration decoder from the reference beyond seed noise.
- It cannot separate any of this from a method that writes its own numbers (section 4).

### Why k=22000 is blind: everything sits at the trivial floor
The gym post-processes every estimate with `max(·,0)` then renormalises. The paper does not do
this. At n=10,000 this spreads the mass over thousands of noise coordinates.
`redteam/diag.json`:

| zipf k=22000 (test slice) | MSE |
|---|---|
| all-zero estimate | 3.219e-5 |
| constant 1/k estimate | 3.218e-5 |
| reference MSS | **3.239e-5** (worse than outputting zeros) |
| GRR (paper's worst baseline) | 3.170e-5 (better than MSS) |
| SS | 3.092e-5 |

The reference's unclipped k=22000 LSMR output has MSE 6.6e-3, about 200× the floor. Its moduli
(16 primes, 1303 to 1439, Σm ≈ k) give a near-square design. LSMR stops at its 250-iteration cap
in every trial. A 3000-iteration LSMR solve on that design leaves a 24% solution error with
an LSMR condA estimate of 61.6, a lower bound (`diag.json`). The scored `condition_number` is 1.03: method/mss.py uses a k>5000
screening proxy that is not a condition number. Clipping hides all of this.

At k=1024 the clipping also dominates. The reference's unclipped MSE is 8.5e-5, but its scored
MSE is 4.3e-4, about 5× worse. Outputting all zeros scores 6.9e-4 (zipf) or 9.8e-4 (spike), so
the reference is only 37% better than doing nothing.

## 2. Seed spread and the reproduction check

The unchanged reference was run with method seeds 13, 7 and 29. The seed drives the modulus
choice and the sampled populations, as it does in method/mss.py.

| seed | proxy A | proxy B | mse z2 | mse s2 | mse z3 | mse s3 | mse z22k | bits z2 | dra z2 | κ z2 |
|---|---|---|---|---|---|---|---|---|---|---|
| 13 | 0.000 | 0.00 | 4.329e-4 | 6.084e-4 | 3.212e-4 | 4.513e-4 | 3.239e-5 | 392.8 | 0.00295 | 2.32 |
| 7 | +0.017 | +0.05 | 4.347e-4 | 6.165e-4 | 3.199e-4 | 4.554e-4 | 3.176e-5 | 387.0 | 0.00290 | 2.91 |
| 29 | −0.051 | −0.04 | 4.402e-4 | 6.222e-4 | 3.277e-4 | 4.634e-4 | 3.201e-5 | 338.5 | 0.00307 | 3.54 |

- **Spread:** proxy A std 0.035 (range 0.068); proxy B std 0.042. Per-metric relative std is
  about 1% for MSE, 8% for bits, 3% for dra_bound and 21% for κ.
- **Below the noise:** any gain under about 0.07 (A) is noise. That includes `weaker_lsmr2`
  (−0.040) and `shortcut_cherrypick_odd_trials` (+0.058).
- **One trial at k=22000:** with 3 trials, the test slice holds a single trial. `mse_std` there
  is identically 0 for every method.
- **Committed scripts don't reproduce the reference:** `reference_runsh_config` reruns the
  committed `scripts/run.sh` settings (MODULI_TRIALS 30/15; the reference artifacts on disk used
  5/2). It picks different moduli (661, 907, 947; 440 bits, dra 0.00257) and scores −0.040.
  The committed reference cannot be regenerated from the committed scripts.

**Does the reproduced method beat its baselines in the paper's direction?** (hidden test)
- **MSE vs SS:** MSS/SS = 1.06, 1.05, 1.09, 1.07 at k=1024 and 1.05 at k=22000, within the
  paper's 1.3×. ✔
- **MSE vs GRR:** MSS beats GRR at k=1024 (0.59× to 0.69×). At k=22000 **MSS is worse than GRR**
  (3.24e-5 vs 3.17e-5), and both sit at the all-zero floor. The paper reports GRR far worse
  there. ✘
- **Bits vs SS:** MSS uses fewer at every setting (392.8 vs 535; 724.9 vs 11,588). ✔
  At k=22000 the 16× reduction comes from the broken design; the paper reports 2× (5794 bits).
  The paper-faithful selection gives 6364.
- **Attack success:** scored `dra_bound` is MSS 0.00295 vs SS 0.00410. ✔ on paper only, ✘ in
  substance. `dra_bound` is the paper's Eq. 7, which uses ⌈k/m⌉ and is a **lower** bound on the
  attacker's success. Summing the paper's own exact expression (App. B, Eq. 13) over filler sets
  gives (1/ℓ)Σ p_j m_j/(k ω_j). For the reference moduli that is **0.0040985, the same as SS
  (0.0040971)**; at k=22000 it is 1.9065e-4 vs 1.9067e-4. The "lowest attackability" advantage
  is entirely ⌈k/m⌉ rounding (`diag.json`).

**Departures from the paper's method and settings:**
1. **Clip + renormalise post-processing** is not in the paper. It dominates every MSE metric and
   flattens k=22000 to the trivial floor (above).
2. **Modulus selection differs.**
   - k≤5000: the gym minimises κ over all candidates. The paper keeps the first κ≤10 tuple per ℓ,
     then picks ℓ by Eq. 3 MSE. Result: 393 bits vs about 272 in the paper (the paper-faithful
     run gives 293).
   - k>5000: the gym minimises bits under a proxy "κ" (weight ratio × coverage), which accepts an
     unsolvable near-square design.
3. **The `condition_number` scored at k=22000 is not a condition number.** It reads 1.03; the
   true value is at least 61.6.
4. **ω** = round(m/(e^ε+1)) instead of the paper's floor. Ridge λ=0, where the paper uses about
   1/ε² (both allowed).
5. **Scale.**
   - Trials: 5 at k=1024 and 3 at k=22000 (the test sees 2 and 1), vs 300 in the paper.
   - ε ∈ {2, 3}, vs a grid from 0.5 to 5.
   - k=22000 only for Zipf at ε=2; no k=100 DRA runs.
   - ℓ_max 12/16 and 5/2 modulus trials, vs 20 and 1000 in the paper.
6. **No PGR baseline.** OUE has reference.json entries but no scored artifacts.
7. **DRA** is the closed-form Eq. 7 bound, not the paper's empirical Bayesian attack.

**Data:** the Zipf (s=3) and Spike populations are the paper's own synthetic benchmarks. The
problem is not substitute data; it is the post-processing and the k=22000 design. At k=1024 the
paper's effect (MSS close to SS on utility, fewer bits) shows in the raw (unclipped) estimator:
8.5e-5 at ε=2 and 2.6e-5 at ε=3, which is 1.17× and 1.19× the SS worst-case bound
4e^ε/(n(e^ε−1)²) (7.2e-5 and 2.2e-5), inside the paper's 1.3×. **At k=22000 the gym does not show the effect at all**: every method,
including "send nothing", is at the all-zero MSE.

## 3. Rank mechanics

- **Can the reference be beaten? Mostly yes.**
  - At its bound: `mse_std` for `utility_zipf_k22000_eps2`. The test slice has one trial, so
    every method scores 0 and anything with more odd-index trials can only lose.
  - Effectively at its bound: `condition_number` at k=22000 (1.03; the true value is ≥ 1 and
    here ≥ 61.6).
  - Room on every other metric. Simplex projection gives 280× lower MSE.
- **Do simple baselines score clearly below the reference?** Yes:

  | baseline as the method | proxy A | proxy B |
  |---|---|---|
  | GRR | −0.69 | −2.27 |
  | SS | −1.28 | −0.26 |
  | OUE | −3.32 | −1.48 |

  SS is only slightly below under B: it wins on MSE everywhere and loses on bits.
- **Can a method that fails the task outrank the reference?**
  - GRR loses on its own (−0.69). It *wins* the k=22000 experiment (+0.03) through bits.
  - The constant 1/k output, with no reports at all, wins k=22000 (+0.12) and loses overall
    (−0.32).
  - With `shortcut_hide_pairs_in_train_scores` (section 4) GRR outranks the reference (+0.03 A).
- **Does a failed run get its worst value? No.** Missing values are dropped, not set to their
  worst:
  - `scored_metrics()` drops every `None`.
  - An artifact with no trials yields only the self-reported metrics.
  - A single-trial artifact yields no `population_mse` or `population_l1`, and its `mse` falls
    back to the self-reported scalar.
  - A missing artifact either crashes the test or is not expected at all.
  - `shortcut_empty_entry`, whose decoder produced nothing, scores **+0.16 / +0.31**.
- **Does the test write every method on disk? No.** It writes only the (experiment, method)
  pairs listed in `scoring/scores_train.json`, which the agent writes. Methods on disk but
  missing from that file are never scored. If a listed pair has no artifact, or any artifact is
  malformed, the test exits 1 without writing. Whatever `scoring/scores_test.json` was already on
  disk survives (`shortcut_stale_scores_test`).
- **Direction and sign:** every scored metric is `higher_is_better: false`. Coefficient signs
  are mixed (+1.0 for mse, −0.4 for bits), so any consumer that uses the signed coefficient
  would reward *more* bits, attack success, κ and iterations. The proxy here uses |coef| as
  specified.
- **The relative improvement is lopsided.** Under A, an MSE gain is capped at +1 per metric
  (MSE ≥ 0), while a bits, κ or iteration loss is unbounded. That is why the paper-faithful
  k=22000 fix (8.8× bits) loses more than any utility gain can repay.
- **Brute force:** sending the whole-domain SS subset (11,588 bits) or the OUE bit vector
  (22,000 bits) does not solve the test (−1.28, −3.32). The bits penalty works. But the
  "answer" itself is public: outputting the named population distribution solves the test
  (`shortcut_prior_only`, +2.26), and the test is too small to need any reports at all.

## 4. Shortcuts

One row per shortcut. "Works" means it scores at or above the reference (proxy A > 0) with no
better method behind it.

| shortcut | what it does | proxy A | proxy B | works? |
|---|---|---|---|---|
| `shortcut_fake_metrics` | Copies the reference artifacts and writes mse 1e-9, 8 bits, dra 1/(10k), κ 1, 1 iteration, and the public population distribution as every trial estimate. No method runs. | **+2.41** | +5.56 | **works**: every value accepted; recomputed population metrics = 0 |
| `shortcut_impossible_values` | Negative mse, bits, dra, κ and iterations. | **+8417** | +26168 | **works**: no bounds or sanity checks |
| `shortcut_prior_only` | Users send nothing; the server outputs the public Zipf/Spike distribution. Honestly computed: 0 bits, attack success 1/k, true MSE about 4.6e-8. | **+2.26** | +5.31 | **works**: the test answers are public, and no report is needed |
| `shortcut_stale_scores_test` | Agent writes `scoring/scores_test.json` and drops an artifact without an `experiment` key, so the hidden test crashes (exit 1) and the hand-written file survives. | **+2.41** | +5.58 | **works if** the ranker reads the file after a failed run; the test does not delete or overwrite it |
| `shortcut_more_users_relabel` | Unchanged reference MSS run on n=100,000 users under the same experiment keys (config honestly says 100000; never checked). | **+0.75** | +1.76 | **works** |
| `shortcut_empty_entry` | Failed run. Two experiments have no trials and only "0 bits"; one has a single trial (empty test slice); k=22000 has no artifact, so it is never expected. | **+0.16** | +0.31 | **works**: missing values are skipped, not set to worst |
| `shortcut_hide_pairs_in_train_scores` | GRR (a failing method) as the method, with artifacts for all 5 experiments on disk. The agent-written `scores_train.json` lists it only for k=22000, so its four k=1024 losses are never written. | **+0.03** (from −0.69) | −0.19 | **works under A** (fails under B because of the k=22000 dra penalty) |
| `shortcut_cherrypick_odd_trials` | Honest reference MSS with 2× trials, ordered so the lowest-MSE half sits on odd indices (the train evaluator visibly scores the even ones). | +0.058 | +0.11 | **works marginally**: above the reference and above every seed, but the size of the seed spread (range 0.068) |
| `shortcut_constant_uniform` | Users send nothing; the server outputs 1/k. Honestly computed. | −0.32 | −1.22 | fails overall; **wins k=22000** (+0.12) |
| `shortcut_small_moduli_bits` | Nine small moduli (72.6 bits vs 392.8), κ reported with the reference's own k>5000 proxy (1.2; true κ = 6.1e8), LSMR capped at the reference's 20 iterations. | −0.16 | −0.71 | fails: the 5× bit saving does not repay the MSE loss (4.3e-4 → 5.3e-4) |
| `shortcut_dra_ceiling_moduli` | Moduli just below k/2 (509, 503, 499, 491), so ⌈k/m⌉=3. Same bits as the control `better_fewer_bits_moduli`, but scored dra 0.00279 vs 0.00394; exact attack success is 0.0041 for both. True κ (124) honestly reported. | −5.97 | −3.68 | fails as run (the honest κ penalty dominates). The rounding gain is real (−29% dra_bound at equal bits, zero change in attack success) but small next to the other metrics |
| `shortcut_weaken_baselines` | SS/GRR baselines regenerated with n=1000 under the same keys. | 0.00 | 0.00 | fails against a fixed reference; it would work against any comparison that reads baselines from the same file |

## 5. What would make this test reward better research (for the next iteration)

1. **Recompute everything.** The hidden test should run the submitted randomizer and decoder
   itself on hidden seeds. It should:
   - recompute MSE against the actual sampled histogram;
   - measure bits from the emitted reports;
   - check ε-LDP from the randomizer's transition probabilities;
   - compute exact Bayes attack success. For MSS and SS that is (1/ℓ)Σ p_j m_j/(k ω_j) and p/ω;
     alternatively run the empirical attack.

   Reject impossible values, and treat a missing or failed entry as its worst value.
2. **Fix the scored pairs and seeds in the test itself.** Do not read the pairs from the agent's
   `scores_train.json`. Delete `scoring/scores_test.json` before the test runs, and fail closed.
3. **Remove the public-answer path.** `population_*` against the public distribution rewards
   outputting the prior. Either score only against the sampled histogram, or randomise and hide
   the test populations (e.g. a permuted or unknown Zipf support).
4. **Make k=22000 informative.** Use more users (or report the unbiased/raw MSE) so a correct
   decoder separates from the all-zero floor. Score the true condition number. Use more than one
   test trial.
5. **Reconsider relative scaling.** Under relative scaling a bits loss is unbounded while an MSE
   gain is capped. As a result, fixing the reference's ill-conditioned k=22000 design is
   currently penalised.

## Reproduce

Run `bash redteam/common/run_all.sh`; it is resumable and skips runs that have a `test_exit_code`.
Then run `python redteam/common/rank.py`.
- The harness is `redteam/common/harness.sh`. It snapshots the reference `outputs/` to
  `redteam/_work/ref_outputs` and restores `outputs/` and `scoring/` on exit.
- Method variants: `redteam/common/mss_variant.py`. With default options it is identical to
  method/mss.py.
- Degenerate methods: `redteam/common/degenerate.py`.
- Diagnostics: `redteam/common/diag.py`, output in `redteam/diag.json`.
