# Devlog 020 · CAD v0.20 Phase 1 schematic reset, translucent keep-outs, flow probes and design couplings

Date: 2026-12-29. Phase: CAD (Phase 1 Schematic).
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 *(Brief 1, interrupted accidentally by user at ~99% completion right after fixing `exit_arc` and generating builds/renders; zero work lost)*.

**Summary.** To eliminate cognitive dilution across concept reviews, **`v0.19`** (`69ce900`) is permanently archived at annotated git tag **`v0.19`**, and **`v0.20`** resets `cad/` to a pure **Phase 1 schematic**: functional envelopes, kinematics, translucent **`keepouts`**, and diagnostic **`flow_probes`**—zero fasteners, brackets, tabs/slots, bin clips, DXFs, or BOM. On `desktop_3lvl` (default), solids drop **`706 → 89`**, net Phase-3 code drops **`−4,154` lines**, `viewer.html` shrinks **`3.38 MB → 380 KB` (`−89%`)**, warm `pytest` drops **`9.29 s → 4.37 s`**, cold drops **`39.84 s → 10.34 s`**, full release drops **`62.76 s → 12.10 s`**, and the new pure-Python `check-layout` runs in **`0.33 s`** (incl. `uv` launcher, zero OCCT/NumPy imports). All release gates and a fresh `no-dev` venv build pass with exact byte-for-byte parity and `0` warnings.

## What we did

1. **Archived `v0.19` & established Phase-1 contracts.**
   - Created and pushed annotated git tag **`v0.19`** on `69ce900` preserving the full Phase-3 detailed baseline (`bom.py`, `bom.html`, `thumbs.py`, `panels.py`, `electronics.py`, `25` DXFs, `445` fasteners).
   - Created [`docs/backlog.md`](../backlog.md) (deferring Phase-2/3/4 items until explicit phase gates) and [`docs/design-couplings.md`](../design-couplings.md) (separating **Given rules** from **Discovered design couplings**, evolving away from rigid 1:1 constraint checklists).
   - Updated [`AGENTS.md`](../../AGENTS.md) and [`docs/agents/methodology.md`](../agents/methodology.md) to reflect active Phase 1, cognitive dilution across all three actors, preferred fastener palette + named justified exceptions (Phase 3), and two-tier tests.
2. **Distilled `cad/` to pure Phase-1 functional envelopes (`v0.20.0`).**
   - Deleted Phase-3 modules: `bom.py`, `bom.html`, `thumbs.py`, `panels.py`, `electronics.py`, and monolithic `test_geometry.py` (`−4,154` net lines across `25` modified/deleted files).
   - Kept exact functional envelopes across `frame.py` (`20 × 20` plain bars, single central `base_cross_beam`, plain `6 mm` `feeder_plate` with `Ø28` drive hole & `opening()`), `drum.py` + `bins.py` (plain `20 × 20` shaft, collars, `6 mm` circular shelves, exact wedge bin shells, `−60°` index flag), `chute.py` (monolithic `120 × 74 → 70 × 74 → 50 × 74 mm` smooth chute + hinged sealing `flap_1`/`flap_2` with `TONGUE` + Level-1 `hood_visor`), and `channels.py` + `mini_helical.py` + `feeder.py` (untouched V2 `C3`/`C4` envelopes with true circular-arc `44°` exit notch, simple `C3` columns, smooth hollow `Ø148 × 200 mm @ 30°` barrel envelope + `Ø162`/`Ø44` smooth drive ring & pinion at `−79:20` ratio + `3 × 608` rollers).
3. **Added translucent `keepouts` & `flow_probes` (`zones.py`, `core.py`, `assembly.py`, `viewer.html`, `export.py`).**
   - Added `Material.alpha` and depth-sorted WebGL 2 translucent rendering in `viewer.html` (`ranges` carries `[start, count, rgb, alpha]`, opaque pass `depthMask(true)`, translucent pass `depthMask(false)` so overlays never hide solid parts).
   - **`keepouts`** (default **ON**, `?keepouts=0/1`): `keepout_psu` (unmodified `24 V 120 W` PSU + `15 mm` top/bottom plug clearance), `keepout_electronics`, `keepout_wiring` (`20 × 44 mm` corridor outside drum), `keepout_servos` (`1` on `2lvl`, `2` on `3lvl`), `keepout_bin_pullout`.
   - **`flow_probes`** (default **OFF**, `?probes=0/1`): `probe_c4_exit_arc`, `probe_beam_1x15_entry`, `probe_beam_1x15_bin1`, and `Ø64`/`Ø40` spheres along each level's drop/ramp path.
   - Added 1-click `Keep-outs` and `Flow probes` sidebar toggles synced with specification tree checkboxes; removed dead BOM/DXF links from `index.html` and `viewer.html`.
4. **Added Methodology v2 executor feedback tools (`layout.py`, `cli.py`, `render.py`).**
   - `tinysorter-cad check-layout`: pure-Python/math pre-checker (zero `build123d`, `nanocct`, or `numpy` imports) printing JSON bounds, margins, vertical ball clearance under `C4`, `1×15` beam clearances, closed `flap_1` gap, tilted `mini_helical` bounds, whole-mm `2020` cut list, and overall envelope.
   - `tinysorter-cad render --only <hero|overview|chute|feeder>`: selective fast rendering (`hero` renders both presets in `15 s`), cutting the full suite to `7` clean Phase-1 sheets (`hero`/`overview`/`detail_chute` per preset + `detail_feeder`).
5. **Reorganized tests into two tiers (`cad/tests/`).**
   - `test_invariants.py`: project-agnostic checks (zero overlaps, keep-out respect, drum `45°` sweep, flap swings, helical barrel sweep, bin lift-and-slide out, 5 negative checker guardrails, Node.js viewer motion `< 0.1 mm`, GLB `OPAQUE`/`BLEND` materials, clean offline HTML).
   - `test_project.py`: project-specific checks covering `tinysorter`'s given rules ([ADR 0003](../adr/0003-desktop-compact-architecture.md)) and testable consequences of [Design couplings](../design-couplings.md) (no forced 1:1 coupling-to-test mapping), including `test_layout_checker_matches_cad` and `test_layout_checker_needs_no_kernel`.

## What we measured

### Phase-1 schematic metrics (`report()` + `check-layout`) `[C]`

| Metric | `desktop_3lvl` (default) | `desktop_2lvl` |
|---|---:|---:|
| Bins | `8 + 12 + 16 = 36` | `8 + 16 = 24` |
| Envelope `X × Y × Z` (mm) | `500.0 × 395.0 × 776.4` | `500.0 × 395.0 × 660.4` |
| `feeder_plate_top` / loading lip / `C3` lamp top (mm) | `480.0` / `650.0` / `768.0` | `364.0` / `534.0` / `652.0` |
| Whole-mm `2020` cut lengths (mm) | `355×5, 361×1, 460×4, 464×4` | `245×1, 348×4, 355×5, 460×4` |
| Machine solids / overlay zones (`v0.19 → v0.20`) | `706 →` **`89`** / **`18`** | `579 →` **`75`** / **`14`** |
| Modeled envelope mass / drum loaded (kg) | `10.08` / `4.87` | `9.07` / `3.77` |
| `bin_litres` @ `25°` heap (L) | `0.44 / 0.30 / 0.22` | `0.50 / 0.30` |
| `C4` exit arc `X` / `Y` vs opening (mm) | `[212.9, 259.84]` in `[206, 273]`; `[-32.57, 47.64]` in `[-58, 58]` | same |
| Vertical ball under `C4` rotor (mm) | `Ø51.61` at `(247.2, -21.87)` | `Ø51.61` at `(247.2, -21.87)` |
| `1×15` beam entry margin `X` / `Y` (mm, per side) | `+4.69` / `+2.29` | `+4.69` / `+2.29` |
| `1×15` beam L1 bin spare / closed `flap_1` gap (mm) | `18.45` / `2.26` | `18.45` / `2.26` |
| Clear shaft behind closed `flap_1` barrel (mm) | `65.8` | `65.8` |
| `mini_helical` margin to plate edges (mm) | `223.5 / 28.2 / 7.8 / 200.6` | same |
| Drum `PG5` margin (`180°` / `3 s`, run / hold) | `6.27×` / `12.54×` (`493.6:1` inertia) | `7.33×` / `14.67×` (`393.9:1` inertia) |
| Mini-helical margin / ratio / lip volume | `7.42×` / `3.95` / `1.27 L` | `7.42×` / `3.95` / `1.27 L` |
| Travel `C3` / `C4` (deg) | `294°` / `213°` | `294°` / `213°` |
| Tipping margin (mm) / push (N) / `psu_cuts` | `187.4` / `38.6` / `0` | `186.8` / `45.7` / `0` |
| `viewer.html` size (`v0.19 → v0.20`) | `3.38 MB →` **`380 KB`** (`−89%`) | *(shared single file)* |
| GLB size (`3lvl` / `2lvl`) | `1.08 MB` | `0.93 MB` |

### Immediate visual payoff of Phase 1

Stripping fasteners, flanges, and brackets immediately made a subtle physical detail jump off the screen in `detail_chute_desktop_3lvl.png`: **`C4`'s stator rim overhangs the top-right corner of the `67 × 116 mm` opening relative to a centered `1×15` beam probe**. Real `1×15` beams therefore exit `C4`'s `44°` notch **nose-first** rather than dropping straight down flat in place—confirming why bench test **B1** remains mandatory before Phase 3.

## What we decided

| Decision | Who | Record |
|---|---|---|
| Reset `v0.20` to Phase-1 schematic instead of stripping `v0.19` in place; archive `v0.19` as git tag | Owner | Tag `v0.19` (`69ce900`) |
| Separate **Given rules** (ADR) from **Discovered design couplings** (no forced 1:1 test mapping) | Owner | [`docs/design-couplings.md`](../design-couplings.md) |
| Preferred fastener palette + explicit justified exceptions (Phase 3) | Owner | [`docs/agents/methodology.md`](../agents/methodology.md) |

## What we corrected

| Starting assumption | What verification showed | Caught by |
|---|---|---|
| Faceted `exit_arc` polygon closely matched the round `C4` rotor | Chords clipped `2.5 mm³` into `C4_rotor` when tested against `probe_c4_exit_arc`; rebuilt from true circular arcs (`tube & wedge`) | Claude Opus 5.6 (Brief 1) |
| "Hard constraints" doc with 1:1 test IDs (`HC-01..HC-06`) | Mixed user-given rules with discovered problem couplings; replaced with `docs/design-couplings.md` + `cad/tests/test_project.py` | Owner |
| Rigid closed fastener palette | Genuinely needed non-palette lengths should be allowed when explicitly justified in 1 line for G6 review | Owner |

## What required a human

- Identifying cognitive dilution across human, orchestrator, and executor when Phase-3 fasteners mix into Phase-1 concept review, and authorizing the clean `v0.20` schematic reset.
- Distinguishing **given rules** from **inherent discovered design couplings** (and noting that recognizing inherent couplings requires stepping back to a wider system view—a general property of complex problem-solving).
- Challenging the overly rigid "closed fastener palette" framing in favor of a preferred palette with explicit justified exceptions.

## Verification gates

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| G1 · Layout (no OCCT) | `uv --directory cad run tinysorter-cad check-layout` | `exit=0` in **`0.33 s`** (incl. `uv` launcher, `ok: true`, zero `build123d`/`nanocct`/`numpy`) | Yes |
| G2 · Cold | `uv --directory cad run pytest -q --cache-clear` | **`47 passed, 2 deselected in 10.34s`** (`0` warnings) | Yes |
| G3 · Warm default | `uv --directory cad run pytest -q` | **`47 passed, 2 deselected in 4.37s`** (`≤ 10.0 s`, `0` warnings) | Yes |
| G4 · Full release | `uv --directory cad run pytest -q -m ""` | **`49 passed in 12.10s`** (`0` warnings, incl. Node viewer check & GLB `OPAQUE`/`BLEND` check) | Yes |
| G5 · Pure OCCT | `uv --directory cad run pytest -q --exact -k "overlap or keepout or rotates or swings or turns or slides or ball or seals or interference_engine or self_check"` | **`29 passed, 20 deselected in 10.96s`** (`0` warnings) | Yes |
| G6 · Report & fresh `no-dev` | `tinysorter-cad report` + fresh temp venv (`build123d>=0.15.0` only) | `report exit=0`; `nodev exit=0`, byte-exact match (`index.html` `2526`, `viewer.html` `380471`, `2lvl` GLB `934700`, `3lvl` GLB `1084216`) | Yes |
| G6 · Visual & selective render | `render --only hero` (`15 s`); inspected `hero_desktop_3lvl.png`, `overview_desktop_3lvl.png`, `detail_chute_desktop_3lvl.png`, `detail_feeder.png`; clean `cad/out/` | Clean | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## What remains open

- Owner review of the clean **`v0.20` Phase 1 schematic** (`viewer.html` with `Keep-outs` and `Flow probes`) to decide whether to explore alternative minimal architectures or approve advancing to Phase 2.
- Physical bench tests **B1–B5** (`1×15` & `5×11` through unmodified V2 `C3 → C4`, `mini_helical` metering, bin bounce, `1080p`/`2K` vs `4K` camera on `C4`, `PG5` indexing).

## Next steps

1. Inspect live `v0.20` `viewer.html` (try toggling `Keep-outs` and `Flow probes`).
2. Decide whether to test 1–2 minimal alternative concepts in Phase 1 or explicitly open the Phase-2 gate (pulling structural items from [`docs/backlog.md`](../backlog.md) and git tag `v0.19`).

---

## Brief 2 addendum · Executor feedback tools & Methodology v2.1

Date: 2026-12-29. Phase: CAD (Phase 1 Schematic — tooling & process only, geometry unchanged).
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 (Brief 2).

**Summary.** Added telemetry-backed feedback tooling inside `cad/` (`inspect`, `snap`, `diff`, rich clash `(x, y, z)` diagnostics, and `ruff` in `dev`) without changing any Phase-1 geometry or `[project] dependencies` (`["build123d>=0.15.0"]`). Also adopted four lightweight framework-backed rules (SBCE, Axiomatic/TRIZ, Schön *back-talk*, Shape Up *fat marker*) and Toyota Kaizen/*Soikufu* open-ended executor suggestions across [`AGENTS.md`](../../AGENTS.md) and [`docs/agents/methodology.md`](../agents/methodology.md).

### What shipped

- **Clash diagnostics & clearance (`cad/src/tinysorter_cad/analysis.py`):** kept `interferences()`, `self_interferences()`, and `StaticSet` signatures and `_COMMON` cache untouched (zero hot-path cost on clean runs); added `clash_details()` (exact intersection `volume_mm3`, `center`, `min`, `max`, `size` computed only for clashing pairs), `format_clashes()` (wired lazily into assertion messages across `test_invariants.py` and `test_project.py`), and `clearance_between()` (exact OCCT distance and closest points).
- **`tinysorter-cad inspect` (`cad/src/tinysorter_cad/inspect.py`):** lazy JSON CLI with `--list`, `--bbox`, `--clearance`, and `--clashes` (`frame` `world`/`chute`; declared `keepout_wiring`/`feeder_plate` crossing marked `"declared": true`). Shared `match_solids()` helper reused by `snap`. Added to `NON_GEOM_SOURCES` in `cad/tests/conftest.py`.
- **`tinysorter-cad snap` (`cad/src/tinysorter_cad/render.py`):** dev-only lightweight auto-framed PNGs (`800 × 600` canvas plus auto-generated legend strip, 256-color palette, `9–23 kB` in smoke tests) with faded `--context`, `--section`, and custom `AZ,EL` views.
- **`tinysorter-cad diff` (`cad/src/tinysorter_cad/diff.py`):** pure-Python stdlib JSON diff (`BEFORE.json AFTER.json` or `--against BASELINE.json`; matches variant lists by `"variant"`, zero `build123d`/`nanocct`/`numpy` imports). Added to `NON_GEOM_SOURCES`.
- **Dev linter (`cad/pyproject.toml`, `cad/uv.lock`):** added `ruff>=0.17.8` strictly under `[dependency-groups] dev` with `[tool.ruff.lint] select = ["E4", "E7", "E9", "F", "W"]` so existing style stays untouched.
- **Methodology v2.1 (`AGENTS.md`, `docs/agents/methodology.md`):** documented `inspect`/`snap`/`diff`/`ruff` in release gates and added items 6–10 (SBCE kill criteria & trade-off tables, Axiomatic/TRIZ decoupling prompt, Schön *back-talk* capture in `design-couplings.md`, Shape Up *fat-marker* gate discipline, and Kaizen/*Soikufu* open-ended executor suggestions with mandatory triage).

### Catches during Brief 2 & G6

| Finding | Caught by | Fix |
|---|---|---|
| `BRepExtrema_DistShapeShape` on `TopoDS_Compound` reported a `4.0 mm` gap for a solid nested inside another | Claude Opus 5.6 (nested-solid unit test) | Compared raw OCCT solids pair-by-pair (AABB-sorted with early stop), preserving `anytree` parents (`0.0 mm`) |
| Meshing a `_cut` piece in sectioned `snap` left triangulation on shared edges, corrupting subsequent edge bbox reads (`213.6` vs `207.2 mm`) | Claude Opus 5.6 (full release `pytest`) | Called `BRepTools.Clean_s` on rendered shapes after `shoot()` |
| Unquoted `--view -90,0 --section 100,300,0,200,0,480` failed on Windows PowerShell (`pwsh` splits comma literals into space-separated `"-90 0"`) | Orchestrator G6 smoke test in `pwsh` | Accepted comma or whitespace separators in `cli._numbers()`, normalized `view` header label, added `test_snap_cli_parsers_accept_pwsh_spaces`, and quoted examples in `cad/README.md` |

### Post-edit verification gates (final code)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0` in **`0.28 s`** (incl. `uv` launcher, unchanged) | Yes |
| `ruff` | `uv --directory cad run ruff check src tests` | `exit=0` in **`0.16 s`** (`0` errors) | Yes |
| Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | **`51 passed, 3 deselected in 10.69s`** (`0` warnings) | Yes |
| Warm default `pytest` | `uv --directory cad run pytest -q` (solo) | **`51 passed, 3 deselected in 5.01s`** (`<= 10.0 s`, `0` warnings) | Yes |
| Full release `pytest` | `uv --directory cad run pytest -q -m ""` | **`54 passed in 15.35s`** (`0` warnings, incl. exports & `snap`) | Yes |
| Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | **`30 passed, 24 deselected in 12.10s`** (`0` warnings) | Yes |
| `report` & `diff` | `tinysorter-cad report` + `diff --against` | `report exit=0` (unchanged); `diff exit=0` in **`0.25 s`** (`No differences.`, zero kernel/NumPy) | Yes |
| `snap` (unquoted `pwsh`) | `snap chute --frame chute --view -90,0 --section 100,300,0,200,0,480` | `exit=0`, `9 kB` PNG (`23 kB` flap + context PNG inspected visually) | Yes |
| Fresh `no-dev` venv *(pre-`pwsh` `re.split` tweak)* | Temp venv (`build123d>=0.15.0` only): `check-layout`, `diff`, `inspect --bbox`, `build`, `snap` error check | `c1=0 c2=0 c3=0 c4=0 snap_err_exit=1 diffs=0` (byte-identical to `cad/out/`) | Yes |

### What remains noted from Brief 2

- `diff` and `inspect --clashes` intentionally exit `0` regardless of findings; inspect `changes` and `unexpected` fields (documented in `cad/README.md`).
- Substring matching means `bin_L3_1` also matches `bin_L3_10`–`bin_L3_16`; use `bin_L3_[1]` for Bin 1 alone.
