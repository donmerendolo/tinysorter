# AGENTS.md · tinysorter

Rules and engineering contracts for AI agents working in this repository.

## 1. Repository & privacy

- **Language:** Write all repository files, code, comments, docs, and commit messages in **English** (chat follows the user's language).
- **Read-only references:** `reference/` and `step/` are third-party material — gitignored, read-only, never modified.
- **Privacy:** Private team LEGO designs stay strictly inside gitignored `private/`. Never commit, link, or name private filenames or individual design inventories; publish only aggregate corpus statistics (`>= 3` designs AND `>= 5` pieces).
- **Evidence tags:** Tag factual, derived, estimated, and measured claims in research docs, ADRs, and devlogs with `[F]` (file/URL cited), `[C]` (calculated), `[E]` (estimate), or `[M]` (physically measured; overrides the others).

## 2. Non-negotiable CAD & physical rules

Source of truth: [`docs/adr/0003-desktop-compact-architecture.md`](docs/adr/0003-desktop-compact-architecture.md).

- **Kinematics:** Zero rotating cables, sensors, or actuators; continuous 360° drum rotation with no hard stop.
- **V2 channels:** Keep Sorter V2 `C3` and `C4` STLs unmodified (envelopes only in CAD).
- **Power supply safety:** Certified external `24 V 120 W` PSU stays completely unmodified (`psu_cuts == 0`, never on a cost-cut list).
- **Hardware & DFM:** Zero heat-set inserts, zero tapped or drilled aluminum (`2020` straight cuts only), zero modeled helical threads, zero laser-cut PVC, stock `M3`/`M5`/`M8` fasteners only.
- **Fabrication envelopes:** Every printed part has `0 mm²` unsupported overhang, fits `220 × 220 mm`, and keeps `min_wall >= 1.1 mm`. Every laser DXF sheet fits `400 × 300 mm`.
- **Runtime dependencies:** Keep `[project] dependencies` in `cad/pyproject.toml` strictly `["build123d>=0.15.0"]`. Acceleration, rendering, and test tools belong strictly under `[dependency-groups] dev` with clean runtime fallback.
- **Multiprocessing:** Always pass `mp_context="spawn"` to `ProcessPoolExecutor` (`fork` deadlocks OpenCASCADE on Linux CI).
- **Canonical camera views:** Define `VIEW_ANGLES` once in `cad/src/tinysorter_cad/params.py` and share it across `viewer.html`, `thumbs.py`, and `render.py`.

## 3. CAD test performance & verification contract

- **Speed budget:** Keep warm default `uv --directory cad run pytest -q` (`-n 0 -m 'not release' --strict-markers`) under **`10 s`** with **`0` warnings** (`DeprecationWarning` is fatal).
- **Build cache (`cad/tests/conftest.py`):** Preserve the compact `BinTools` shared-`TShape` SHA-256 build cache keyed on geometry source files (bypassed by `--no-build-cache` or `--cache-clear`). Never disk-cache `analysis.py` verdicts without keying on `analysis.py`.
- **Fast checkers (`cad/src/tinysorter_cad/analysis.py`):** Preserve the fast-prefilter + exact-OCCT-confirmation architecture:
  - `manifold3d` dev-only interference prefilter confirmed by OCCT `common_volume` (must work when `an._m3d = None`).
  - Vectorized exact point-to-triangle prefilter in `ball_passage` confirmed by OCCT.
  - Exact cylindrical `(r, z)` annulus filter in `StaticSet.check_rotation`.
  - `BRepExtrema_DistShapeShape` on raw `TopoDS_Compound`s in `clearance_to_faces` (never `build123d.Compound(children=...)`, which steals `anytree` parents).
  - `BRepLProp_SLProps` in `min_wall`.
  - Never relax tolerances, drop geometric checks, or weaken negative guardrail tests.
- **Release gate:** Before closing any CAD milestone, run:
  1. `uv --directory cad run pytest -q --cache-clear` (cold)
  2. `uv --directory cad run pytest -q` (warm default, target `<= 10 s`)
  3. `uv --directory cad run pytest -q -m ""` (full release incl. exports)
  4. `uv --directory cad run pytest -q --exact -k "overlap or barrel_turns or floating or ball or helix or flap or bin_slides or interference_engine or drum_turns"` (pure OCCT)
  5. `uv --directory cad run tinysorter-cad report`

## 4. Multi-agent workflow

- **Bounded briefs:** Scope milestones to at most 2 briefs (Brief 1 for main work; Brief 2 for owner review tweaks and remaining polish), keeping reads targeted to avoid context compaction.
- **Targeted reads:** Read only the files needed for the task; never dump the whole repository upfront.
- **Living records:** Record milestones, measured numbers, deviations, and audit catches in `docs/devlog/` and update `docs/agents/methodology.md` at every release close. Whenever a session produces new quantitative engineering research, STL/physics audits, or architecture trade-offs, record them in a numbered English report under `docs/research/` (with `[F]`/`[C]`/`[E]`/`[M]` tags and linked from `README.md`), not only in chat or devlogs.
- **Direct engineering pushback:** Never offer false choices when one option is clearly superior or when a proposed feature has poor cost/complexity ROI — state a clear recommendation upfront and tell the owner directly when an idea is bad or unnecessary.
- **Commit hygiene:** Once an Opus brief finishes and passes orchestrator G6 audit (`git status`, leak/path checks, tests, visual/smoke review), commit and push to `main` automatically without asking permission, to keep a faithful record of the experiment.
