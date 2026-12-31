# AGENTS.md · tinysorter

Rules and engineering contracts for AI agents working in this repository.

## 1. Repository & privacy

- **Language:** Write all repository files, code, comments, docs, and commit messages in **English** (chat follows the user's language).
- **Read-only references:** `reference/` and `step/` are third-party material — gitignored, read-only, never modified.
- **Privacy:** Private team LEGO designs stay strictly inside gitignored `private/`. Never commit, link, or name private filenames or individual design inventories; publish only aggregate corpus statistics (`>= 3` designs AND `>= 5` pieces).
- **Evidence tags:** Tag factual, derived, estimated, and measured claims in research docs, ADRs, and devlogs with `[F]` (file/URL cited), `[C]` (calculated), `[E]` (estimate), or `[M]` (physically measured; overrides the others).

## 2. Active phase & non-negotiable CAD rules

- **Active phase:** **`Phase 2 — B1/B2 Bench Architecture (v0.29; Brief 1 feeder/drive done, Brief 2 split chute + cardboard bin DXF + export-bench next)`**. Full Phase-3 detailed baseline is permanently archived at git tag **`v0.19`**.
- **Phase-1 modeling scope:** Model ONLY functional envelopes, kinematics, translucent `keepouts` (`psu`, `electronics`, `wiring`, `servos`, `bin_pullout`), and `flow_probes` (`C4` exit arc, `1×15` beam, `Ø64`/`Ø40` balls). **Zero fasteners, corner brackets, tabs/slots, bin clips, DXFs, or BOM.** Defer all Phase-2/3 ideas to [`docs/backlog.md`](docs/backlog.md) until an explicit human + orchestrator phase gate.

Source of truth: [`docs/adr/0003-desktop-compact-architecture.md`](docs/adr/0003-desktop-compact-architecture.md) (given rules) and [`docs/design-couplings.md`](docs/design-couplings.md) (inherent couplings discovered while designing, revised whenever reframed).

- **Kinematics:** Zero rotating cables, sensors, or actuators; continuous 360° drum rotation with no hard stop.
- **V2 channels:** Keep Sorter V2 `C3` and `C4` STLs unmodified (envelopes only in CAD).
- **Power supply safety:** Certified external `24 V 120 W` PSU stays completely unmodified (`psu_cuts == 0`, never on a cost-cut list).
- **Phase 3 DFM & fabrication rules *(deferred during Phase 1, enforced upon Phase-3 gate)*:** Zero heat-set inserts, zero tapped or drilled aluminum (`2020` straight cuts only, whole-mm lengths), zero modeled helical threads, zero laser-cut PVC, stock `M3`/`M5`/`M8` **preferred fastener palette + explicit justified exceptions** (1-line rationale required for non-palette lengths), `0 mm²` unsupported overhang, prints `<= 220 × 220 mm` with `min_wall >= 1.1 mm`, laser DXFs `<= 400 × 300 mm`.
- **Runtime dependencies:** Keep `[project] dependencies` in `cad/pyproject.toml` strictly `["build123d>=0.15.0"]`. Acceleration, rendering, and test tools belong strictly under `[dependency-groups] dev` with clean runtime fallback. Release briefs may explicitly authorize the 1-line `version` bump in `cad/pyproject.toml`.
- **Multiprocessing:** Always pass `mp_context="spawn"` to `ProcessPoolExecutor` (`fork` deadlocks OpenCASCADE on Linux CI).
- **Canonical camera views:** Define `VIEW_ANGLES` once in `cad/src/tinysorter_cad/params.py` and share it across `viewer.html` and `render.py` (and `thumbs.py` in Phase 3).

## 3. CAD test performance & verification contract

- **Two-tier test suite (`v0.20+`):**
  - `cad/tests/test_invariants.py` — project-agnostic geometric/kinematic invariants (overlaps, keep-out respect, sweeps, clearances, negative guardrails, export/viewer checks).
  - `cad/tests/test_project.py` — project-specific checks covering `tinysorter`'s given rules and testable consequences of [`docs/design-couplings.md`](docs/design-couplings.md) (no forced 1:1 coupling-to-test mapping).
- **Test speed philosophy:** Keep feedback fast without turning an arbitrary second ceiling into a Goodhart target. Measure 3 solo warm default `uv --directory cad run pytest -q` (`-n 0 -m 'not release' --strict-markers`) runs with **`0` warnings** (`DeprecationWarning` is fatal) against the previous release baseline. Treat an unexpected jump (`> +2 s` vs the prior release or any single test `> 1.5 s`) as a signal to run `--durations=10` **once** and remove obvious waste (duplicate setup, unnecessary booleans, over-detailed stock reference envelopes). Never burn repeated profiling loops or add opaque disk verdict caches to chase an arbitrary second mark — report `--durations=10` openly when real Phase-2/3 geometry explains the delta.
- **Build cache (`cad/tests/conftest.py`):** Preserve the compact `BinTools` shared-`TShape` SHA-256 build cache keyed on geometry source files (bypassed by `--no-build-cache` or `--cache-clear`). Never disk-cache `analysis.py` verdicts without keying on `analysis.py`.
- **Fast checkers (`cad/src/tinysorter_cad/analysis.py`):** Preserve the fast-prefilter + exact-OCCT-confirmation architecture:
  - `manifold3d` dev-only interference prefilter confirmed by OCCT `common_volume` (must work when `an._m3d = None`).
  - Vectorized exact point-to-triangle prefilter in `ball_passage` confirmed by OCCT.
  - Exact cylindrical `(r, z)` annulus filter in `StaticSet.check_rotation`.
  - `BRepExtrema_DistShapeShape` on raw `TopoDS_Compound`s in `clearance_to_faces` (never `build123d.Compound(children=...)`, which steals `anytree` parents).
  - `BRepLProp_SLProps` in `min_wall`.
  - Never relax tolerances, drop geometric checks, or weaken negative guardrail tests.
- **Release gate:** Before closing any CAD milestone, run the one-command sequential gate runner **`uv --directory cad run python scripts/gate.py`** (runs `check-layout`, `ruff`, `build`, solo `render` with `>= 100 KB` PNG black-frame guard, cold `pytest`, 3× solo warm `pytest` with advisory `--durations=10`, full release `-m ""`, pure OCCT `--exact`, `report` + `inspect --clashes` on both presets, and `scripts/check_nodev.py` in safe non-concurrent order).
- **Executor feedback CLI tools, scratch dir & lint:** Use `tinysorter-cad check-layout [--set field=value]`, `tinysorter-cad inspect` (`--list`, `--bbox`, repeatable `--clearance`, `--clashes`, `--dfm [--rot rx,ry,rz]`, group-name matching), `tinysorter-cad snap` (lightweight auto-framed PNGs with legend strip and group-name matching, dev group), `tinysorter-cad diff` (JSON comparison of `check-layout` or `report`, matching `cuts_2020` by `(part, mm)`), and `uv --directory cad run ruff check src tests scripts`. Both `check-layout` and `diff` must stay pure Python stdlib with zero `build123d`, `nanocct`, or `numpy` imports. Put any throwaway scripts or logs strictly under gitignored **`cad/.scratch/`** (never in `cad/` root).

## 4. Multi-agent workflow

- **Bounded briefs:** Scope milestones to at most 2 briefs (Brief 1 for main work; Brief 2 for owner review tweaks and remaining polish), keeping reads targeted to avoid context compaction.
- **Exploratory spikes (`spike/<slug>`):** For speculative or competing concepts, launch delegates in an isolated `worktree` (`isolation: "worktree"`) with a lightweight spike gate (`check-layout`, `diff`, warm `pytest -q`, local `viewer.html`, key `render`/`snap` views)—zero version bump, zero docs/devlog edits, zero `check_nodev.py`, zero push to `main`. Promote into `main` (full 8-gate G6 + docs + version bump) only after explicit owner approval; on discard, push the `spike/<slug>` branch to `origin` as a permanent archive, remove only the local worktree, and log a concise learning note in `docs/design-couplings.md` or `docs/backlog.md`.
- **Targeted reads:** Read only the files needed for the task; never dump the whole repository upfront.
- **Living records:** Record milestones, measured numbers, deviations, and audit catches in `docs/devlog/` and update `docs/agents/methodology.md` at every release close. Whenever a session produces new quantitative engineering research, STL/physics audits, or architecture trade-offs, record them in a numbered English report under `docs/research/` (with `[F]`/`[C]`/`[E]`/`[M]` tags and linked from `README.md`), not only in chat or devlogs.
- **Direct engineering pushback:** Never offer false choices when one option is clearly superior or when a proposed feature has poor cost/complexity ROI — state a clear recommendation upfront and tell the owner directly when an idea is bad or unnecessary.
- **Kaizen / open-ended executor suggestions:** At the close of any brief, the executor may freely propose any workflow, tool, test, convention, cache, viewer, or brief improvement under **"Process / tooling suggestions (not implemented)"** — never building unsolicited changes mid-brief. At milestone close, the orchestrator + owner explicitly triage every suggestion (accept, park in `docs/backlog.md`, or reject with a 1-line rationale).
- **Phase-2 brief hygiene:** Keep Phase-2 briefs narrow (**1 subsystem per brief**), verify mating reference STL heights before writing geometric constraints (e.g., V2 `MOTOR_FACE = 34.752 mm`), and model unmodified stock reference gears as smooth pitch-cylinder envelopes while verifying full swept tip cylinders in tests.
- **Executor reasoning effort (`Astra 6.3 / gpt-6.3-astra`):** Default to **`medium`** for normal briefs, use **`high`** only for major architectural shifts, and never use **`xhigh`** unless the owner explicitly asks for it (protects ChatGPT Plus quota).
- **Commit hygiene:** Once a release brief finishes and passes orchestrator G6 audit (`git status`, leak/path checks, tests, visual/smoke review), commit and push to `main` automatically without asking permission, to keep a faithful record of the experiment. Exploratory `spike/<slug>` branches wait for an explicit owner promote/discard decision.
