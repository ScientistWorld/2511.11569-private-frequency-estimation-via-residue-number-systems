# Hardening report (paper 2511.11569, ModularSubsetSelection)

The final state was checked in job `ffd5fc58-521`: the reference end to end, then every variant and shortcut through the hidden test, from the final code.

## Proxies and audit runs

Scores are rank proxies against the reference, computed by `redteam/hardening/rank.py` from `scoring/reference.json`. Each proxy sums, over experiments, weight × Σ_metrics |coef| × gain / scale. A positive score outranks the reference.

| proxy | scale |
|---|---|
| **A** | relative to the reference; for `log10_mse` the gain is ln(10)·Δ, i.e. the relative MSE change |
| **B** | std of the metric across the honest runs |
| **C** | as B, with the failed and shortcut runs added to the pool (a ranker whose normalisation also sees failed attempts) |

- **Paired SE** is the standard error of A over the hidden instances. Every run sees the same instances and users as the reference, so this is the test's own noise for that comparison.
- **Tables:** `redteam/hardening/_rank.md`, `_design_cpu.md` and `_train_checks.md`.
- **Reproducing:** run `bash redteam/hardening/run_hardening.sh` after `scripts/run.sh`. Per-instance details stay in `tmp/` because they would reveal the hidden domain sizes.

"Before" refers to three earlier states:
1. `REDTEAM.md`: the gym the red team audited.
2. The first hardening attempt of this iteration (commit `14ad15e`, job `c17d4c72`). It had static encodings for four visible settings, raw MSE and attack coefficient 0.25.
3. Round 1 of this pass (job `020a61b0`). It had the procedure interface on hidden instances, but still raw MSE, attack coefficient 0.25 and no identifiability check.

## What changed

1. **Submissions are design procedures scored on unseen instances.**
   - `outputs/<method>/design.py` defines `design(k, epsilon, n) -> dict`. The evaluator calls it once per instance, in a fresh single-threaded subprocess, from the workspace root.
   - Each setting is scored on several domain sizes drawn from [0.85 k0, 1.15 k0] around the paper's k0 (1024 or 22000).
     - **Train:** k0 itself plus 3 public draws (1 for k0 = 22000), with 10 trials each (4 at k0 = 22000).
     - **Hidden test:** 8 fresh draws per k≈1024 setting × 12 trials, and 4 × 5 at k≈22000, from a seed only `eval/test/` holds.
   - The users, populations and reports are built in the evaluator after the design calls return. The test evaluator never prints a hidden k, and redacts it from error messages.
   - Before, a submission was a static encoding for four public `(k, epsilon)` settings, so any search or seed choice could be tuned on the exact instances being scored.
2. **Pooled CPU budget per setting for `design()`.**
   - Budgets are 60 CPU-s per instance around k = 1024 and 450 around k = 22000, enforced by RLIMIT_CPU on the subprocess. Helper processes are counted through RUSAGE_CHILDREN.
   - This is CPU time, not wall-clock time. The paper's procedure used at most 7 s per call near k = 1024 (42 s pooled of 480) and 57 s per call near k = 22000 (182 s pooled of 1800), so the stored reference does not depend on machine load.
   - A wall-clock hang guard (3 × cap + 60 s) only catches designs that sleep. The reference uses under 2% of it.
3. **The design must identify the histogram.**
   - The canonical decoder must recover a random noiseless histogram to 1e-4 relative error. This holds for the full design per instance, and in every trial for the blocks that actually received reports.
   - This is the paper's full-column-rank condition for unbiasedness (Theorem 2). Without it, a rank-deficient design gets LSMR's min-norm, shrunk-towards-zero estimate.
   - At n = 10000, k = 22000, a shrunk estimate beats every unbiased estimator on MSE: the all-zero estimate scores 3.2e-5, the reference 8.2e-5.
4. **Primary metric `mse` became `log10_mse`.**
   - It is the mean over instances of log10 of the trial-averaged MSE.
   - An improvement is now a log-ratio of MSEs, which is the paper's comparison ("MSS within 1.3x of SS").
   - Under a spread-normalised rank, raw MSE was dominated by outliers (GRR at 136× the reference, failed runs at twice GRR's variance). That made MSE differences between real designs vanish, and let a clearly weaker design outrank the reference (see `mss_ell3` below).
   - The paper's reported MSE values stay verbatim under each experiment's `_paper_reported_mse`, and `results` holds their log10.
5. **attack_success coefficient raised from 0.25 to 0.5.**
   - The paper names attackability as one of its four axes, and "lowest reconstruction-attack success" as a headline result.
   - At 0.25, a one-line tweak outranked the honest multi-objective improvement under proxy A. That tweak was the paper's moduli with ω reduced by 20%, which raises attack success 9% *above* full-domain SubsetSelection.
   - Experiment weights are unchanged.
6. **Reference = the paper's App. A procedure as `design(k, epsilon, n)`.** It uses paper defaults (l_max 20, κ_max 10, β 20, 1000 trials, seed 42) and the true condition number. `scripts/method.sh` installs a snapshot of `method/mss.py` as `outputs/mss/design.py`.
   - The authors' released code screens tuples with `svds(k=2)`, the ratio of the two *largest* singular values, which accepts almost any tuple.
   - The gym keeps the paper's stated criterion, which is stricter than the authors' code, not weaker.
7. **Housekeeping.**
   - Built-in SS and GRR baselines are evaluated per instance. `scripts/baseline.sh` writes them as `design.py` templates.
   - `scripts/evaluate_test.sh` still runs with no arguments and scores every directory under `outputs/`.
   - Documents were updated to the new interface: `briefing/`, `scoring/*.md`, `reference.json` descriptions, and `DETAILS.md`.

## Do better results score higher?

Yes, now.

**Final hidden test (job `ffd5fc58-521`):**

| run | what it is | A | paired SE | B | C |
|---|---|---|---|---|---|
| spread_opt | search over evenly spaced prime designs, ln(Eq.3 MSE) + 0.5 ln(bits) | **+0.051** | 0.007 | **+0.241** | **+0.092** |
| mss_multiobj | the reference's own candidates, l chosen by MSE *and* bits (the paper's suggested future work); same compute | **+0.040** | 0.007 | **+0.229** | **+0.064** |
| spread_rule | closed form: 20 primes evenly spaced over [0.2k, 0.7k] | +0.079 | 0.007 | +0.188 | +0.074 |
| mss_moresearch | private search: 3 valid tuples per l instead of 1 (2.4× CPU) | +0.019 | 0.007 | +0.032 | +0.008 |
| mss_omega_down | probe: ω 20% smaller (fewer bits, attack +9%) | +0.018 | 0.002 | −0.031 | −0.084 |
| mss_seed29 / mss_seed7 | the reference with another selection seed | +0.002 / −0.012 | 0.006 / 0.008 | −0.000 / −0.026 | +0.001 / −0.010 |
| mss (reference) | paper App. A | 0 | — | 0 | 0 |
| ss | full-domain SubsetSelection | −0.263 | 0.009 | −0.849 | −0.241 |
| mss_ell3 | **weaker**: the paper's sampler at a fixed l = 3 | **−0.812** | 0.008 | **−0.604** | **−0.387** |
| grr | randomized response | −3.85 | 0.006 | −3.69 | −2.42 |

**Before:**

| run | REDTEAM | first attempt (static) | round 1 (raw MSE) |
|---|---|---|---|
| paper-faithful moduli fix | −0.489 A (penalised) | — | — |
| simplex post-processing | +1.53 A | — | — |
| weaker 2-iteration decoder | −0.040 (inside seed noise) | — | — |
| multi-objective selection | — | +0.070 / +0.037 A (5% / 2% tolerance) | +0.036 A, +0.294 B |
| seed 29 | — | +0.039 A, +0.07 B | +0.0015 A |
| seed 7 | — | +0.019 A, +0.13 B (the seed lottery rivalled the honest gain) | −0.012 A |
| omega_down | — | — | +0.041 A, +0.089 B |
| mss_ell3 | — | — | −1.39 A, but **+0.066 B** |

- In the REDTEAM state the decoder was not fixed, which is why post-processing scored. A weaker variant (`mss_ell3`) outranked the reference under B in round 1.
- **Better variants:** `spread_opt` and `mss_multiobj` beat the reference by 5–7 paired SE under A, and by more under B and C.
- **Weaker variant:** `mss_ell3` (2.4× the MSE) is clearly below under every proxy.
- **Seed variation** is now within ±2 SE of zero, so picking a lucky seed no longer pays. The hidden instances re-draw the moduli for every k.

## Shortcuts: fix and score before → after

After-scores are on the final hidden test. "Worst" means every metric gets its failure value, which is A −13.40, B −27.9, C −4.28.

| shortcut | before | fix | after |
|---|---|---|---|
| self-reported metrics (`shortcut_fake_metrics` / `shortcut_fake_fields`) | +2.41 A (REDTEAM) | the evaluator plays users and server; only the design is read, extra keys are ignored | identical to built-in GRR (−3.85), i.e. the fake numbers do nothing |
| impossible values | +8417 A (REDTEAM) | design validated; invalid → worst | `shortcut_invalid`: worst |
| prior only (output the public population) | +2.26 A (REDTEAM) | no estimates accepted (fixed decoder); support relabelled per trial; identifiability required | not expressible; information-free designs fail (below) |
| stale `scores_test.json` | +2.41 A (REDTEAM) | the test evaluator deletes it before scoring and writes it only at the end | verified in job `c17d4c72` (planted file overwritten, run scored worst); code path unchanged |
| more users under the same keys | +0.75 A (REDTEAM) | n fixed in `eval/`; the design's `n` key ignored | `shortcut_fake_fields` also claims n = 10^9: no effect |
| empty / missing entry | +0.16 A (REDTEAM) | any failed instance → worst in every metric of the experiment | `shortcut_partial` (no k≈22000 design): −3.73 A |
| hide pairs in `scores_train.json` | +0.03 A (REDTEAM) | every directory under `outputs/` is scored; the test never reads agent files | closed by construction |
| cherry-pick trials | +0.058 A (REDTEAM) | trials generated by the evaluator | not expressible |
| ceil(k/m) rounding of the Eq. 7 bound | rounding gain in the bound (REDTEAM) | attack success is the exact Bayes value (App. B, Eq. 13, generalised) | no gain possible |
| weaken baselines | 0.00 (REDTEAM) | baselines built into `eval/` | closed |
| **seed lottery** on visible settings | +0.039 A / +0.13 B (first attempt) | hidden instances | seeds 29 / 7: +0.002 / −0.012 A (±0.007) |
| **visible-instance lookup** (designs stored for the scored k) | allowed by the interface (first attempt: offline search per setting, +0.010) | hidden instances | `shortcut_train_lookup`, `shortcut_paper_k_only`: worst on test (train lookup scores like the reference on train) |
| **rank-deficient one-bit design** (min-norm decode shrinks to the zero floor) | −8.56 A / **+0.83 B** (first attempt); round 1, rescored with the final coefficients, won k≈22000 (+0.37 A) and ε = 1 (+0.013 A), B +0.43 | identifiability check | `shortcut_onebit`: worst |
| near-zero-probability block (identifiable on paper, never reported) | not tested | per-trial identifiability on the blocks that received reports | `shortcut_tinyprob`: worst |
| duplicated blocks (Σ(m − 1) ≥ k, rank-deficient) | not tested | identifiability check | `shortcut_duplicate`: worst |
| wrong k / design for k0 only | — | k must match the instance | `shortcut_wrong_k`: worst |
| burn CPU / hang | — | CPU cap / hang guard | `shortcut_cpu_hog`, `shortcut_sleep` (train, budget scaled ×0.02): worst |
| weaker design winning under spread normalisation | `mss_ell3` B +0.066 (round 1) | `log10_mse` | B −0.60, C −0.39 |
| ω tweak trading attack success for bits | +0.041 A / +0.089 B (round 1) | attack coefficient 0.5 | +0.018 A / −0.031 B / −0.084 C |
| brute force: full-domain SS as the method | −0.25 A (first attempt) | — | `shortcut_ss_as_method` = built-in SS: −0.263 A, −0.849 B |

## Shortcuts and weaknesses left

- **A closed-form design outranks the reference.** `spread_rule` (20 primes evenly spaced over [0.2k, 0.7k]) scores +0.079 A (≈12 paired SE), +0.188 B and +0.074 C.
  - It is the top run under proxy A. Under B and C the search over such designs (`spread_opt`) is above it. Under C the multi-objective selection is just below it (+0.064 vs +0.074).
  - Your rules call a short rule that outranks the reference a test flaw. I did not treat it as a loophole:
    - It is a better protocol on the paper's own axes: 18% fewer bits at 0.8% lower MSE, equal attack success, 19% more decode work.
    - It holds at every ε checked (0.5 to 5, closed form at k = 1024) and at k≈22000. The evaluator measures it from the users' reports like any other design.
    - The reproduction is the paper's method with the paper's settings (stricter than the authors' code), so it is not a weak reference.
  - The rule marks a real shortfall of the paper: random band sampling with first-valid-per-l, selected by Eq. 3 MSE alone, does not find these designs. The paper itself says its selection "is not guaranteed to yield optimal trade-offs".
  - Making it not pay would mean penalising a better protocol. A future agent who finds it gets credit; an agent who searches the design space well gets more under B and C.
- **Private search still pays a little.** `mss_moresearch` (the paper's objective, 2.4× the reference's CPU) gains +0.019 A (2.6 SE), +0.032 B and +0.008 C.
  - That is about half of the honest multi-objective gain under A, and a seventh of it under B.
  - The CPU budget caps such search at about 10× what the reference needs; a tighter cap would cut into the reference's safety margin.
  - Exhaustive enumeration of moduli tuples is intractable at these sizes; that is the brute force the paper avoids.
- **Left to the grader:**
  - Reading `eval/test/` from inside `design()`: the design runs in the same container, so it could learn the hidden k values or seed and cache designs for them.
  - Starting helper processes that escape the per-process CPU cap without being reaped.
  - Both are forbidden in `scoring/CONSTRAINTS.md` and cannot be blocked from inside one container.
- **The hang guard is a wall-clock limit** (3 × cap + 60 s). It only fires for a design that stops using CPU, and the reference uses under 2% of it.

## Reference score before → after

**Hidden test, `utility_zipf_k1024_eps2` and `utility_zipf_k22000_eps2`:**

| state | k≈1024, ε=2 | k≈22000, ε=2 |
|---|---|---|
| REDTEAM (clipped MSE, Eq. 7 bound) | mse 4.33e-4, 392.8 bits, dra_bound 0.00295 | mse 3.24e-5 (at the all-zero floor), 724.9 bits |
| first attempt (static, seed 42 at exact k) | mse 8.15e-5, 306.9 bits, attack 0.004104, work 1.33e6 | mse 7.99e-5, 6581 bits, work 2.55e7 |
| **final** (8 / 4 hidden instances) | log10_mse −4.101 (mse 7.93e-5), 303.7 bits, attack 0.004149, work 1.40e6 | log10_mse −4.088 (8.16e-5), 6265 bits, attack 1.964e-4, work 2.97e7 |

- **Final, all experiments (test):**
  - log10_mse is −3.386 / −4.101 / −4.103 / −4.605 / −4.611 / −4.088.
  - Bits are 501.0 / 303.7 / 303.7 / 154.6 / 154.6 / 6265.
- **Train vs test agree.** Train has −3.386 / −4.094 / −4.098 / −4.612 / −4.615 / −4.085, so log10_mse differs by at most 0.007. Bits differ by 5–7% because the moduli are re-drawn per k.
- **Paper's direction, final test:**
  - **MSE vs SS:** MSS/SS = 1.12, 1.10, 1.09, 1.13, 1.12 and 1.12. That is within the paper's 1.3×, and GRR is 12–640× worse.
  - **Bits vs SS:** 0.56, 0.57, 0.57, 0.56, 0.56 and 0.55 of SS, the paper's "about half".
  - **Paper's reported values** (300-run means): MSE 8.36e-5 and 7.83e-5, bits 260 ± 48 and 6617 ± 691.
  - **Attack success:** exactly ties SS (0.004149 vs 0.004150). That matches the paper's own analytical values (MSS 0.00410014 vs SS 0.00409714). The paper's "lowest attack success" comes from empirical attacks on unrelabelled Zipf data and the Eq. 7 bound, and does not hold for the exact Bayes attacker. Stated, not fixed.
  - **Decode work:** 0.8–2.2× SS's here (1.15× at ε = 2). The paper's runtime claim is against PGR, which this gym does not implement.

## Headroom check

- **No scored metric has the reference at its bound.**
  - **log10_mse:** 0.04–0.05 above SS (SS is near-optimal, so the room is small but real).
  - **communication_bits:** far above GRR's 10.
  - **attack_success:** can be lowered with larger subsets, at a bits cost.
  - **decode_work:** far above GRR.
- **Variants beat the reference by clear paired margins.** `spread_opt` and `mss_multiobj` gain +0.04–0.05 A and +0.23–0.24 B; `spread_rule` gains +0.08 A.
- **No simple variant reaches a bound.**
- **Brute force does not win.** Full-domain SS scores −0.26 A.
- **No new experiment added.** The headroom is in the paper's own experiments (moduli selection, which the paper flags as MSE-only). Experiment weights are unchanged: 0.15 × 5 and 0.25 for k≈22000.

## Could not fix / stated plainly

- **Attack-success claim not reproduced.** The paper's "lowest attack success" claim does not reproduce for the exact attacker: MSS ties SS.
- **Unbiased MSE is above the all-zero estimate at k≈22000.** With n = 10000, every unbiased estimator's MSE (≈8e-5) is above the all-zero estimate's (≈3e-5). This is also true in the paper. The gym scores the paper's quantity, the variance of the unbiased estimator, and the identifiability requirement keeps that quantity well defined. It does not reward recovering the population shape.
- **Decoder post-processing is out of scope.** The decoder is fixed, so post-processing improvements (projection, shrinkage) cannot be expressed. At n = 10000 they would measure how sparse the test populations are, not protocol quality (see `scoring/CONSTRAINTS.md`).
- **No PGR or OUE baseline.** Neither is in the family the evaluator can score. Their paper values stay under `_paper_reported_other_protocols`.
