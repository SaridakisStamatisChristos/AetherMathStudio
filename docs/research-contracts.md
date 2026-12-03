# Research successor contracts

The original baseline is preserved. The execution plan is docs/expansion-execution-plan.md. All existing acceptance gates remain in the release workflow.

- G: finite bisection requires a residual; scalar optimizer is local; interpolation does not extrapolate; FFT samples exclude endpoint, with DC and Nyquist amplitudes counted once; quadrature refinement is not a proof of integrability.
- H: curvature is a finite-difference estimate; zero-speed and invalid values masked. Homology computes finite simplicial closure, exact ranks over F2, and boundary-square-zero, not integral torsion. Ripser is optional, bounded to 150 points, and thresholded infinite deaths mean surviving to cutoff. Seams are numerical residuals.
- I: heat and wave use zero Dirichlet conditions and reject incompatible initial values or unstable CFL. Poisson solves the negative Laplacian. Manufactured refinement uses sine-mode analytic references; reported rates apply to those cases.
- J: weights nonnegative, Dijkstra and deterministic Kruskal, exact integers returned as decimal strings; CA rule and boundary explicit, CPU canonical.
- K: panels use the same renderer; formula steps prove equality only in the supported rational-polynomial grammar. Timeline endpoint excluded from rendered frame schedule, inclusive for preview. Integer tracks require step interpolation. Project timelines persist independently as snapshots; editing the scene does not silently overwrite a saved timeline. Frame playback loads actual generated PNG files. Sample inspector selects at most 200 evenly spaced actual numerical coordinates, not arbitrary cursor interpolation.
- L: native and CUDA backends are optional for CA only, with restart from original input on backend failure. GPU arithmetic probe is not a performance claim. Numba parity and timings must be observed in CI. Extensions are declarative bindings to registered kinds, not arbitrary plugins or Python code. Experiments use bounded runs, spec/environment/source identity, atomic row hashes, exclusive OS locks, and fail closed on corrupt or incompatible checkpoints. OS lock survives as an empty file but is released on process death; resume uses the same spec and environment.

## Interoperability

The CLI handoff emits a source PNG, scene, provenance manifest, AetherRendering storyboard, AetherCartoonStudio narration screenplay/cast and, for compatible sampled 2D results, a native AetherMotionStudio plot request containing at most 24 genuine computed sample points. The pinned consumer contracts are exercised in scripts/interop_check.py. The Rendering/Cartoon storyboard interfaces do not carry the generated figure as native scene geometry; the figure is separate. Neither validation nor parsing establishes actual consumer video encoding. AetherLife checkpoint interchange uses its installed trusted API; it verifies restore and CI verifies transition parity. No consumer repositories are modified.

## Release evidence

Scoped checks: 47059925450, 47060243169, 47060772460, 47061210030, 47061607427, 47062257478. Full CI is required on the exact current revision. Mandatory new jobs cover optional research backends and pinned consumers. GPU hardware execution requires actual hardware and cannot be inferred from CPU fallback; no release tag or merge on incomplete evidence.
