# Devlog 009 · CAD v0.9 short stave & rolled helicals, support-free FDM prints and EU pack BOM

Date: 2026-12-25. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** CAD `v0.9` retires the three shear-gap feeders from `v0.8` (`step_feeder`, `paddle_wheel`, `cleated_belt`) and replaces the `420 mm` rolled tube with two **`280 mm` zero-shear lift-off cartridges** on the same `2+1` (`28` bins, `658 mm` `feeder_plate`) baseline: **`short_stave_helical`** (eight flat staves — six birch, two clear cast acrylic — with 13 straight `16°` baffles) and **`short_rolled_helical`** (rolled `1 mm` clear sheet on three combs and three `1 mm` PP split-ring flights), alongside **`c1_c4`** as the untouched V2 reference. Both short cartridges sit at **`764 mm`**, eliminate the rear dead pocket, and are driven by a **laser-cut `6 mm` birch `84T` geared hoop + `20T` PETG pinion (`m = 2.5`, `130 mm` center distance, `0.3 mm` backlash)** so dust cannot cause slip. All **16 printed part kinds** were redesigned to need **zero supports (`0 mm²` overhang)**, verified by `test_printed_parts_need_no_supports`. The BOM now includes **Smart EU pack / kit buying `[E]`** (`475 → 416 €`, or `~380 €` with optional non-safety cuts; certified external `24 V 120 W` PSU strictly non-negotiable). Total laser pack: **`25` DXFs** (`24/25` fit `400 × 300 mm`), `viewer.html` **`5.85 MB`**, and **`198 passed, 0 warnings`** (`533.84 s`). Nothing has been physically built yet (`G7` pending).

## Three-preset comparison (`2+1`, shared `658 mm` `feeder_plate`)

Every machine shares the same `719 g` (`51.3 h` at `14 g/h`) of printed parts below `feeder_plate`, `10.53 m` of 2020 extrusion, and `0.51 m²` of sawn boards. "Feeder EUR" is what a machine costs above the rows all three share. `drum_mass_loaded_kg` is `11.78 kg` (`0.424 kg·m²` inertia, `1.71×` belt margin at `2 s` / `25.6 N`).

| | `c1_c4` | `short_stave_helical` | `short_rolled_helical` |
|---|---|---|---|
| Barrel length | — | `280 mm` | `280 mm` |
| Loading height (mm) | `1,163` | **`764`** (seat; fill on table) | **`764`** (seat; fill on table) |
| Bounding box (mm) | `686 × 668 × 1,163` | `698 × 668 × 1,065` | `698 × 668 × 1,069` |
| Empty machine mass (kg) | `21.12` | `21.58` (cartridge `0.67`) | `21.38` (cartridge `0.47`) |
| Empty tipping push (N) | `51.8` (`290.6 mm` margin) | `58.7` (`295.5 mm` margin) | `58.3` (`297.0 mm` margin) |
| Hopper capacity | **`8.5 L`** | `2.2 L` tumbling (`2.8 L` to lip) | `2.2 L` tumbling (`2.8 L` to lip) |
| Feeder EUR `[E]` | `35.85 €` | `34.99 €` | `34.18 €` |
| Whole machine, per piece `[E]` | `475.41 €` | `474.55 €` | **`473.74 €`** |
| Whole machine, EU packs/kits `[E]` | `417.05 €` | `416.19 €` | **`415.38 €`** |
| After optional non-safety cuts `[E]` | `381.05 €` | `380.19 €` | **`379.38 €`** |
| New feeder prints `[E]` | `0 g, 0 h` | `37 g, 2.6 h` | `37 g, 2.6 h` |
| V2 prints `[E]` | `3,300 g, 236 h` | `1,550 g, 111 h` | `1,550 g, 111 h` |
| Fasteners (T-nut sep.) | `332` | `446` | `400` |
| Parts `> 235 × 235 mm` | `8` (`4` stators, `3` guides, `bulk-cap`) | **`3`** (`V2` stators) | **`3`** (`V2` stators) |
| Feeder laser beds (`400 × 300 mm`) | `0` | `3× 6 mm`, `4× 3 mm`, `1×` acrylic | `3× 6 mm`, `3× 3 mm`, `2× 1 mm` PP |
| Travel round C2 / C3 / C4 | `255° / 255° / 279°` | **`260° / 250° / 270°`** | `259° / 250° / 270°` |
| Gear drive (`84T/20T`, `m = 2.5`) | — | `2.3 N` tooth force, `8.6×` mesh hold-down | `2.2 N` tooth force, `7.0×` mesh hold-down |
| NEMA 17 torque margin (`0.4 N·m`) | — | `3.13×` (`0.064 N·m` needed) | `3.28×` (`0.061 N·m` needed) |
| Pros | Proven; largest hopper | All flat parts, no slip, fast swapping | Half the parts, clear all round |
| Cons | Most printing; highest loading point | Many small parts, rattles at corners | Sheet and flights bent by hand |
| Jam risk (judgment) | Low–medium | Low | Low |
| Iteration ease | Slow | **Fast** | Medium |

- **Gear drive details:** `84` internal teeth in the `6 mm` birch hoop and `20` external teeth on the PETG `drive_pinion` (`4.2:1`, module `2.5 mm`, `130 mm` center distance, `0.3 mm` backlash). A plain shoulder on the pinion rolls on the hoop rim to carry weight and hold center distance while teeth only push. TMC2209 current should be set to stall before breaking a tooth.
- **Table sieve:** `table_sieve_3mm.dxf` (`210 × 210 mm`) is a loose birch pre-screen disc keeping out items wider than `79 mm` while filling the cartridge vertically on a table.
- **3+1 delta:** adding a third upper level costs **`+32.36 €`** (`+32 € [E]`), verified structurally for all presets.
- **Laser safety:** **NEVER laser-cut PVC** (chlorine gas). Clear staves are cast acrylic, rolled flights are `1 mm` PP, and the `572 × 274 mm` rolled clear outer sheet is hand-cut PETG or polycarbonate.

## Support-free FDM prints (`0 mm²` overhang on all 16 parts)

"Before" counts both planar and curved faces steeper than `45°` starting more than `0.8 mm` above the bed in `v0.8`. Every part now passes `test_printed_parts_need_no_supports` at **`0 mm²`**.

| Part | Bed orientation | Min wall (mm) | `v0.8 → v0.9` overhang (`mm²`) | Key change |
|---|---|---:|---:|---|
| `motor_bracket` | upside down, motor plate down | `5.0` | `1,659 → 0` | Flat plate (`171 g`) + `3 mm` birch `motor_shim` carrying pilot recess |
| `tensioner_slide` | upside down, sliding face down | `5.1` | `42 → 0` | Nut slot ends in a `45°` V |
| `bearing_housing` | as it hangs, slab down | `5.5` | `1,534 → 0` | Columns from bed, cone over bearing, screws from below |
| `as5600_holder` | upside down, flat top down | `2.0` | `1,945 → 0` | Board lies on top, conical hollow |
| `magnet_cap` | upside down, wide end up | `4.05` | `840 → 0` | `45°` cone on top, coned magnet seat |
| `shaft_coupler` | upright, flange down | `1.7` | `22 → 0` | Screw heads in slots open to top |
| `discharge_guide` | wall flat, foot leaning up `23°` | `3.0` (`0.9` feathered edge) | `3,926 → 0` | One flat wall and foot instead of curved wall |
| `drive_pinion` | teeth down, hub up | `2.65` | new `→ 0` | Every step above tapers inward (`100%` solid PETG) |
| `top_collar` | upright | `3.8` | `0 → 0` | Unchanged |
| `shaft_collar` | either way up | `2.05` | `0 → 0` | Unchanged |
| `chute_flange_left`, `_right` | on end, L down | `5.0` | `0 → 0` | Unchanged |
| `chute_bracket` | face against chute down | `5.0` | `0 → 0` | Unchanged |
| `servo_standoff` | standing on end | `2.0` | `0 → 0` | Unchanged |
| `drive_wheel_188t` | flange with flag down | — | `0 → 0` | Unchanged |
| `flap_panel` | free edge down, with brim | — | `0 → 0` | Unchanged |

## Smart EU pack / kit buying (`short_stave_helical` `[E]`)

Individual row quantities stay exact in [the interactive BOM](https://donmerendolo.github.io/tinysorter/bom.html). Packs below the main table are only counted when cheaper for a single machine:

| Pack or kit | Pieces → pack `[E]` | Counted? |
|---|---:|---|
| `5 × NEMA 17`, EU warehouse | `36.00 → 20.00 €` | Yes |
| `5-axis` printer mainboard with `5 × TMC2209` | `30.50 → 26.00 €` | Yes |
| `3 × OV9732` USB cameras with cables + plain hub | `34.50 → 24.00 €` | Yes |
| `2 × 1220 × 2440 mm` `3 mm` poplar sheets (bins, hoods, chute) | `38.40 → 24.00 €` | Yes |
| `2020` corner kit (brackets, T-nuts, `M5 × 8`) | `24.96 → 12.00 €` | Yes |
| `1 × 1220 × 2440 mm` `3 mm` birch sheet | `10.80 → 35.00 €` | No (from 2nd machine) |
| `1 × 1220 × 2440 mm` `6 mm` birch sheet | `14.00 → 55.00 €` | No (from 3rd machine) |
| `M3` screw and nut assortment | `8.03 → 9.00 €` | No |
| `10 ×` bearing `608` | `1.80 → 3.00 €` | No |
| **Whole machine (`short_stave_helical`)** | **`474.55 → 416.19 €`** | — |

Optional further cuts (`380.19 €` total): `3 mm` corrugated cardboard bins (`−11 €`), NEMA 17 on the `2+1` drum (`−13 €`), tapped `M5` corners without brackets (`−7 €`), and reusing an existing USB hub (`−5 €`). Leaving out the guard and interlock (`−18 €`, `362.19 €`) is flagged strictly for solo adult bench tests — **never in a classroom**. **The certified external `24 V 120 W` PSU is non-negotiable** and has no cost-cut or reuse option.

## What we measured & verified

No physical hardware tests yet (`G7` pending). Independent G6 verification on `v0.9`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` (independent G6 re-run) | **198 passed**, **`0` warnings** (`533.84 s`) | 0 failures, 0 warnings | Yes |
| `uv run tinysorter-cad report` | Exit `0`, all 3 presets verified | Exit `0` | Yes |
| `uv run tinysorter-cad bom` (post-G6 PSU fix) | `475 / 417 / 381`, `475 / 416 / 380`, `474 / 415 / 379 €`; `3+1: +32 €`; `psu_cuts=0` | Matches `cad/README.md` | Yes |
| `mp_context="spawn"` audit | Present in all 4 pools (`bom.py`, `cli.py`, `export.py`, `render.py`) | 4/4 pools | Yes |
| All 6 PNG sheets inspected visually | `compare_helical.png`, 3 overviews, 2 detail sheets clean | No floating/inverted parts | Yes |
| `cad/` & docs leak/link scan | `0` new leaks, `0` broken links, `0` external URLs | `0` hits | Yes |
| Headless Edge checks (executor) | Desktop + mobile `viewer.html` (`5.85 MB`) & `bom.html` OK | 0 JS/WebGL errors | Yes |

## Deviations & physical checks still needed

- **Pack price target:** Smart EU packs reach `416 €` (versus an aspirational `370–395 €` target), crossing into `~380 €` only with the four optional non-safety cuts.
- **C3 / C4 travel:** `250°` and `270°` are slightly below V2's `255°` and `279°` (`C2` improves to `260°`).
- **Ø80 ball vs C2 camera ring:** clears the modeled envelope by **`0.1 mm`** — measure the real camera ring before cutting the yokes.
- **Gear backlash:** cut one `6 mm` birch hoop first; kerf, damp birch, or slight ovality could consume the `0.3 mm` backlash.
- **Climb landing & sieve:** pieces carried up the wall may land `~35°` closer to the C2 exit, and long thin beams can still pass the `79 mm` sieve end-on.
- **Rolled barrel pocket & C2 occlusion:** up to a `2.7 mm` gap remains behind the first flight in `short_rolled_helical` (smaller than the thinnest `3.2 mm` plate), and `discharge_guide` obscures a strip of C2 on the exit side.
- **Render concurrency note:** run `tinysorter-cad render` solo (`~3m 20s`); running it concurrently with `pytest` and `report` caused one crash during executor iteration.
- **Cosmetic DXF label overlap:** adjacent narrow comb labels touch slightly in one tile of `overview_short_rolled_helical.png` (no geometry impact).
- **Mid-run commit interaction:** earlier docs commit `3e4250d` swept up a pre-staged `flatpack_helical.py → short_helical.py` rename; `f8fa678` reverted it cleanly in `HEAD` before this `v0.9` commit recorded the full rename and edits together.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (shared assumptions & `[E]` tags documented in `bom.py` & `cad/README.md`) |
| G2 · Calculation | Passed (independent `report`, `bom` & `198` `pytest` checks, `0` warnings) |
| G3 · Disagreements | Passed (pack total vs target, `0.1 mm` C2 ring clearance, `0.3 mm` backlash & `2.7 mm` gap reported) |
| G4 · Hygiene | Passed (`0` leaks, `0` broken links, `.ruff_cache/` & `.pytest_cache/` gitignored, stale `v0.8` outputs deleted) |
| G5 · Reference intact | Passed (6 `reference/` repos clean; `private/` 13 & `step/` 10 untouched) |
| G6 · Audit | Passed (removed `adult_only` PSU reuse cut from `bom.py`/`bom.html`, added negative `pytest` guard, added cache dirs to `.gitignore`; all 6 PNGs inspected) |
| G7 · Physical test | Pending |

## Next steps

1. **CAD `v0.10`:** add pure-Python offline SVG thumbnails (isolated part / 2D DXF layout + ghosted in-machine locator view) to every row of `bom.html`, with a zoom modal and `"Highlight in 3D viewer"` deep-link (`?focus=`).
2. Run physical Stage 0/1 checks from [Prototyping 01](../prototyping/01-v06-bench-tests-and-first-cuts.md) (first hoop backlash check, real C2 camera ring clearance, kerf calibration, and flap clamp cycle test).
