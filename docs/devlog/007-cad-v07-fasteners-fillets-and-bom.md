# Devlog 007 · CAD v0.7 fasteners, fillets, CAD-derived BOM and mobile Pages

Date: 2026-12-25. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** We completed a full fastener and interface audit across all five sub-assemblies (**zero heat-set inserts**, zero cross-drilled rods, `24` corner brackets with `48` M5 T-slot screws, captured M3 nuts in the shaft head and hubs, slit-jaw flap clamps on hand-filed flats, and `yoke_low` grounded on the plate), added laser (`R2–R3 mm`, `R0.8–R1.0 mm` roots) and FDM (`R2–R3 mm` fillets, `0.6 mm` 45° bed chamfers) DFM rounding, built a **CAD-derived BOM** (`bom.py`, offline/Pages `bom.html`, `bom.json`, `index.html`) plus a mobile collapsible drawer in `viewer.html`, and fixed a Linux `fork()` + OpenCASCADE CI deadlock in `ProcessPoolExecutor` by switching to `spawn`. Automated tests rose from `140` to **`153` (`0` warnings)**. Nothing has been physically built yet (`G7` pending).

## What we did

1. **Complete fastener & interface audit (zero heat-set inserts).**
   - **Frame:** upgraded `16 → 24` corner brackets with `48` M5 × 8 T-slot screws/T-nuts; flush countersunk M5 screws for `base_board` (`4`) and `feeder_plate` (`8`); `4 ×` M5 × 20 feet threaded into tapped post cores.
   - **Shaft head:** replaced the last `4` `heat_set_insert`s in `bearing_housing` with **4 side-loaded captured M3 nuts** (enforced by `test_no_heat_set_inserts`); added an M3 grub screw + captured nut in `magnet_cap`.
   - **Base & rotor:** fastened `lazy_susan_lower` (`4 × M5` with nuts) and `index_sensor` (eared housing, `2 × M3` with nuts) through `base_board`; added `2 × M3` screws + captured nuts per hub collar with matching holes in `hub_rings_3mm.dxf`; clamped `drive_wheel_188t`, `shaft_coupler`, and `top_collar` with `2` T-slot screws each; bolted wheel-to-turntable (countersunk, clearing belt) and coupler-to-deck (`4 × M5` each, holes in `bottom_deck_6mm.dxf`); merged `index_flag` directly into `drive_wheel_188t`.
   - **Chute & linkages:** replaced cross-drilled `Ø1.5 mm` spring pins on `flap_panel` with **two slit jaws pinched by M3 × 5 countersunk screws + captured M3 nuts onto hand-filed `0.5 mm` flats** on the `Ø3 mm` rod; added M3 locknuts on linkage pins, centre horn screw, and M3 grub screws on `crank_arm` and `rod_collar`. The locknuts pushed linkages `6 mm` outward, extending servo screws to **M3 × 35**.
   - **Helical cradle:** added `4` printed yoke cleats plus M5/M3 fasteners for yokes, rails, end stop, NEMA 17 (on spacers), and `discharge_guide` — catching that `yoke_low` had been floating `6 mm` above `feeder_plate`.
   - Added `test_every_part_is_fastened` so no solid floats unfastened outside explicitly listed glued, pressed-in, lift-off, or V2-envelope parts.
2. **Laser & FDM fillets and chamfers.**
   - **Plywood (shared sketch → solid + DXF):** `R2.0–R3.0 mm` on outer corners, `R0.8 mm` hook roots, `R1.0 mm` arm roots. Bin side-wall front corners use `R2.0` (keeping `20.0 mm` mouth margin; `R2.5` cut it to `19.9 mm`).
   - **Printed parts:** `R2–R3 mm` vertical/root fillets and `0.6 mm` 45° bed-contact chamfers (`flap_panel` keeps only one `R1.5` edge and no bed chamfer so its sealing/sliding faces remain sharp).
3. **CAD-derived BOM & mobile Pages.**
   - Added `bom.py` (`tinysorter-cad bom`), `bom.html` (offline/mobile search, category filter, variant toggle, persistent `localStorage` ticks, CSV export), `bom.json`, and `index.html`, plus a `Hide` / `Controls` collapsible drawer in `viewer.html` for screens `<= 640 px`.
   - Every solid of `build_sorter()` must map to exactly one row; unknown parts fail the build. Only unit prices (`[E]`) and unmodeled electronics/consumables/V2 internals are hand-maintained.
4. **GitHub Pages CI fix & V2 feeder BOM audit.**
   - Cancelled stalled Actions run `51677376737` after confirming it hung in `tinysorter-cad build` on `ubuntu-latest` (`fork` + OpenCASCADE in `ProcessPoolExecutor`). Switched both `export.py` and `bom.py` to `mp_context=multiprocessing.get_context("spawn")`, added `timeout-minutes: 10`, and passed `--frozen --no-dev` in `.github/workflows/pages.yml`.
   - Refined `_v2_rows()` in `bom.py` to break out realistic per-channel V2 printed sets (`C1–C4`), list the three V2 parts exceeding `235 × 235 mm` (`stator` `240 mm`, `layout-guide` `249 × 233 mm`, `bulk-cap` `247 × 247 × 244 mm`), and add C1's **`3 × 228 mm` 2020 extrusion support legs** (`ext-2020-c1`, `0.68 m`).

## `v0.6 → v0.7` comparison (`tinysorter-cad report` & `bom`)

| Metric | `v0.6` | `v0.7` |
|---|---:|---:|
| 2020 corner brackets / T-slot screws | `16` / unmodeled | **`24` / `48` M5 × 8** |
| Heat-set inserts | `4` (`bearing_housing`) | **`0`** (enforced by test) |
| Flap-to-rod retention | `2` cross-drilled spring pins | **`2` slit jaws + M3 × 5 + captured nuts** (hand-filed flats) |
| Servo mounting screws | shorter | **M3 × 35** (linkages `+6 mm` out for locknuts) |
| Min walls (`motor_bracket` / `tensioner_slide` / `bearing_housing` / `magnet_cap` / `top_collar`) | `5.10 / 5.15 / 5.00 / 4.20 / 3.86 mm` | **`5.10 / 5.15 / 5.00 / 4.05 / 3.82 mm`** (`3.79` at shaft corners) |
| Fastener count (`c1_c4` / `helical`, T-nut counted separately) | uncounted | **`332` / `364`** |
| 2020 extrusion in CAD (`c1_c4` / `helical`) | `10.53 / 11.14 m` | **`10.53 m` (+`0.68 m` V2 C1 legs) / `11.14 m`** |
| 3 mm birch net / gross (`c1_c4` & `helical`) | — | **`1.95 / 4.44 m²`** |
| 6 mm birch net / gross (`c1_c4` & `helical`) | — | **`0.31 / 0.48 m²`** |
| Sawn boards (`c1_c4` / `helical`) | — | **`0.51 / 0.57 m²`** |
| Printed PLA / PETG (`c1_c4` / `helical`) | — | **`129 / 595 g`** vs **`1,171 / 595 g`** |
| Estimated total `[E]` (`c1_c4` / `helical`, `3+1` delta) | hand estimate | **`475 €` / `490 €`** (`+32 €` for `3+1`) |
| Machine mass empty (`c1_c4`), drum loaded | `20.91 kg`, `11.68 kg` | **`21.12 kg`**, **`11.78 kg`** (`0.424 kg·m²`) |
| Tipping push empty (`c1_c4` / `helical`) | `51 / 64 N` | **`51.8 / 65.5 N`** (`290.8 / 295.1 mm` margin) |
| Automated `pytest` checks | `140` (`0` warnings) | **`153` (`0` warnings)** |

## What we measured

No physical hardware tests yet (`G7` pending). Digital verification on `v0.7`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` (independent G6 re-run) | **153 passed**, **`0` warnings** (`308.87 s`) | 0 failures, 0 warnings | Yes |
| `tinysorter-cad build` / `bom` / `report` | All exited `0` (with `mp_context="spawn"`) | Exit `0` | Yes |
| `test_no_heat_set_inserts` & `test_fasteners_have_no_helical_threads` | Passed (`c1_c4` & `helical`) | `0` inserts, smooth fasteners | Yes |
| `test_every_part_is_fastened` & `test_bom_matches_cad_parts_and_fasteners` | Passed (`332` / `364` fasteners mapped) | `0` floating, `0` unmapped | Yes |
| Zero interference across poses including `3+1` | Passed | `0` clashes | Yes |
| All 4 rendered PNG sheets inspected visually | Verified (includes 2 flap-clamp close-ups) | No visual flaws | Yes |

## What we corrected

| Issue | What verification showed | Caught by |
|---|---|---|
| `yoke_low` floated `6 mm` above `feeder_plate` | Exposed when adding cradle fasteners | Executor fastener audit |
| Captured nut inline with grub screw didn't fit `6 mm` flap barrel | Switched to two slit jaws pinched by M3 × 5 onto hand-filed flats | Executor geometry check |
| Locknuts shifted linkage `6 mm` outward | Extended servo screws to M3 × 35 | Executor linkage check |
| `R2.5` bin front fillet dropped mouth margin to `19.9 mm` | Reduced to `R2.0` (`20.0 mm` margin restored) | Executor clearance check |
| Actions run `51677376737` hung >20 min in `tinysorter-cad build` | Linux `fork()` + OpenCASCADE deadlock; switched both pools to `spawn` | Orchestrator G6 audit |
| `_v2_rows()` used flat `8 €` per channel and omitted C1 2020 legs & big STLs | Split `C1–C4` specs/costs, added `3 × 228 mm` C1 legs, noted `layout-guide` & `bulk-cap` (`462 → 475 €`) | Orchestrator G6 audit |

## What required a human

- Requesting a pre-order assembly/fastener audit, laser/FDM corner fillets, a BOM + mobile-accessible 3D viewer on GitHub Pages, and investigating how Sorter V2's feeder channels are supported.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (V2 `arranging-c-channels.md` & STL bounding boxes verified; prices tagged `[E]`) |
| G2 · Calculation | Passed (`build`, `bom`, `report`, and `153` `pytest` checks independently re-run) |
| G3 · Disagreements | Passed (flap slit jaws instead of inline nut; `c1_c4` `462 → 475 €` after V2 C1 leg/cap audit) |
| G4 · Hygiene | Passed (`0` leaks in `cad/`, `0` broken relative links) |
| G5 · Reference intact | Passed (6 `reference/` repos clean; `private/` 13 files & `step/` 10 files untouched) |
| G6 · Audit | Passed (independent `pytest`, `build`, `bom`, `report`, leak scan, `git diff --stat`, 4 PNGs reviewed) |
| G7 · Physical test | Pending |

## What remains open

- **Lazy Susan ring overhang:** the model expects the turning ring to overhang the fixed one so the nuts clear — inspect a real `200 mm` turntable before drilling.
- **Flap clamp jaw grip:** uncalculated; list `flap_panel` in PETG because the jaws flex, and test for slip over repeated cycles.
- **Assembly order:** the two T-slot clamp screws of `drive_wheel_188t` are only reachable before `bottom_deck` goes on.
- **Large V2 & helical parts:** `stator` (`240 mm`), `layout-guide` (`249 × 233 mm`), and `bulk-cap` (`247 × 247 × 244 mm`) exceed a `235 × 235 mm` bed; the current printed `helix` and `298 mm` roller cores require sectioned prints.

## Next steps

1. Verify GitHub Pages deploys cleanly with the `spawn` CI fix.
2. Execute **`CAD v0.8`**: model and compare five feeder options on the shared `658 mm` `feeder_plate` (`c1_c4`, `step_feeder`, `paddle_wheel`, `flatpack_helical`, `cleated_belt`) with laser-cut C2/C3 stands, an `80 mm` passive pre-screen grate, comparative renders, BOM/pricing, and pros/cons.