<div align="center">

<img src="docs/images/aethermathstudio-banner.svg" alt="AetherMathStudio — local mathematical research and publishing workbench" width="100%">

[![Version](https://img.shields.io/badge/version-1.0.0rc1-5679c5)](pyproject.toml)
[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776ab)](pyproject.toml)
[![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20Ubuntu-447d96)](#quick-start)
[![Runtime](https://img.shields.io/badge/runtime-local%20%2F%20CPU%20first-23856e)](#design-principles)
[![Verified CI](https://img.shields.io/badge/verified%20CI-9%2F9%20passed-23856e)](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47064749051)
[![Gallery](https://img.shields.io/badge/editable%20scenes-57-7963b5)](src/aethermathstudio/examples)

**Explore mathematics. Run reproducible experiments. Publish scientific visuals.**

[Quick start](#quick-start) · [Mathematical atlas](#mathematical-atlas) · [Capabilities](#capabilities) · [Architecture](#architecture) · [CLI](#headless-cli) · [Evidence](#verification-and-benchmarks) · [Roadmap](#roadmap)

</div>

---

## What is AetherMathStudio?

AetherMathStudio is a **local-first mathematical visualization, scientific experimentation and educational publishing studio**. It combines an interactive browser workbench, a typed mathematical scene model, a safe expression compiler, numerical and symbolic engines, and a common scientific rendering pipeline. The same scene can be edited in the browser, computed from the command line, exported as numerical data, rendered as a publication figure, animated with keyframes, or used in a reproducible experiment.

The project is designed for mathematical exploration, university teaching, computational research, textbook illustrations, and scientific videos. No Blender, Node build, hosted inference API, subscription or account is required. CPU operation is the reference path; optional compiled and GPU cellular-automaton backends do not replace it.

The integrated A–L research edition is on `main`. Its source tree was verified by all nine release jobs; the package version remains `1.0.0rc1`, not a final tagged release.

## Mathematical atlas

<img src="docs/images/mathematical-atlas.svg" width="100%" alt="Six mathematically generated illustrations: harmonic waves, Gaussian surface, Lorenz attractor, Mandelbrot escape times, heat eigenmode and torus">

*These are independent mathematical illustrations of representative scene families, generated for this README; they are not screenshots of the application. Actual browser screenshots and engine-rendered PNG/PDF/SVG figures, data, frame sequences and videos are in the [consolidated CI artifacts](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47064749051#artifacts).*

### Explore the editable gallery

The packaged gallery has **57 JSON scene files** (56 selectable without optional Ripser). Each is an editable mathematical specification rather than a fixed image.

| Explore | Example scenes |
| --- | --- |
| Functions and calculus | [Harmonics](src/aethermathstudio/examples/harmonics.json), [tangent](src/aethermathstudio/examples/tangent.json), [Riemann sums](src/aethermathstudio/examples/riemann.json), [poles](src/aethermathstudio/examples/poles.json) |
| 3D surfaces and geometry | [Gaussian](src/aethermathstudio/examples/gaussian.json), [saddle](src/aethermathstudio/examples/saddle.json), [Möbius strip](src/aethermathstudio/examples/mobius.json), [torus](src/aethermathstudio/examples/periodic-torus.json) |
| Dynamics and fractals | [Lorenz](src/aethermathstudio/examples/lorenz.json), [pendulum](src/aethermathstudio/examples/pendulum.json), [Mandelbrot](src/aethermathstudio/examples/mandelbrot.json), [Julia](src/aethermathstudio/examples/julia.json) |
| Numerical analysis | [Root finding](src/aethermathstudio/examples/root-sqrt2.json), [FFT](src/aethermathstudio/examples/fourier-spectrum.json), [interpolation](src/aethermathstudio/examples/interpolation-knots.json), [quadrature](src/aethermathstudio/examples/quadrature-convergence.json) |
| PDE and topology | [Heat equation](src/aethermathstudio/examples/heat-sine.json), [wave equation](src/aethermathstudio/examples/wave-sine.json), [Poisson](src/aethermathstudio/examples/poisson-sine.json), [homology](src/aethermathstudio/examples/homology-tetrahedron.json) |
| Discrete mathematics | [Shortest paths](src/aethermathstudio/examples/graph-paths.json), [Pascal triangle](src/aethermathstudio/examples/pascal-triangle.json), [modular powers](src/aethermathstudio/examples/modular-powers.json), [cellular automata](src/aethermathstudio/examples/cellular-glider.json) |
| Probability and education | [Monte Carlo](src/aethermathstudio/examples/monte-carlo.json), [normal distribution](src/aethermathstudio/examples/normal.json), [formula transformations](src/aethermathstudio/examples/formula-polynomial.json), [lecture panels](src/aethermathstudio/examples/lecture-wave.json) |

[Browse all 57 scene files →](src/aethermathstudio/examples)

## Quick start

### Requirements

- Windows PowerShell or Ubuntu, with **Python 3.11 or 3.12** and `pip` / `venv`.
- A modern browser for the workbench.
- FFmpeg and ffprobe for MP4 export only; static plots, computation and numbered PNG frames work without them.
- Internet access for the initial dependency installation, unless you prepare a matching offline wheelhouse.

Clone the repository:

```bash
git clone https://github.com/SaridakisStamatisChristos/AetherMathStudio.git
cd AetherMathStudio
```

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
.\aethermath.ps1 serve
```

### Ubuntu

```bash
sudo apt install python3-venv ffmpeg
bash install.sh
bash aethermath.sh serve
```

Use a supported Python version; the installer creates a local `.venv`. On Windows, install a trusted FFmpeg build and put both executables on PATH for video exports. Open **http://127.0.0.1:8765/** after the server starts. Stop it with Ctrl+C.

### Optional research backends

In the checkout, after installation:

```powershell
.\.venv\Scripts\python.exe -m pip install -c requirements.lock -e ".[research,native]"
.\aethermath.ps1 doctor
```

On Ubuntu:

```bash
.venv/bin/python -m pip install -c requirements.lock -e ".[research,native]"
bash aethermath.sh doctor
```

Ripser enables persistent homology. Numba enables the optional compiled binary cellular-automata path. CuPy is separately installed only when compatible CUDA hardware and drivers are available. `doctor` reports backend availability; unavailable acceleration falls back to CPU where implemented.

## Capabilities

### A–F — Core mathematical studio

| Area | Implemented capabilities |
| --- | --- |
| Functions and curves | Explicit functions, parametric curves in 2D and 3D, polar plots, implicit contours, scalar and parametric surfaces |
| Calculus | Numerical derivatives and tangent lines, signed integration and unsigned area, midpoint Riemann sums, supported elementary symbolic operations and substitution |
| Linear algebra | 2×2 and 3×3 transformations, determinants, SVD, eigenpairs, linear solves and residual diagnostics |
| Dynamical systems | Vector fields, divergence, curl, bounded streamlines, RK4/RK45 ODE integration and multiple initial states |
| Complex analysis | Domain coloring, Mandelbrot and Julia escape-time computation |
| Geometry and topology | Euclidean primitives, transformations, sphere, torus, Möbius strip, finite simplicial closure |
| Probability | Normal, uniform, exponential, binomial and Poisson models; seeded PCG64 sampling and Monte Carlo π |
| Interactive workbench | Gallery, parameter controls, editable expressions, mathematical diagnostics, sampled-data inspection, camera controls, pan/reset, saved projects and timelines |
| Publishing | PNG, SVG, PDF, CSV, JSON, NPZ, parameter sweeps, PNG frame sequences and FFmpeg H.264 MP4 |

### G–L — Research edition

| Campaign | Research engine | Scientific scope |
| --- | --- | --- |
| G | Advanced numerical mathematics | Bracketed bisection and residual acceptance, bounded scalar optimization, linear/PCHIP/cubic interpolation, normalized real FFT, trapezoid/Simpson quadrature refinement |
| H | Geometry and topology | Triangle centers, finite-difference curvature, exact GF(2) boundary matrices and Betti numbers, optional Ripser persistent homology, numerical mesh seam residuals |
| I | PDE and scientific computing | Explicit 1D heat and wave solvers with stability guards, sparse Poisson solve, manufactured sine-mode convergence, time slices and field animation |
| J | Discrete mathematics | BFS/DFS, nonnegative Dijkstra, deterministic Kruskal, exact integer recurrences and modular arithmetic, binary cellular automata and AetherLife interchange |
| K | Advanced authoring | Multi-panel layouts, exact rational-polynomial formula steps, camera/annotation tracks, lecture and textbook templates, Aether video handoffs |
| L | Research performance and extensibility | CPU reference, optional Numba/CuPy for CA, bounded declarative scene extensions, resumable experiment checkpoints, benchmark evidence |

Read the [mathematical contracts](docs/math-contracts.md), [research contracts](docs/research-contracts.md) and [G–L execution plan](docs/expansion-execution-plan.md) for precise domains and limitations. These are bounded research methods, not a general-purpose computer algebra system or formal proof engine.

## Architecture

```mermaid
flowchart TB
    subgraph Inputs["User interfaces"]
      direction LR
      UI["Local browser studio"]
      CLI["Headless CLI"]
      SDK["Python package"]
    end
    UI --> API["FastAPI · loopback only"]
    API --> JOB["Bounded subprocess worker"]
    API --> PROJ["Atomic JSON projects"]
    CLI --> SPEC
    SDK --> SPEC
    JOB --> SPEC["Typed scene / Pydantic validation"]
    SPEC --> IR["Restricted expression AST → numeric IR"]
    IR --> CORE["Mathematical computation"]
    subgraph Engines["Scientific engines"]
      direction LR
      A["Calculus · algebra · ODE"]
      B["Fractals · topology · PDE"]
      C["Numerics · discrete · CA"]
    end
    CORE --> A & B & C
    A & B & C --> RESULT["Typed arrays · validity masks · diagnostics · hashes"]
    RESULT --> RENDER["Shared Matplotlib / Agg renderer"]
    RESULT --> DATA["JSON · CSV · NPZ"]
    RENDER --> VIEW["Browser preview"]
    RENDER --> FIG["PNG · SVG · PDF"]
    RENDER --> FRAMES["Numbered PNG frames"]
    FRAMES --> VIDEO["FFmpeg + ffprobe · MP4"]
    SPEC --> EXP["Sweeps · timelines · resumable experiments"]
    EXP --> CORE
    RESULT --> HANDOFF["Aether interchange"]
    classDef in fill:#193b50,stroke:#599bb7,color:#e7f7ff
    classDef core fill:#164a43,stroke:#60c8a9,color:#e3fff6
    classDef out fill:#392d57,stroke:#aa92da,color:#f1e9ff
    class UI,CLI,SDK,API,JOB,PROJ in
    class SPEC,IR,CORE,A,B,C,RESULT,EXP,RENDER core
    class DATA,VIEW,FIG,FRAMES,VIDEO,HANDOFF out
```

### Design principles

**One mathematical contract.** Interactive previews, headless computation and publishing use validated scene specifications and shared mathematical results. Renderers consume numerical arrays instead of silently implementing separate equations.

**Local and reproducible.** Scene definitions, explicit seeds, numerical methods, validity masks, output hashes and provenance manifests support repeatable experiments. Semantic reproducibility is not a claim of byte-identical cross-platform images.

**Bounded execution.** A restricted expression language does not evaluate arbitrary user Python. The loopback server checks Host/Origin, uses a local session token for writes and bounds workloads. It is not a public network service or isolation from malicious processes running as the same OS user.

**CPU-first computation.** Optional backends are selected explicitly in supported cellular-automaton models; a failure restarts from the original state using the CPU implementation. General-purpose GPU acceleration is not implemented.

## From equation to experiment to publication

```mermaid
flowchart LR
    A["Choose/edit scene"] --> B["Validate & compute"]
    B --> C["Inspect graph, arrays, diagnostics"]
    C --> D{"Workflow"}
    D --> E["Static figure"]
    D --> F["Parameter sweep"]
    D --> G["Keyframed animation"]
    D --> H["Checkpointed experiment"]
    F --> I["Comparison plot & report"]
    G --> J["PNG frames → MP4"]
    H --> K["Resume verified rows"]
    E & I & J & K --> L["Reproducible outputs + manifests"]
```

### Interactive workflow

1. Start the server and select a gallery scene.
2. Edit expressions, parameters, view settings and the relevant model fields.
3. Compute a preview and inspect diagnostics or sampled numerical values.
4. Save the project, add scenes and save timeline snapshots.
5. Export a figure, data file, parameter sweep, frame sequence or animation.

Project storage defaults to `~/.aethermathstudio/projects`. Browser job artifacts belong to the local session; download or copy durable results before cleanup. CLI outputs use explicit paths and refuse to replace existing artifacts.

### Reproducible scene example

```json
{
  "schema_version": 1,
  "id": "harmonics",
  "kind": "function_2d",
  "title": "Harmonic superposition",
  "parameters": [
    {"name": "a", "value": 0.5, "min": 0, "max": 2, "step": 0.05}
  ],
  "model": {
    "expressions": ["sin(x)+a*sin(3*x)", "sin(x)"],
    "samples": 2000
  },
  "seed": 42
}
```

Change `a` to investigate superposition. This follows the packaged [harmonics example](src/aethermathstudio/examples/harmonics.json). A finite sample grid may miss high frequencies and does not establish a mathematical proof.

## Headless CLI

The examples below use the activated virtual environment; alternatively use `bash aethermath.sh` or `.\aethermath.ps1` instead of `python -m aethermathstudio`.

```bash
python -m aethermathstudio doctor
python -m aethermathstudio validate examples/harmonics.json
python -m aethermathstudio compute examples/harmonics.json --output outputs/harmonics.json

# Publication figure
python -m aethermathstudio render examples/mandelbrot.json --format png --width 1920 --height 1080 --output outputs/mandelbrot.png
python -m aethermathstudio render examples/harmonics.json --format svg --output outputs/harmonics.svg

# Parameter sweep with reports and comparison plot
python -m aethermathstudio sweep examples/lorenz-sweep.json --output outputs/lorenz-sweep

# Scientific animation
python -m aethermathstudio animate examples/wave-animation.json --output outputs/wave.mp4
python -m aethermathstudio animate examples/heat-animation.json --output outputs/heat.mp4
python -m aethermathstudio animate examples/wave-animation.json --frames --output outputs/wave-frames

# Resumable experiments
python -m aethermathstudio experiment examples/harmonic-experiment.json --output outputs/experiment
python -m aethermathstudio experiment examples/harmonic-experiment.json --output outputs/experiment --resume

# Video-engine interchange
python -m aethermathstudio handoff examples/harmonics.json --output outputs/handoff
```

| Command | Purpose |
| --- | --- |
| `serve` | Start the loopback web workbench |
| `doctor` | Inspect dependencies, backend capabilities and output locations |
| `validate` | Validate a scene and print canonical JSON |
| `compute` | Export a numerical result as JSON |
| `render` | Export PNG, SVG, PDF, CSV, JSON or NPZ |
| `sweep` | Evaluate a parameter sweep and publish a report |
| `animate` | Encode H.264 MP4 or emit numbered PNG frames |
| `experiment` | Execute a bounded, checkpointed experiment; `--resume` verifies compatibility |
| `expand` | Resolve a registered declarative extension to a validated scene |
| `aetherlife` | Export a compatible cellular-automaton checkpoint via installed AetherLife API |
| `handoff` | Produce source image, scene, provenance and supported video-engine requests |

Full command help: `python -m aethermathstudio --help` or `python -m aethermathstudio render --help`.

### Export formats

| Format | Use |
| --- | --- |
| PNG | Raster figures, slides, video assets; configurable size and transparency |
| SVG / PDF | Scalable figures and print-ready documents where renderer supports vector elements |
| CSV | Long-form numerical samples with real/imaginary values and validity |
| JSON | Scene/result metadata, numerical data and diagnostics |
| NPZ | Typed numerical arrays, masks and manifest; no pickle loading required |
| PNG sequence | Individual rendered animation frames |
| MP4 | FFmpeg H.264 / yuv420p, validated with ffprobe |

See [API and formats](docs/api.md) for the local API and persistence contracts.

## Aether ecosystem

```mermaid
flowchart TB
    M["AetherMathStudio · typed mathematical scenes"]
    M --> L["AetherLife · CA checkpoint interchange"]
    M --> R["AetherRendering · storyboard contract"]
    M --> C["AetherCartoonStudio · narration screenplay / cast"]
    M --> S["AetherMotionStudio · compatible sampled 2D plot request"]
    M --> P["Independent figure, data, animation and provenance"]
    classDef studio fill:#164a43,stroke:#60c8a9,color:#e3fff6
    class M studio
```

| Integration | Verified boundary |
| --- | --- |
| [AetherLife](https://github.com/SaridakisStamatisChristos/AetherLife) | Checkpoint restore and transition parity using its trusted API |
| [AetherRendering](https://github.com/SaridakisStamatisChristos/AetherRendering) | Pinned storyboard validation |
| [AetherCartoonStudio](https://github.com/SaridakisStamatisChristos/AetherCartoonStudio) | Pinned screenplay and cast parsing |
| [AetherMotionStudio](https://github.com/SaridakisStamatisChristos/AetherMotionStudio) | Pinned compatible plot-request and composition validation using computed samples |

The handoff is data-only. Rendering and Cartoon receive a separate generated figure; their storyboards do not encode that figure as native geometry. The pinned consumer contract tests do not establish end-to-end video production in those external repositories. See [interop verification](scripts/interop_check.py).

## Verification and benchmarks

### Consolidated verification

**9/9 jobs passed** on the consolidated A–L commit [`a74fbdba`](https://github.com/SaridakisStamatisChristos/AetherMathStudio/commit/a74fbdba93d7e4f955e52ea851d17db50d465de3). Both PRs were merged; the resulting implementation commit [`27970b06`](https://github.com/SaridakisStamatisChristos/AetherMathStudio/commit/27970b06e8fc53a59fdabce410f01fee6e6850e5) has the identical tested source tree. README-only documentation changes do not replace that implementation evidence.

| Release gate | Observed result |
| --- | --- |
| Ubuntu 24.04 / Python 3.11 | 94 passed, wheel and install verified |
| Ubuntu 24.04 / Python 3.12 | 94 passed, wheel and install verified |
| Windows / Python 3.11 | 94 passed, wheel and install verified |
| Windows / Python 3.12 | 94 passed, wheel and install verified |
| Ubuntu real browser | Passed |
| Windows real browser | Passed |
| Scientific publishing / FFmpeg | Passed |
| Optional scientific / compiled backends | Passed; 94 tests, Ripser and Numba parity |
| Pinned Aether consumer contracts | Passed |

One warning was reported per inspected pytest suite. **94 is the suite count, not the sum of repeated matrix executions.**

[View complete CI run](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47064749051) · [PR #1](https://github.com/SaridakisStamatisChristos/AetherMathStudio/pull/1) · [PR #2](https://github.com/SaridakisStamatisChristos/AetherMathStudio/pull/2)

### Real runtime evidence

| Artifact | Contents |
| --- | --- |
| [Ubuntu browser](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47064749051/artifacts/15699148544) | Nine actual workbench screenshots, exported figure, browser result and server log |
| [Windows browser](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47064749051/artifacts/15698539544) | Real Windows browser verification and screenshots |
| [Scientific publishing](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47064749051/artifacts/15697903066) | Actual engine figures, numerical exports, video, convergence plots, sweep reports and raw benchmark data |
| [Optional research](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47064749051/artifacts/15698374286) | Ripser persistence plot, backend parity and raw timings |
| [Pinned consumers](https://github.com/SaridakisStamatisChristos/AetherMathStudio/actions/runs/47064749051/artifacts/15699076735) | Aether ecosystem contract evidence |

GitHub artifact downloads may require sign-in and expire under repository retention settings. The README illustrations and benchmark chart are durable repository assets; the linked archives are the real execution evidence.

### Measured performance

<img src="docs/images/verified-benchmarks.svg" width="100%" alt="Measured benchmark chart: core warm medians and optional Numba cellular automata speedup">

The measurements above are from the consolidated run, not projected workstation performance. The core runner used Linux x86-64, Python 3.11.18, four logical CPUs and single-thread BLAS settings. Five warmed repetitions per workload are summarized by their medians. Compute-only and compute-plus-render workloads are separately identified.

- Curve plus preview: **128.7 ms**; 1080p static compute and render: **197.0 ms**.
- 512² Mandelbrot calculation with a 200-iteration cap: **195.8 ms**.
- RK4, 5,000 steps: **561.5 ms**.
- 150² 3D surface plus preview: **2.578 s**. Dense CPU 3D re-rendering is a known performance limitation.
- 192² cellular automata, 50 steps, periodic boundary: **27.92 ms** NumPy median vs **9.86 ms** Numba median (**2.83×** for this workload only, after warm-up).

The optional backend job checked full histories for six shape/boundary combinations. CUDA was unavailable in CI; the CPU fallback was exercised, **not physical GPU computation**.

Reproduce the core workload locally in the development environment:

```bash
python -m pip install -c requirements.lock -e ".[test]"
python -m pytest -q
python benchmarks/run.py
```

[Benchmark implementation](benchmarks/run.py) · [Optional backend verification](scripts/optional_research_check.py) · [Evidence ledger](docs/campaign-status.md)

## Repository structure

```text
AetherMathStudio/
├── src/aethermathstudio/
│   ├── schema.py           # typed scene and render contracts
│   ├── expression.py       # restricted expression compiler
│   ├── core.py             # computation dispatch and result identity
│   ├── science.py          # baseline scientific engines
│   ├── advanced.py         # numerical analysis
│   ├── topology_lab.py     # geometry and topology research
│   ├── pde.py              # heat, wave, Poisson and refinement
│   ├── discrete.py         # graphs, exact arithmetic and CA
│   ├── symbolic.py         # supported symbolic operations
│   ├── authoring.py        # panels and formula transformations
│   ├── render.py           # shared CPU figure pipeline
│   ├── workflows.py        # export, sweeps and timelines
│   ├── acceleration.py     # optional CA backends
│   ├── research.py         # resumable experiments
│   ├── extensions.py       # declarative extensions
│   ├── interop.py          # ecosystem handoffs
│   ├── server.py           # local FastAPI endpoints
│   ├── jobs.py / worker.py # bounded job execution
│   ├── projects.py         # atomic JSON persistence
│   ├── web/               # local browser interface
│   └── examples/          # 57 editable scene files
├── examples/              # CLI experiment, sweep and timeline fixtures
├── scripts/               # publishing, browser and interop verification
├── benchmarks/            # repeatable workload timings
├── tests/                 # 14 test modules
├── docs/                  # contracts, plans, evidence and illustrations
└── .github/workflows/      # scoped and complete release verification
```

## Scientific limitations and release status

AetherMathStudio is an integrated release candidate. Passing CI does not establish exhaustive conformance to every original acceptance requirement.

- Finite sampling is not certified plotting. Numerical derivatives, integrals, curvature and ODE trajectories have method-dependent errors; discontinuity detection is not universal.
- Heat and wave solvers have bounded explicit stability conditions; the Poisson solver and refinement examples use their documented domains and boundary conditions.
- Exact GF(2) finite simplicial homology is not arbitrary homology over every coefficient ring. Persistent homology has a bounded input size and optional backend.
- Symbolic formula verification applies only to the supported rational-polynomial grammar. There is no full CAS, arbitrary proof search or Lean integration yet.
- Rendering is CPU-based. Large 3D surfaces are slower than simple plots. No physical CUDA benchmark is claimed.
- Some browser authoring controls and lifecycle verification remain less comprehensive than the original handoff; advanced visual editing and exhaustive acceptance closure remain separate work.
- The package is at `1.0.0rc1`. No final release tag or license grant has been made.

## Roadmap

A–L constitute the integrated implementation. The original master handoff identifies ten later specialized directions. The M–V labels below organize those directions into a proposed roadmap; they are **not implemented**.

```mermaid
flowchart LR
    A["A–F<br/>Core studio"] --> G["G–L<br/>Research edition"]
    G -. future .-> M["M–S<br/>Specialized mathematics"]
    M -. future .-> T["T–V<br/>Research and publishing"]
    classDef done fill:#164a43,stroke:#60c8a9,color:#e3fff6
    classDef future fill:#392d57,stroke:#aa92da,color:#f1e9ff,stroke-dasharray: 4 3
    class A,G done
    class M,T future
```

| Proposed campaign | Future expansion |
| --- | --- |
| M | Riemannian geometry |
| N | Symbolic algebra beyond elementary expressions |
| O | Interval arithmetic and certified plotting |
| P | Deep-zoom fractals |
| Q | Chaotic bifurcation diagrams and Lyapunov analysis |
| R | Graph topology |
| S | Number theory and analytic-function exploration |
| T | Notebook-style research reporting |
| U | Theorem/proof visualization connected to Axiom and Lean |
| V | Offline textbook illustration pipelines |

Further work must preserve local-first operation, safe mathematical semantics and independent verification. A visual explanation must never be presented as a proof.

## Documentation

| Resource | Description |
| --- | --- |
| [Mathematical contracts](docs/math-contracts.md) | Numerical semantics, bounds, diagnostics and known limits |
| [Research contracts](docs/research-contracts.md) | G–L mathematical and interoperability boundaries |
| [Local API and formats](docs/api.md) | Scene/result schema, persistence and job lifecycle |
| [Expansion execution plan](docs/expansion-execution-plan.md) | Research campaigns and acceptance mapping |
| [Campaign evidence ledger](docs/campaign-status.md) | Historical implementation and verification records |
| [CHANGELOG](CHANGELOG.md) | Package change history |
| [AGENTS.md](AGENTS.md) | Engineering and verification contract |

## License and contribution status

No license has been selected by the repository owner. Public visibility alone does not grant permission to redistribute or reuse the software. No license change is implied by this documentation.

---

<div align="center">

**AetherMathStudio** · A local computational environment for mathematical curiosity, reproducible investigation and scientific communication.

</div>
