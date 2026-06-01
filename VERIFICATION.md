# Verification Report

## Initial Assessment

The workspace claimed `secondary_claims`. That milestone is justified: the implementation runs the paper's actual ModularSubsetSelection pipeline, compares it against GRR and SS, and has completed reproduced results across four `k=1024` core settings plus one `k=22000` large-domain setting.

Validation was already mostly healthy: `eval/` and `data/` do not import from `method/`, evaluation reads existing output artifacts, train/test score files exist, and `python validate.py --compare` passes.

## Issues Found

- **Minor:** `briefing/evaluation.md` still described wall-clock server decoding time as an evaluation metric. Wall-clock runtime is hardware-dependent, so it should not be a scored target.
- **Minor:** `scores.json` did not include the population-level error metrics declared in `reference.json`, even though the standard evaluator had been extended to compute them.
- **Minor:** `reference.json` used approximated/formula-derived reference values where plotted paper values were not directly extractable, but this was not documented in the JSON itself.
- **Cosmetic:** A root-level Python cache directory and core dump were present from earlier local execution.

## Fixes Applied

- Reworded `briefing/evaluation.md` to use machine-independent decoding effort as the scored concept and leave wall-clock timing as an unscored diagnostic only.
- Made `eval/evaluate_outputs.py` compute population distributions without importing NumPy, then regenerated `scoring/scores.json` from the existing output artifacts so `population_mse` and `population_l1` are present.
- Added `notes` fields to `scoring/reference.json` explaining that some reference values are paper formulas or approximate targets because exact plotted values are unavailable from the markdown.
- Removed the root-level cache/core dump artifacts.
- Re-ran `scripts/download.sh`, shell syntax checks, `python validate.py --compare`, and `python validate.py`; all passed.

## Final Judgment

The workspace is ready to serve as a research gym. From-scratch agents can use the method-agnostic problem, data, and evaluation files without seeing the paper method; improve-mode agents can inspect the MSS implementation and compare against the existing baseline artifacts. The main limitation is scope: the gym covers GRR/SS/MSS on a reduced experiment set rather than the full paper sweep with PGR and OUE.

- Milestone: secondary_claims
- Ready for gym use: yes
- Confidence: medium
- Key limitation: reduced synthetic experiment matrix and no local PGR/OUE baseline implementations
