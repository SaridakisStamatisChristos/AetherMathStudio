# Campaign evidence ledger

Baseline repository empty; initialized main then development isolated on feature/v1-core-studio, draft PR #1. No license selected. G–L were untouched at baseline. The authorized successor is feature/v1-closure-research, draft PR #2.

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

## Full-run repair record
[Run 47057094990](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47057094990), commit 2c370f5249ae4c6e9bb51b0b2e5e60350c4c207c: each OS/Python cell had 57 tests pass and one real HTTP body replay failure. Ubuntu browser failed setup because ubuntu-latest resolved to unsupported Ubuntu 26.04 for pinned Playwright. Publishing job passed and generated actual PNG/SVG/PDF/NPZ/CSV/JSON, sweep, 1080p H.264 and 10s 720p H.264/240-frame video. Artifacts inspected in the tool environment; plot labels were small at publication resolution and fractal exterior low contrast. Fixes: pure ASGI replay with strict JSON and body limit, pin Ubuntu 24.04 LTS, add cancellation regression, scale typography with figure dimensions and improve escape color normalization. Full dependent gates must rerun.


## Research successor
Original A–F baseline 42441dfd: [7/7 green](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47058222676).
P0 closure code adds structured errors, sampled inspector, axis pan/reset, timeline persistence and frame playback, symbolic substitution and endpoint derivative, provenance and sweep plots. G–L implementation and test gates are mapped in [execution plan](expansion-execution-plan.md) and [research contracts](research-contracts.md). Scoped runs 47059925450, 47060243169, 47060772460, 47061210030, 47061607427, 47062257478 succeeded on their respective commits. Full matrix must establish exact-head evidence including optional dependencies and actual consumer contracts. GPU hardware and external native video composition limitations remain explicit; do not infer them from CPU CI.
