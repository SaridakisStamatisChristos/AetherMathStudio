# Local API and formats

Launch only on IPv4 loopback; browser uses local static assets. GET /api/session returns a random session token; POST and PUT require X-Aether-Token and application/json. Host and Origin checked, no CORS, 1 MiB request cap. Trusted OS user only. 

GET /api/health, /api/capabilities, /api/presets. POST /api/validate accepts a SceneSpec. POST /api/jobs accepts kind preview/export/compute/sweep/animation/timeline_preview/symbolic, scene or appropriate sweep/timeline object, optional RenderSpec and format. Poll GET /api/jobs/{id}; cancel via POST /api/jobs/{id}/cancel. States queued/running/succeeded/failed/cancelled. Artifacts accessible only by registered job ID and exact name through GET /api/jobs/{id}/artifacts/{name}. Each job owns a process and output directory. Queue max 4, worker 1; wall deadline 900s and cooperative cancel with termination fallback. No remote deployment or arbitrary HTTP filesystem paths.

Project JSON schema_version 1, id, title, scenes (ordered array), active_scene. GET /api/projects, GET /api/projects/{id}, POST /api/projects, PUT /api/projects/{id}. Atomic writes, create rejects existing ID. Future versions rejected. User must explicitly export/import or save; browser storage is not the persistence mechanism. UI imports capped at 1 MiB. CLI JSON read cap 10 MiB. 

Scene JSON: schema_version 1; id; kind; title; parameters [{name,value,min,max,step}]; model validated by kind; view; seed; optional description. See packaged editable examples. Unknown fields rejected. CSV long form array,index,real,imag,valid; index row-major flat order, shape/dtype in JSON/NPZ manifest. JSON arrays null where invalid, complex encoded real/imag. NPZ numerical arrays and __valid masks, uint8 __manifest JSON; allow_pickle=False. 

Output manifest: spec hash, semantic data hash, engine version, method, seed, environment, dtype/shape, timings and artifact SHA-256. Frame sequence includes ordered PNGs and manifest; MP4 sidecar contains ffprobe details. sRGB figure input, codec H.264 yuv420p. External video editors can use MP4, SVG, transparent PNG and numbered frames; no adapter compatibility asserted.

Offline installation: on an internet-connected machine of matching Python/OS, download wheels for requirements plus setuptools/wheel into a wheelhouse and run pip install --no-index --find-links WHEELHOUSE -c requirements.lock . (build isolation also requires pinned build wheels). Runtime uses no CDN/network. CLI exit 0 success, 2 invalid/execution failure; optional dependency failure is explicit text.
