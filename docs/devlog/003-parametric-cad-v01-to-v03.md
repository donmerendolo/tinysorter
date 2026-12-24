# Devlog 003 · Parametric CAD (v0.1 to v0.3)

Date: 2026-12-24. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** We built a parametric `build123d` CAD subproject in [`cad/`](../../cad/README.md) using `uv` and iterated it across three verified checkpoints (`v0.1` → `v0.2` → `v0.3`) covering both `c1_c4` and lift-off `helical` variants (`36` bins on `3+1`, laser-cut 3 mm birch plywood bins, offline CATIA-style WebGL 2 viewer, GLB, STEP AP242, laser DXFs, and 91 geometry/physics tests). Visual renders and owner review caught real engineering issues (including a missing discharge-guide flank, a `30°` mouth-lip friction risk, favorable-only bin tipping math, 24 loose glued deck cleats, mixed-material tree nodes, and an awkward shaft-end magnet plug) now queued for CAD `v0.4`. Nothing has been physically built or tested yet.

## What we did

1. **`v0.1` (`9e309b4`) — Parametric foundation (60 tests).**
   - Initialized `cad/` with idiomatic `uv` + Python 3.12 + `build123d 0.15.0` (`pytest`, `pytest-xdist`, `pyvista`, `pillow`).
   - Built modular `3+1` assemblies (`frame`, `shaft_and_drive`, `drum`, `chute`, `feeder`) joined via `build123d` joints for both `c1_c4` and `helical` variants.
   - Generated tab-and-slot laser-cut **3 mm birch plywood** upper bins from one shared flat sketch feeding both the solid model and `bin_45deg_3mm.dxf`, plus GLB, STEP AP242, 4 annotated PNG review sheets, and a self-contained offline WebGL 2 `viewer.html`.
2. **`v0.2` (`a6c5ccb`) — Layout, viewer and hardware upgrades (73 tests).**
   - Reworked `viewer.html` with **CATIA V5 mouse navigation** (MMB pan, MMB+LMB/RMB orbit/roll, wheel/MMB-click zoom, MMB click-to-recenter), **orthographic projection by default**, and an **expandable tri-state specification tree**.
   - Closed the upper chute openings with hoods, added **12 radial ribs** under `bottom_deck` (`4.2×` stiffer), upgraded the top bearing from `6806` to **`6807`** (`35 × 47 × 7 mm`, `3.79 mm` min collar wall at the 2020 corners), and added an **AS5600** absolute magnetic encoder plus a slotted optical index sensor.
   - Replaced the bulky inline helical layout with a **diagonal lift-off helical cartridge** (`Ø200 × 500 mm`) on gravity friction rollers (`988 × 668 mm` → **`693 × 692 mm`** footprint).
   - Standardized the bottom ring on `Ø600` with **`12 × 30°` bins** (**36 total bins** on `3+1`), dropped `30°` upper bins on `Ø360` to keep a straight `90 × 90 mm` chute, recovered upper `45°` bin volume (`0.32 → 0.51 L`), and defaulted `eva_thickness` to `0.0` (floor-only at bottom when enabled).
3. **`v0.3` (this commit) — Sphere passability, minimal hub and hole-free bottom bins (91 tests).**
   - Raised `level_pitch` from `140` to **`165 mm`** (`feeder_plate` `783 mm`, `C1` rim `1,288 mm`, helical cartridge seat `792 mm`) to open upper mouths to a straight-roofed **`50.4 mm` throat** (`Ø48 mm` solid sphere passes in both rolling and ballistic trajectories, verified with a positive control).
   - Verified **`Ø80 mm` solid sphere** passes straight down the `90 × 90 mm` chute into the `12 × 30°` bottom ring, and from the helical cartridge across a new **curved non-contact discharge guide** (`3.2 mm` gap, left-handed helix) onto the loading side of `C2`.
   - Refined upper `45°` bins (`96 mm` front at `22°` slant, **`0.52 L`**, `10 mm` hook drop, `11 mm` lift, **`18.8 mm`** flat-table tipping margin under a uniform rear-sloped heap, `222 g` full).
   - Deleted the `88 g` FDM `hub_spool`; hub now uses two `10 mm` T-slot clamp collars (**`12 g`/level**, **−86%** printed mass).
   - Removed `bin_peg` holes from bottom bins (100% hole-free floors) using 24 `3 mm` plywood cleats on `bottom_deck` (queued for replacement with keyed rings in `v0.4`), and exported **`bin_30deg_bottom_3mm.dxf`** (`355 × 273 mm` on a `400 × 300 mm` sheet) alongside **`bin_45deg_3mm.dxf`** (`262 × 270 mm` on `300 × 300 mm`).
   - Widened the GT2 drive belt from `6 mm` to **`10 mm`** (`43.7 N` scaled working tension; **`1.63×`** margin at `26.8 N` during a loaded 180° move in `2 s`; stall pull `94.2 N` requires TMC2209 current and acceleration limiting).
   - Added real CATIA V5 dynamic SVG cursors (pan/orbit/roll/zoom), a visible trackball rotation circle, `Ctrl+MMB` zoom, and a recenter pulse in `viewer.html`, verified with real mouse events in headless Edge (zero external requests, zero exceptions).

## Key `v0.3` numbers (`tinysorter-cad report`)

| Metric | `c1_c4` | `helical` |
|---|---:|---:|
| Total bins (`3+1`) | 36 (`3 × 8×45° + 12×30°`) | 36 |
| Overall bounding box (mm) | `686.0 × 668.0 × 1288.0` | `692.6 × 691.6 × 1205.6` |
| Feeder plate height (mm) | 783 | 783 |
| Loading mouth / cartridge seat (mm) | 1,288.0 | 791.9 |
| Machine mass empty / loaded drum (kg) | 21.95 / 13.65 | 25.13 / 13.65 |
| Loaded drum inertia (`kg·m²`) | 0.447 | 0.447 |
| NEMA 23 torque margin (180° in `2 s` / `3 s`) | `3.5×` / `6.8×` | `3.5×` / `6.8×` |
| 10 mm GT2 belt tension (`2 s`) / scaled rating | `26.8 N` / `43.7 N` (`1.63×`) | `26.8 N` / `43.7 N` (`1.63×`) |
| Upper / bottom bin volume (L) | `0.52` / `1.27` (`27.7 L` total) | `0.52` / `1.27` (`27.7 L` total) |
| Upper `45°` bin flat-table front margin (mm) | `18.8` *(uniform heap; worst-case front load queued in v0.4)* | `18.8` |
| `printed_per_hub_g` | `12.0 g` | `12.0 g` |
| `hood_throat_mm` / `flap_open_slope_deg` | `50.4 mm` / `42.1°` | `50.4 mm` / `42.1°` |
| Bottom stream-to-divider gap | `1.95 mm` (`±0.58°`) | `1.95 mm` (`±0.58°`) |
| Largest new printed part | `drive_wheel_188t` (`190 × 190 × 17 mm`) | fits `220 × 220 mm` bed |
| Friction drive slip margin (μ = 0.7 / 0.4) | — | `2.62×` / `1.50×` (`NEMA 17` `1.56×`) |

## What we measured

No physical hardware tests yet (`G7` pending). Digital verification on `v0.3`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` | **91 passed** in 89.11 s (`-n 4`) | 0 failures | Yes |
| `Ø48 mm` solid sphere, upper mouths (rolling & ballistic) | Clears with ~2 mm spare (`50.4 mm` throat) | Zero overlap; control fails | Yes |
| `Ø80 mm` solid sphere, chute to bottom ring & cartridge to `C2` | Clears | Zero overlap | Yes |
| Headless Edge CATIA gesture check | Pan, orbit, roll, zoom, recenter pulse, select, Standard mode | Zero network, zero exceptions | Yes |
| All 4 rendered PNG sheets inspected visually | Verified after final geometry change | No missing/floating/inverted parts | Yes |

## What we decided

| Decision | Who | ADR |
|---|---|---|
| Drop `30°` bins on upper `Ø360` levels; keep straight `90 × 90 mm` chute (`8×45°` upper + `12×30°` bottom `Ø600` = 36 bins) | Project owner | [0002](../adr/0002-inverted-drum-architecture.md) |
| Build both `c1_c4` and diagonal lift-off `helical` variants on the same frame | Project owner | 0002 |
| Birch plywood `3 mm` (never MDF) for bins and hub rings | Project owner | 0002 |
| Upgrade top bearing to `6807`, add AS5600 + optical index, widen GT2 belt to `10 mm` | Executor + owner | 0002 |
| **Never model helical threads** on screws, nuts, or heat-set inserts in CAD (nominal smooth cylinders/hex prisms only) | Project owner | 0002 |
| Always commit and push each G6-audited CAD milestone automatically to document real iterative development | Project owner | [methodology](../agents/methodology.md#session-3-parametric-cad-v01-to-v03) |

## What we corrected

### `v0.1 → v0.3` catches during development

| Issue | What verification showed | Caught by |
|---|---|---|
| Chute–bottom ring clash (`v0.2`) | `0.88 mm` overlap before widening `chute_ring_clearance` | `pytest` exact interference |
| Hopper–tube overlap & stray posed flap (`v0.2`) | Fixed during layout pass | `pytest` + render review |
| STEP schema header (`v0.2`) | `build123d 0.15` defaults to AP214; switched to kernel AP242 writer | Export check |
| DXF kerf corners (`v0.2`) | `Kind.INTERSECTION` failed on near-flat corners; fallback to `Kind.ARC` | DXF test |
| Viewer mesh-cache collision (`v0.2`) | Flaps 2/3 and Lazy Susan rendered as 20T pulley | Visual review (now regression-tested) |
| Wedge lip tip clipped `Ø48 mm` ball (`v0.3`) | Squared off tip to pass sphere | Sphere passability test |
| **Missing discharge-guide flank (`v0.3`)** | **All automated tests passed while the curved flank was absent** | **Visual inspection of rendered PNG** |
| Right-handed helix (`v0.3`) | Lifted load toward `C2`'s exit instead of loading side; switched to left-handed | Geometry/path audit |
| `pytest-xdist` slowness (`v0.3`) | OpenCASCADE threads competed with workers; capped threads | Test run profiling |
| `10 mm` GT2 belt margin disagreement (`v0.3`) | Orchestrator estimated ~55 N (`~2.3×`); Opus scaled conservative `111 N / 25.4 mm` → `43.7 N` (`1.63×`) and flagged `94.2 N` stall pull | G3 executor pushback |

### Owner review of `v0.3` (queued into CAD `v0.4`)

| Area | Owner finding | `v0.4` action |
|---|---|---|
| Upper bin tipping math | `18.8 mm` margin assumes LEGO heap slopes *away* from the slanted front (favorable case) | Add worst-case front-packed partial & flat-top load tests; tune bin geometry if needed |
| Shaft-end magnet & AS5600 mount | Thin spigot in the 4.2 mm 2020 core hole looks fragile; sensor holder needs measuring to align | Solid shaft-end cap with `Ø8–10 mm` diametric magnet + self-locating 2-part shoulder/pin interface onto `bearing_housing` + `≥ 4.5–5 mm` walls |
| Closed mouth lip angle | `30°` lip is shallower than `42.1°` open flap → stall risk over thousands of pieces | Raise `lip_slope` to `38°–42°` with downward shingle overlap; re-verify `Ø48 mm` sphere |
| Flap side gap & pivot | `1.0–1.5 mm` gap could wedge thin LEGO panels (~1.2–1.6 mm); Ø2.4 mm pin is placeholder | Tighten clearance (~`0.5 mm` + rebate + PTFE/UHMW-PE tape spec); Ø3 mm steel rod in Ø7 mm bushing/`683ZZ` pockets + external RC pushrod |
| Chute & hoods manufacturability | Chute needs positive top+rear mounts; hoods can be flat laser-cut `3 mm` plywood | Tab-and-slot laser-cut `3 mm` chute and modular hoods + DXF export |
| Bottom deck cleats | 24 loose hand-glued strips drift during assembly and risk jamming bins | Self-registering tab-and-slot laser-cut locating rings keyed into `bottom_deck` (hole-free bins kept) |
| Mixed-material submodels | `viewer.html` tree collapsed mixed materials (e.g. `top_plate` mixed aluminum beams + wood `feeder_plate`) | Clean single-material leaf nodes + `pytest` regression check |
| Belt tensioning | `motor_bracket` lacked elongated slots (`colisos`) | Add `±8–10 mm` slotted M5 holes + elongated central pilot hole along belt axis |
| Shaft axial stack-up | Concern about tolerances accumulating up the 2020 shaft | Add reusable laser-cut assembly spacer gauge DXF (T-nuts prevent accumulation) |

## What required a human

- Setting visual ergonomics expectations (`CATIA V5` navigation, orthographic default, specification tree).
- Reviewing `v0.3` renders and catching practical DFM/assembly flaws that passed all 91 automated tests (favorable-only CoG, `30°` lip stall risk, 24 loose glued cleats, mixed-material submodels, fragile magnet plug, missing belt slots, thin-panel gap).
- Defining the **"no modeled helical threads"** rule and the **auto-commit after G6** workflow rule.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (GT2 rating explicitly flagged as scaled general figure, not a 10 mm datasheet) |
| G2 · Calculation | Passed (`tinysorter-cad report` reproduces masses, inertia, belt/motor margins, tipping, throats) |
| G3 · Disagreements | Passed (GT2 rating pushed back from `~2.3×` to `1.63×`; stall pull flagged) |
| G4 · Hygiene | Passed (zero local paths, personal names, emails, private filenames or broken relative links) |
| G5 · Reference intact | Passed (all 6 `reference/` repos clean; `private/` 13 files & `step/` 10 files untouched; `cad/out/` gitignored) |
| G6 · Audit | Passed (independent `pytest`: 91 passed in 89.11 s; leak scan; PNG visual audit) |
| G7 · Physical test | Pending (`D1–D5`, `P5` camera test, helical guide & shorter C3/C4 travel arcs) |

## What remains open

- Physical validation (`G7`) of cardboard drop/bounce tests, hardened `P5` camera contrast test, `1.95 mm` bottom-divider indexing margin, and helical discharge guide camera occlusion.
- Electronics control board selection and software phase ([ADR 0002](../adr/0002-inverted-drum-architecture.md#open-questions)).
- Original-content license declaration.

## Next steps

1. Execute **CAD `v0.4`** addressing every owner redline above (clean submodels, manufacturable chute/hoods, steeper downward-shingled lip, Ø3 mm rod + bushings + RC pushrod, solid shaft-end cap + self-locating AS5600, `≥ 4.5–5 mm` walls, NEMA 23 tensioning slots, keyed bottom-deck locators, worst-case front-loaded bin CoG test, and reusable hub spacer gauge DXF).
2. Audit, commit and push `v0.4` automatically after G6 passes.
3. Build physical prototypes for the highest-risk unknowns (`D1–D3`, `P5`, one laser-cut bin + chute section).
