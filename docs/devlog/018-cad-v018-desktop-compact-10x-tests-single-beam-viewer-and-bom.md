# Devlog 018 · CAD v0.18 desktop compact architecture, 10× test speedup, single central beam, viewer and BOM

Date: 2026-12-28. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 *(Brief 1: desktop core mechanics, DXFs & core tests; Orchestrator: 10× CAD test-suite speedup + dataset volume analysis + `AGENTS.md`; Brief 2A: single central `base_cross_beam`, canonical views & 3D viewer; Brief 2B: re-audited BOM, vector thumbnails, review renders & `cad/README.md`)*.

**Summary.** CAD `v0.18` executes [ADR 0003](../adr/0003-desktop-compact-architecture.md), shrinking `tinysorter` from a floor-standing `682 × 660 × 1,095 mm` (`493 L`, `874` fasteners, `30` DXFs) cabinet into two true desktop machines: **`desktop_2lvl`** (`465.0 × 395.0 × 612.2 mm`, `112.4 L`, `24` cardboard bins, `10.64 kg`, `277` fasteners, `12` DXFs) and **`desktop_3lvl`** (`483.5 × 395.0 × 722.2 mm`, `137.9 L`, `36` cardboard bins, `11.69 kg`, `357` fasteners, `15` DXFs). In parallel, we cut warm default `pytest` runtime **`10×`** (`90.45 s → 8.96–9.84 s`, zero geometry changes, zero new runtime dependencies), introduced root [`AGENTS.md`](../../AGENTS.md), eliminated `base_board` and one `base_cross_beam`, unified camera views (`VIEW_ANGLES["Isometric"] = (52, 22)`), and delivered the full offline `v0.18` viewer, re-audited BOM, vector thumbnails, and review renders (`docs/images/tinysorter-v018.png`). Nothing has been physically built yet (`G7` pending).

## What we did

1. **ADR 0003 desktop redesign (Brief 1).** Replaced the `Ø600` bottom ring, `12`-sheet birch `stave_helical`, GT2 belt/tensioner, `Ø35 mm` bearings, `AS5600`, casters, and Phase-2 enclosures with:
   - Uniform `Ø380 mm` cylinder of flat-cut folded corrugated cardboard bins (`8 × 45°` top, optional `12 × 30°` middle, `16 × 22.5°` bottom) on `3 mm` birch shelves.
   - Untouched V2 **`C3 + C4`** channels fed by a single-piece, support-free 3D-printed **`mini_helical`** barrel (`Ø143 × 185 mm`, `75T` / `20T` module-2 involute gear + smooth track on `3 × 608` bearings, lift-off, flip-to-empty `45°` flight).
   - Top coaxial **`NEMA 17 PG5`** + flexible jaw coupler on **`2 × 6204-ZZ`** bearings (`20 × 47 × 14 mm`) and a single slotted optical `index_sensor`.
   - Open `-X` `6 mm` birch electronics plate carrying `1 × BTT SKR Pico` (`PCA9685` on `3lvl` only), `24 → 6 V` servo buck, `KCD1` `24 V` master switch, and the unmodified certified external `24 V 120 W` PSU (`psu_cuts == 0`).
2. **10× CAD test-suite speedup without relaxing checks (Orchestrator).**
   - Added compact `BinTools` shared-`TShape` SHA-256 build cache (`109 MB → 8.51 MB`, `0.17 s` unpack, `max_bb_diff ≤ 1.14e-13` across all poses) in `cad/tests/conftest.py`.
   - Added fast-prefilter + exact-OCCT-confirmation checks in `cad/src/tinysorter_cad/analysis.py`: `manifold3d` dev-only interference prefilter (verified fallback when `an._m3d = None`), vectorized exact point-to-triangle prefilter in `ball_passage`, exact cylindrical `(r, z)` annulus filter in `StaticSet.check_rotation` (`55,845 → 99` pairs on `3lvl`), `BRepExtrema_DistShapeShape` on raw `TopoDS_Compound`s in `clearance_to_faces`, and `BRepLProp_SLProps` in `min_wall` (`2.5×` faster, exact match).
   - Replaced slow whole-ring boolean gear cuts in `mini_helical.py` with 1-tooth bevel sector replication (`4.1 s → 1.0 s`, `rel_err = 9.8e-6`) and switched GLB export to parallel `RWGltf_CafWriter`.
   - Added three negative guardrail tests proving fast checkers catch real `0.15 mm` solid clashes, `0.2 mm` ball-wall clashes, and `75 mm²` unsupported overhangs.
   - Confirmed exact `report()` JSON parity (`0` differences) before committing.
3. **Bulk-volume bin sizing & Motedis kit check.** Evaluated feedable (`≤ 120 mm`) unique-part bulk volumes across public datasets (`FLL Challenge`, `SPIKE Prime`, `Technic 2022–26`, `System 2022–26`) and aggregated private robotics corpus stats (`≥ 3` designs AND `≥ 5` pieces) against `25°`-heap bin volumes (`2lvl`: `0.55 / 0.33 L`; `3lvl`: `0.48 / 0.33 / 0.25 L`) `[C]`:
   - Tightest bottleneck across all datasets is `32526` (Technic Beam 3×5 L-Shape, `12.6%` of feedable robotics volume): `40 pcs` (`2.6 L` mixed LEGO) in `desktop_2lvl` / `30 pcs` (`2.0 L` mix) in `desktop_3lvl`.
   - `FLL Challenge`, `SPIKE Prime + Exp.`, `Technic`, and `System` never overflow any single bin within one full kit/season/1,000-piece mix `[C]`.
   - `mini_helical` (`0.87 L` to lip, `~1.2–1.5 L` tumbling ≈ `300–500` pcs) stays safely below the `2.0–2.6 L` bottleneck so a single load never overflows any bin.
   - Evaluated Motedis `2020` internal-bracket cube configurator (`Innenwinkel` slot 6): viable because the three bolted birch diaphragms (`feeder_plate`, `electronics_plate`, and outer frame) provide torsional stiffness, though bars must be ordered individually to omit the front-top `+X` beam and include inner/shaft cuts `[F]`.
4. **Single central `base_cross_beam`, canonical `VIEW_ANGLES` & 3D viewer (Brief 2A, commit `80d6f93`).**
   - Removed one `base_cross_beam` and `base_board` (DXF removed, `−20` fasteners, `−0.29 kg`). Mounted `bottom_bearing_housing` (`min_wall = 3.32 mm`, `0 mm²` overhang, `78.5 × 84 × 17 mm`) directly onto one central `x = 0` `2020` beam with `4` opposite corner brackets and an integrated `+X` mounting ear for `index_sensor` (`[90°]` only).
   - Added single-source `VIEW_ANGLES` in `cad/src/tinysorter_cad/params.py`, set by the owner after inspecting the 3D viewer to `Isometric: (52, 22)`, `Front: (90, 0)`, `Back: (-90, 0)`, `Side: (0, 0)`, `Top: (90, 89.9)`.
   - Ported `viewer.html`, `index.html`, `export.py`, and `.github/workflows/pages.yml` (subfolder `desktop_*` deploy) with a Node.js motion test verifying viewer flaps, pushrods, and helical gear (`−75:20`) match `build_sorter` within `0.1 mm`.
5. **Re-audited BOM, vector thumbnails, review renders & `cad/README.md` (Brief 2B).**
   - Ported `bom.py`, `bom.html`, and pure-Python `thumbs.py` (reading `VIEW_ANGLES["Isometric"] = (52, 22)` directly from `params.py`), restored BOM-row `?focus=` links across `bom.html` and `viewer.html`, and re-audited key EU vendor prices `[F]/[E]` (`Mean Well GST120A24-R7B`: `45 €` at Bürklin/DigiKey; `BTT SKR Pico`: `30 €` at BIQU EU; `StepperOnline 17HS15-1684S-PG5`: `33 €`, real ratio **`5.18:1`**).
   - Ported `render.py` (`mp_context="spawn"`) producing `10` PNGs (`overview_`, `detail_drive_`, `detail_chute_`, `hero_` per preset + `detail_feeder.png` and `detail_electronics.png`), visually inspected all `10`, and published `docs/images/tinysorter-v018.png`.
   - Rewrote `cad/README.md` for `v0.18` and added root `AGENTS.md` documenting all engineering rules, privacy boundaries, test-speed contracts, and the 2-brief / auto-commit workflow.

## What we measured

### Machine metrics (`report()`)

| Metric | `desktop_2lvl` | `desktop_3lvl` |
|---|---:|---:|
| Envelope `X × Y × Z` (mm) | `465.0 × 395.0 × 612.2` (`112.4 L`) | `483.5 × 395.0 × 722.2` (`137.9 L`) |
| Frame `X × Y` (mm) | `455.0 × 395.0` | `470.0 × 395.0` |
| Feeder plate / loading lip / `C3` lamp top (mm) | `320.0` / `486.0` / `608.0` | `430.0` / `596.0` / `718.0` |
| Whole-mm `2020` cut lengths (mm) | `201, 304, 355, 415` (`5.21 m`) | `311, 355, 414, 430` (`5.82 m`) |
| Solids / pieces / fasteners / modules | `474` / `442` / `277` / `16` | `609` / `568` / `357` / `20` |
| Printed parts / mass (`0 mm²` overhang) | `13` / `0.76 kg` (`571 g` PLA + `192 g` PETG) | `19` / `0.98 kg` (`742 g` PLA + `241 g` PETG) |
| Largest print (mm, `≤ 220 × 220`) | `chute_top` `189.0 × 148.0 × 75.8` | `chute_top` `219.7 × 148.0 × 95.8` |
| DXF files (`≤ 400 × 300 mm`) | `12` (`4`×3 mm + `4`×6 mm birch + bins + cal.) | `15` (`6`×3 mm + `4`×6 mm birch + bins + cal.) |
| Mass empty / drum loaded (kg) | `10.64` / `3.65` | `11.69` / `4.64` |
| Bin usable volume @ `25°` heap (L) | `L1: 0.55`, `L2: 0.33` | `L1: 0.48`, `L2: 0.33`, `L3: 0.25` |
| `beam_1x15_spare` / `drive_under_c3` / `psu_cuts` | `22.15 mm` / `20.0 mm` / `0` | `22.15 mm` / `20.0 mm` / `0` |
| Drum `PG5` margin (`180°` / `3 s`, run / hold) | `7.59×` / `15.18×` (`374:1` inertia) | `6.67×` / `13.34×` (`452:1` inertia) |
| Mini-helical margin / ratio / contact ratio | `8.18×` / `3.75` / `1.69` | `8.18×` / `3.75` / `1.69` |
| Travel `C3` / `C4` (deg) | `300°` / `221°` | `300°` / `221°` |
| Tipping margin (mm) / push (N) | `157.0` / `51.2` | `165.7` / `44.2` |

### BOM totals (`[E]`, EUR incl. VAT; PSU never on any cut list)

| Line | `desktop_2lvl` | `desktop_3lvl` |
|---|---:|---:|
| Used | `391.12 €` | `424.68 €` |
| Order (packs + 20% spares) | `409.55 €` | `443.43 €` |
| Packs & kits | `397.95 €` | `430.83 €` |
| After further cuts (cardboard boxes, drawer glue) | `383.65 €` | `413.33 €` |
| Small hardware, used / order | `397` / `612` | `486` / `762` |

*Published output sizes: `viewer.html` `2.96 MB`, `bom.html` `0.92 MB`, `bom.json` `56 kB` (URL-free), `index.html` `6.6 kB`.*

### Test-suite speedup & verification

| Run | Brief 1 baseline | Brief 2B final |
|---|---:|---:|
| Cold (`--cache-clear`) | `90.45 s` | `72 passed, 31.83 s` |
| Warm default (`-n 0`, `0` warnings) | `90.45 s` | `72 passed, 9.22–9.66 s` *(6 runs)* |
| Full release (`-m ""`) | `> 90 s` | `73 passed, 81.50 s` *(re-run standalone at close)* |
| Pure OCCT (`--exact`) | — | `28 passed, 49.99 s` |
| Fresh venv without `dev` group `build` | — | Byte-identical across all 4 HTML/JSON outputs |

## What we decided

| Decision | Who | ADR |
|---|---|---|
| Desktop compact shrink (`desktop_2lvl` & `desktop_3lvl`, `C3+C4`, `mini_helical`, coaxial `PG5`, `6204-ZZ`, cardboard bins) | Owner | [0003](../adr/0003-desktop-compact-architecture.md) |
| Eliminate `base_board` and second `base_cross_beam`; integrate `index_sensor` ear on `bottom_bearing_housing` | Owner | [0003](../adr/0003-desktop-compact-architecture.md) |
| Keep `flap_2` spring-free (entire machine stops on power loss; firmware re-homes closed on boot) | Owner | [0003](../adr/0003-desktop-compact-architecture.md) |
| Single canonical `VIEW_ANGLES` with `Isometric: (52, 22)` and `Front: (90, 0)` | Owner | — |
| Root `AGENTS.md` + 2-brief limit + auto-commit/push to `main` after G6 | Owner | — |

## What we corrected

| Starting assumption | What verification showed | Caught by |
|---|---|---|
| `0.1 mm` rounded heights to keep `610 / 720 mm` envelope (Brief 2A) | Produced non-integer aluminum cuts (`2020_302.6`, `309.8`, `412.4`) Motedis cannot cut; restored whole-mm cuts + integer assertion (`612.2 / 722.2 mm`) | Orchestrator G6 |
| `pages.yml` copied `cad/out/*.dxf` | Would break on `v0.18`'s `desktop_2lvl/` & `desktop_3lvl/` folders; updated to copy `desktop_*` subdirs | Orchestrator G6 |
| `test_viewer_moves_like_the_machine` spawned Node twice (`+1.0 s`) | Merged into one Node invocation keeping all assertions | Orchestrator G6 |
| `uv run --no-dev` verifies zero dev imports | Already-installed dev packages stay in `.venv`; verified in a fresh venv without `dev` group (byte-identical) | Executor |
| `StepperOnline PG5` is `5.0:1` | Real catalog ratio for `17HS15-1684S-PG5` is **`5.18:1`** (firmware must use `5.18`) | Executor |
| Render pass 1 & `#list` link | Floating screws, misplaced labels, and `#list` anchor check fixed before close | Executor |
| Windows `<lambda>` cache filename in `conftest.once` | Illegal filename caused retry spin under `except OSError`; sanitized name + narrowed to `FileExistsError` | Orchestrator |
| `flap_2` needs return springs for power-off fail-safe | Power loss stops the feeder too; firmware closes flaps on boot | Owner |

## What required a human

- Challenging `v0.17`'s floor-standing size and pivoting to a true desktop machine (`ADR 0003`).
- Mandating a `≥ 10×` CAD test speedup without sacrificing geometry rigor.
- Spotting the redundant second `base_cross_beam` (eliminating `base_board` and `20` fasteners).
- Requesting root `AGENTS.md` and selecting `(52, 22)` as the canonical model isometric view directly from the interactive viewer.
- Defining the 2-brief cap and standing auto-commit/push workflow.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (`[F]` vendor checks for PSU/SKR Pico/PG5; OV9732 & small birch sheets marked `[E]`) |
| G2 · Calculation | Passed (`report()`, `bom.py`, `72` core / `73` release / `28` `--exact`, `0` warnings, fresh no-dev build identical) |
| G3 · Disagreements | Passed (whole-mm `2020`, `5.18:1` PG5 ratio, `465 / 483.5 mm` closed-flap width > frame) |
| G4 · Hygiene | Passed (zero local paths or private filenames in repo; relative links verified) |
| G5 · Reference intact | Passed (`reference/`, `step/`, `private/` untouched & gitignored) |
| G6 · Audit | Passed (independent `pytest` re-run, 6 PNGs visually inspected incl. hero/overview/drive/chute/feeder/electronics, `analysis.py` & `conftest.py` diff audited) |
| G7 · Physical test | Pending (**B1–B5** in [ADR 0003](../adr/0003-desktop-compact-architecture.md#mandatory-bench-tests-before-full-build)) |

## What remains open

- Pick `desktop_2lvl` vs `desktop_3lvl` for the first physical prototype.
- Optional workshop tweaks deferred until prototype inspection: `chute_top` flange height on `3lvl` (`219.7 mm` on `220 mm` bed), Motedis internal brackets (`Innenwinkel`), and confirming real `C4` `1080p`/`2K` vs `4K` camera (`B4`).
- `C3` / `C4` V2 STL parts still need a `256 mm` bed (stator `240 mm`); modeled at `500 g` `[E]`.
- `PG5` real ratio (`5.18:1`) must be set in firmware config.
- `README.md` intentionally omits headline build-cost numbers until physical quotes are verified.

## Next steps

1. Run physical bench tests **B1–B5** (prioritizing **B1** `1×15` beam drop across untouched `C3 → C4` and **B2** printed `mini_helical` metering).
2. Decide between `desktop_2lvl` (24 bins) and `desktop_3lvl` (36 bins) for Prototype 1 and record `[M]` measurements in a prototyping log.
