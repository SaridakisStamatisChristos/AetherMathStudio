# Campaign evidence ledger

Baseline repository empty; initialized main then development isolated on feature/v1-core-studio, draft PR #1. No license selected. G–L untouched.

Observed scoped Ubuntu 3.11 core CI: [run 47054768100](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47054768100), commit 70bb4a306d2bfda8918a6680c30ef2f110067d85: 28 passed (1.64s). [Run 47055135527](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47055135527) also succeeded, but exercised only the then-scoped core/science suite, not newly added workflows. Later modifications invalidate exact revision verification until re-run.

| Campaign | Implementation surface | Evidence gate |
|---|---|---|
| A1–A5 | schema/expression/core/render/CLI; tests/test_core.py | Full matrix, safe language, actual figures |
| B1–B5 | science.py, symbolic.py, science_render.py | Independent analytic fixtures, discontinuities, residuals, ODE refinement |
| C1–C5 | science.py, gallery; tests/test_science.py and adversarial | Scalar escape parity, topology gluing, probability, surfaces |
| D1–D5 | server/jobs/worker/projects/web | Process lifecycle, local boundary, real browser and two viewport screenshots |
| E1–E5 | workflows, CLI, export, gallery | Strict data roundtrip, sweep, timeline, actual FFmpeg/ffprobe, 4K |
| F1–F5 | tests, release workflow, docs, benchmark scripts | Exact head CI, visual inspection, requirement closure, no release tag before verification |

All current revision gates remain UNVERIFIED until run. Release workflow is intentionally mandatory across Windows/Ubuntu × Python 3.11/3.12, plus browser both OS and actual publishing. Screenshots are actual runtime evidence only if produced by the browser job and inspected. No benchmark performance assertion until raw output observed. Known limitations needing assessment before declaring v1.0: richer scene-level error codes/diagnostics; independent UI cancellation/import verification; visual inspection; fully pinned cross-platform transitive environment; finer calculus singularity and symbolic-domain handling; multiple keyframes UI editing and progress indicators. No unconditional v1.0 claim.
