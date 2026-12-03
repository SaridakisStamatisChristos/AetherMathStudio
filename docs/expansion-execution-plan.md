# AetherMathStudio — A–F closure and G–L execution plan

Source: original Master Implementation Handoff §§0–11, recovered from the conversation file (67,027 bytes). Authorization: continue A–F closure and implement G–L. Baseline: 42441dfd316875b950a0c75f7084ae80ab0dc32f, run 47058222676, seven jobs green, 59 tests per OS/Python cell. Preserve the baseline; no release or merge without exact-head evidence.

## Order and controls
1. P0: close v1 gaps in a successor branch rooted at the verified head. All existing tests retained. Scoped Linux tests on each logical batch; full required seven-job matrix at final integration or necessary closure gates. No claim that a passing old revision verifies new code.
2. G → H/I/J (independent math slices) → K (depends on all scene result contracts) → L (profile after integration, then optional acceleration/extensions/checkpoint). User authorizes expansion now; any outstanding A–F defects remain explicit blockers, not waived. Every slice must be typed, CLI/API/gallery/render reachable, and tested.
3. No new cloud services; CPU path remains canonical; no raw user-code execution. Preserve v1 JSON compatibility via optional defaults and reject unknown versions. All paths restricted, budgets checked before allocation, results carry method and diagnostics; exact integers represented as strings where browser precision would be lost.
4. Use SciPy for trusted numerical kernels, bounded algorithms for exact GF(2)/graph/combinatorics; isolate any optional dependency. No claim of external adapter compatibility before actual consumer test.
5. Every row below is OPEN until a corresponding executed gate. For each commit record failure, fix, rerun and exact SHA. R7 requirement ledger, Algorithm Foundry analytic oracles, adversarial and assurance review used at artifact boundaries; no simulated independent runtime.

## P0 — v1 closure
| ID | Implementation | Acceptance |
|---|---|---|
| P01 | structured stable errors, concise UI, strict JSON and shape checks | malformed input, boundary and worker errors; no raw traceback |
| P02 | calculus symbolic substitution value, boundary derivatives, secants and domain caveats; matrix/field/probability additional oracle tests | analytic derivative, one-sided/cusp, ill-conditioned residual, quantile inversion, ODE failure |
| P03 | viewport fit, pan both axes, sampled coordinate inspector, camera reset, expression removal, keyboard and stale state | browser navigation and sample values from computed arrays |
| P04 | persisted versioned multi-track timelines, editable keyframes, playback/scrubbing, per-frame validation, animation templates | multi-track interpolation, reload, frame counts, playback real frames |
| P05 | provenance sidecars with renderer/dimensions/hash, numeric masks and export no-overwrite, sweep comparison plot | decode, verify hashes, atomic failure, repeat seed |
| P06 | lifecycle tests: queued/running cancellation, shutdown, timeouts, path/symlink, import, undo/reload, artifact retention | tests with independent assertions; clean install/wheel and full browser + publishing matrix |
| P07 | complete A1–F5 traceability, actual screenshots, manifests, docs, benchmark evidence and release candidate | exact revision green; visual inspection; no unsupported license/tag |

## Campaign G — advanced numerical mathematics
| ID | Contract / implementation | Gate |
|---|---|---|
| G1 | bracketed bisection/Brent; finite sign-changing endpoints, bounded iterations, residual and bracket; distinguish pole from root | sqrt(2), endpoint root, no bracket, discontinuous sign change |
| G2 | bounded scalar optimization, report convergence/iterations, no global-optimality claim | quadratic, boundary minimum, nonfinite objective |
| G3 | sorted unique knots, linear/PCHIP/cubic interpolation, no extrapolation unless explicit, error sample | polynomial, knots exact, duplicate rejection |
| G4 | uniform periodic sampling endpoint excluded, rFFT normalized by N, one-sided amplitude DC/Nyquist convention, reconstruction | sine amplitude, DC, Parseval and odd/even lengths |
| G5 | composite trapezoid/Simpson refinement, independent analytic reference and observed convergence; no improper integral guarantee | polynomial, order ratios, pole rejection |

## Campaign H — geometry and topology research
| ID | Contract / implementation | Gate |
|---|---|---|
| H1 | Euclidean construction scene: triangle, circumcenter, incenter, perpendicular bisectors, reject collinear input; editable vertices | equidistance and angle bisectors |
| H2 | parametric plane curvature, finite derivatives and mask zero-speed, circle oracle | circle 1/R, straight line 0, singular point |
| H3 | explicit simplicial closure, bit-packed GF(2) boundary columns, ranks, Betti numbers through dimension 2, verify d²=0 | point, circle, disk, sphere, glued torus; independent small dense rank |
| H4 | Vietoris–Rips persistence on bounded finite point cloud via pinned trusted backend (Ripser if available), H0/H1 bars including infinity as null | square/cluster fixtures, distance scaling, backend absent explicit |
| H5 | seam mismatch measured from parameterized sphere/torus/Möbius; distinguish geometric residual from topological certificate | reversed Möbius seam, perturbed fixture, mesh incidence |

## Campaign I — PDE and scientific computing
| ID | Contract / implementation | Gate |
|---|---|---|
| I1 | 1D heat FTCS on uniform Dirichlet grid, r=alpha dt/dx²≤1/2, stable step selection or rejection, explicit initial compatibility | sine eigenmode, refinement, invalid CFL |
| I2 | wave centered scheme, first step using initial velocity, CFL c dt/dx≤1, fixed boundaries | standing wave, stability rejection |
| I3 | 2D Poisson -Δu=f, zero Dirichlet, sparse Kronecker finite difference solve, residual | manufactured sine solution, order 2 |
| I4 | grid/time refinement report with independently specified exact solutions, observed errors and rates, no blanket convergence claims | analytical heat/wave/Poisson cases |
| I5 | shared renderer heatmap, selected time slice and timeline track; actual frame export | correct time indexing and probe |

## Campaign J — discrete mathematics
| ID | Contract / implementation | Gate |
|---|---|---|
| J1 | typed bounded graph (integer vertex IDs, directed flag, finite weights), BFS/DFS and editable edge list | disconnected/cyclic fixture |
| J2 | Dijkstra nonnegative weights, Kruskal undirected minimum spanning forest, deterministic tie break | Floyd-Warshall and exhaustive small spanning trees, negative rejection |
| J3 | exact bounded binomial/Pascal and recurrence visualization, exact values as strings | math.comb and independent recurrence |
| J4 | Euclidean gcd, modular exponentiation, extended gcd/inverse with existence, explicit bit caps | Bezout identity, Python pow parity, noncoprime rejection |
| J5 | bounded binary cellular automata, explicit boundary/rule/seed; actual AetherLife interchange adapter only after inspecting its live schema and testing | blinker/glider fixtures; consumer roundtrip |

## Campaign K — advanced authoring
| ID | Contract / implementation | Gate |
|---|---|---|
| K1 | multi-panel scene composition with bounded children, renderer consumes computed results; no recursive compositions | panel render and matching data |
| K2 | camera and annotation tracks, deterministic keyframes, text-only annotations, persisted timeline | interpolation/frame tests |
| K3 | formula transformation steps with explicit equivalence evidence/caveats, no proof from animation | actual CAS or algebraic checks, domain warnings |
| K4 | editable textbook/lecture templates, aspect/print presets, export via shared engine | real PDF/PNG/video samples |
| K5 | inspect actual AetherRendering/MotionStudio/CartoonStudio schemas, implement versioned adapters and run consumer tests | exact consumer revision and real imports; absent repo contract remains blocked |

## Campaign L — performance and extensibility
| ID | Contract / implementation | Gate |
|---|---|---|
| L1 | profile fixed workloads, preserve raw timings and correctness, optimize measured bottlenecks only | before/after equivalent workload, no fabricated speedup |
| L2 | optional compiled kernel for bounded workload; CPU reference and explicit detection | build in CI, scalar/differential parity, fallback |
| L3 | optional GPU backend (CuPy or equivalent), never required, actual device probe and fallback | CPU fallback verified; actual GPU parity only if hardware available |
| L4 | bounded declarative extension definitions mapped to existing trusted engine; no arbitrary user code, explicit version and caps | malicious schema, invalid kind, budget rejection |
| L5 | durable checkpointed experiments, immutable spec digest, atomic per-run results, resume mismatch rejection, deterministic replay; bounded batch | interruption/resume, corrupt checkpoint, independent benchmark |
 
## Dependency topology
scene schema → expression IR → engines (G/H/I/J) → results → shared renderer → authoring (K) → exports/API/gallery; experiments and acceleration (L) wrap established contracts. Retain all v1 tests and preserve branch history. Optional GPU hardware and external adapter availability are separate evidence gates. Security/compliance cloud infrastructure not applicable to local-only scope. No license selection without authority.

## Commands
Development: python -m pip install -c requirements.lock -e ".[test]"; python -m pytest -q tests/test_core.py tests/test_science.py tests/test_adversarial.py tests/test_workflows.py tests/test_server.py; add new domain test modules as committed. Final: existing release.yml 4 core/wheel cells, 2 Chromium cells, publishing/FFmpeg plus expansion gates. Review actual logs, download screenshots, compare current SHA; keep PR draft until acceptance.
