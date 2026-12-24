# Devlog 005 · CAD v0.5 `2+1` baseline, shaft alignment and split chute

Date: 2026-12-24. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6.

**Summary.** Following the owner's `v0.4` review and a 2020 Euler buckling and frame-sway check, we switched the default baseline from `3+1` (`36` bins) to **`2+1` (`28` bins)** (`3+1` remains parametrically verified in `pytest`), widened the upper mouth throat from `50.2` to **`55.2 mm`** (`level_pitch = 194 mm`), aligned the rotating 2020 central shaft squarely with the four shared radial divider/rib planes (`GRID_ORIGIN_DEG = 0°`), split the laser-cut `3 mm` chute into an upper section plus a modular `75 mm` lower discharge cuff and separated the 12 deck ribs so **9 of 10 laser DXFs fit `400 × 300 mm`** (only `bottom_deck_6mm` at `580 × 580 mm` is larger), thickened `magnet_cap` to `4.2 mm`, and eliminated all `pytest` deprecation warnings (`127/127` passing, `0` warnings, deprecation warnings now fail the suite). Nothing has been physically built yet (`G7` pending).

## What we did

1. **`2+1` default baseline (`28` bins), `3+1` still verified.** Set `upper_bin_angles = (45, 45)` (`2 × 8×45°` upper + `12 × 30°` bottom) on both `c1_c4` and `helical` presets. `3+1` (`(45, 45, 45)`, `36` bins) remains one config edit away and is tested for both feeders (interference, `Ø48 mm` sphere at every mouth, and `report()`).
2. **Wider upper mouth throat (`55.2 mm`).** Raised `level_pitch` from `184` to **`194 mm`** (`+10 mm`) and ended the hood roof `7 mm` further from the lip, giving **`7.2 mm` spare** around a `Ø48 mm` solid sphere (up from `~2 mm`). Lip (`40.0°`), open flap (`41.6°`), and `3 mm` downward shingle overlap are unchanged.
3. **Rotating 2020 shaft aligned with the 4 shared radial lines.** Set `GRID_ORIGIN_DEG = 0°` so at `0°`, `90°`, `180°`, and `270°` an upper divider, a bottom divider, and a `deck_rib` share one plane with a T-slot of the 2020 shaft. Added explicit `upper_index_deg` (`−22.5°`) and `bottom_index_deg` (`−15°`) properties; the CAD model, GLB, STEP, and viewer all open at `−22.5°`.
4. **Split two-piece chute & separated deck ribs (`400 × 300 mm` beds).** Split the `3 mm` chute horizontally at `z = 262 mm` (above the bottom bin rim, below the lowest hood sill) into a `396 mm` upper chute and a `75 mm` lower cuff keeping the exact `96 × 96 mm` outer cross-section (`1.95 mm` stream-to-divider gap unchanged). Inside, walls butt flush (`90 × 90 mm` bore with no step); outside, two `3 mm` splice plates (4 M3 bolts each) bridge the sides and the lower bracket clamps the rear wall, while the cuff's inner wall extends `9 mm` past the joint to center it. Separated the 12 `deck_ribs` into `deck_ribs_6mm.dxf`. **9 of 10 laser DXFs now fit `400 × 300 mm`**, enforced by `pytest`.
5. **Thicker `magnet_cap` & zero warnings.** Raised `magnet_cap` minimum wall from `3.0` to **`4.2 mm`** (moving the grub screw up and hanging the `6807` bearing `2 mm` lower so the sensor holder keeps full wall thickness) and replaced deprecated `find_intersection_points` test calls so `pytest` runs with `0` warnings.

## 2020 buckling and lateral stiffness check (`3+1` vs `2+1`)

Computed `[C]` with conservative commercial light 2020 aluminum 6063-T5 (`E = 69 GPa`, `I = 6,500 mm⁴`, `A = 160 mm²`, `r = 6.37 mm`; the CAD `PROFILE_2020` has `I = 7,547 mm⁴`) at `level_pitch = 184 mm` before applying the `+10 mm` throat increase:

| Check | `3+1` (`L_post = 813 mm`) | `2+1` (`L_post = 629 mm`) | Change |
|---|---:|---:|---|
| Post Euler buckling `P_cr` (`K = 2.0`, unbraced sway) | `1,674 N` (`171 kg`/post) | **`2,797 N`** (`285 kg`/post) | **+67%** |
| Post axial SF: nominal (`23 N`) / `20 kg` corner lean (`223 N`) | `72×` / `7.5×` | **`121×` / `12.5×`** | Ample in both |
| Central shaft `P_cr` (`K = 1.0`, pinned-pinned) | `8,329 N` vs `63 N` (`133×`) | **`14,903 N`** vs `42 N` (`357×`) | **+79%** |
| Frame lateral sway (`50 N` horizontal at plate) | `1.00–1.25 mm` fixed · `5.0 mm` sway | **`0.46–0.58 mm`** fixed · **`2.3 mm`** sway | **`2.16×` stiffer** |
| Shaft bending (1 full column vs opposite empty) | `0.053 mm` | **`0.020 mm`** | **`2.6×` stiffer** |

At the final `v0.5` pitch (`194 mm`, `L_post` `+10 mm`), lateral frame stiffness remains `> 2.0×` higher than `3+1`. Pure buckling never threatens either height; **lateral stiffness (`1/L³`)** is the real structural win of `2+1`.

## `v0.4 (3+1) → v0.5 (2+1)` comparison (`tinysorter-cad report`)

| Metric | `v0.4` (`3+1`) | `v0.5` (`2+1`) |
|---|---:|---:|
| Bins | 36 | **28** (`3+1` still tested for both feeders) |
| `level_pitch` | 184 mm | **194 mm** |
| Upper mouth throat | 50.2 mm | **55.2 mm** (`7.2 mm` spare around `Ø48 mm`) |
| Lip / open flap / downward overlap | `40.0°` / `41.6°` / `3 mm` | unchanged |
| `feeder_plate` height | 832 mm | **658 mm** (−174 mm) |
| Loading height (`c1_c4` / `helical` seat) | `1,337` / `841 mm` | **`1,163` / `667 mm`** (−174 mm) |
| Shaft alignment / upper & bottom index angles | `22.5°` off grid · `0° / −7.5°` | **`0°` on grid · `−22.5° / −15°`** |
| Chute walls | 1 length (`645 mm` sheet) | **`396 mm` upper + `75 mm` cuff** (joint at `262 mm`) |
| Stream-to-divider gap | `1.95 mm` (`±0.58°`) | unchanged |
| Min wall: `magnet_cap` | `3.0 mm` | **`4.2 mm`** |
| Min wall: `bearing_housing` / `motor_bracket` / `top_collar` | `5.0` / `5.0` / `3.86 mm` | unchanged (`3.79 mm` collar corner check) |
| Empty mass (`c1_c4` / `helical`) | `22.44` / `25.62 kg` | **`20.78` / `23.96 kg`** |
| Loaded drum mass / inertia | `13.70 kg` / `0.449 kg·m²` | **`11.68 kg` / `0.424 kg·m²`** |
| Total LEGO volume | `27.7 L` | **`23.5 L`** (`2×8×0.52 + 12×1.27 L`) |
| NEMA 23 margin (`2 s` / `3 s`) · `10 mm` GT2 (`2 s`) | `3.5×` / `6.8×` · `1.63×` | **`3.7×` / `7.1×` · `25.6 / 43.7 N` (`1.71×`)** |
| Empty CoG height (`c1_c4` / `helical`) | `512.9` / `567.6 mm` | **`422.7` / `470.2 mm`** |
| Worst single-column edge margin (`c1_c4` / `helical`) | `283.6` / `289.0 mm` | **`285.3` / `290.8 mm`** |
| Tipping push, empty (`c1_c4` / `helical`) | `47.4` / `58.7 N` | **`50.7` / `64.0 N`** |
| Laser DXFs | 8 (2 oversize) | **10 (only `bottom_deck_6mm` > `400 × 300 mm`)** |
| Automated `pytest` checks | 120 (129 warnings) | **127 (`0` warnings; deprecations fatal)** |

**DXF inventory (`cad/out/`, mm):** `chute_upper_3mm` (`396.2 × 221.3`), `chute_lower_3mm` (`396.2 × 280.7`, containing the 4 cuff walls, 2 splice plates, **and** the upper chute's outer wall so neither sheet exceeds `400 × 300 mm`), `hood_3mm` (`384.3 × 220.2`), `hood_top_3mm` (`370.2 × 183.4`), `bin_45deg_3mm` (`261.7 × 270.0`), `bin_30deg_bottom_3mm` (`354.7 × 273.2`), `bottom_deck_locators_3mm` (`288.7 × 291.2`), `deck_ribs_6mm` (`308.8 × 270.1`), `hub_assembly_gauge_3mm` (`105.8 × 227.2`), and `bottom_deck_6mm` (`579.7 × 579.7`, rotated `15°` on the sheet).

## What we measured

No physical hardware tests yet (`G7` pending). Digital verification on `v0.5`:

| Check | Result | Threshold | Pass? |
|---|---|---|---|
| `uv run pytest -q` (independent G6 re-run) | **127 passed**, **`0` warnings** (`190.45 s`) | 0 failures, 0 warnings | Yes |
| Only `bottom_deck_6mm.dxf` exceeds `400 × 300 mm` | Passed (`9/10` fit) | Enforced by test | Yes |
| Shaft T-slots align with 4 shared radial divider/rib planes | `0°` error | `0°` | Yes |
| Split chute flush internal bore, `Ø80 mm` drop, cuff-only & full-chute removal | Passed | Zero clash | Yes |
| `Ø48 mm` sphere at all upper mouths (incl. `3+1` test) | Clears (`55.2 mm` throat) | Zero overlap | Yes |
| All 4 rendered PNG sheets inspected visually | Verified | No visual flaws | Yes |

## What we decided

| Decision | Who | ADR |
|---|---|---|
| Adopt `2+1` (`28` bins) as default baseline (`3+1` kept parametrically verified) | Project owner | [0002](../adr/0002-inverted-drum-architecture.md) |
| Widen upper mouth throat to `55.2 mm` (`level_pitch = 194 mm`) | Project owner + executor | 0002 |
| Align rotating 2020 shaft squarely with the 4 shared divider/rib planes (`GRID_ORIGIN_DEG = 0°`) | Project owner | 0002 |
| Split chute horizontally into `396 mm` upper + `75 mm` cuff and separate `deck_ribs_6mm.dxf` | Project owner + executor | 0002 |

## What we corrected

| Issue | What verification showed | Caught by |
|---|---|---|
| First thicker `magnet_cap` | Still only `3.4 mm` under grub screw and thinned sensor holder to `1.2 mm`; moved grub screw up and bearing `2 mm` lower (`4.2 mm` cap wall) | Wall-thickness check |
| Chute joint detail view | Stray parts and misleading pointer fixed | Visual PNG inspection |
| Plan view rib slivers | Trimmed display projection cleanly | Visual PNG inspection |
| Clipped labels (3 sheets) | Repositioned callouts | Visual PNG inspection |
| Viewer `?flap=3` on 2-level machine | Falls back cleanly to `"None"` (verified in headless Edge) | Viewer check |

## What required a human

- Proposing `2+1` (`28` bins) and asking for a real Euler buckling check before cutting height.
- Spotting the `22.5°` offset between the 2020 shaft faces and the 4 shared divider/rib planes.
- Proposing the modular split lower chute + spreading panels across `400 × 300 mm` laser beds.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (scaled GT2 rating and 2020 datasheet `I` noted explicitly) |
| G2 · Calculation | Passed (`tinysorter-cad report`, 127 `pytest` checks independently re-run, buckling script) |
| G3 · Disagreements | Passed (noted `3+1` upper chute walls reach `590 mm`; upper outer wall rides on `chute_lower_3mm.dxf`) |
| G4 · Hygiene | Passed (`0` hits across 17 CAD files; `0` broken relative links) |
| G5 · Reference intact | Passed (6 `reference/` repos clean; `private/` 13 files & `step/` 10 files untouched) |
| G6 · Audit | Passed (independent `pytest`, `report`, leak scan, `git diff --stat`, and visual review of all 4 PNGs) |
| G7 · Physical test | Pending |

## What remains open

- **Hub plywood rings have no DXF yet** (pre-existing gap from `v0.4`: `hub_ledge`, `hub_step`, and `hub_hook_ring` exist in 3D CAD only).
- **Flushness of the chute butt joint** depends on real plywood thickness and warp (sand the cuff's inner top edge lightly).
- **Bottom-bin indexing tolerance:** still `±0.6°` (`1.95 mm` gap at inner edge of `90 mm` stream).
- **Motor stall vs belt:** `94.2 N` stall pull vs `43.7 N` scaled GT2 rating—limit TMC2209 current (`~0.9–1.1 A`) and acceleration.
- **Physical validation (`G7`):** flap wear/spring pins, `0.5 mm` plywood side gap in humidity, `Ø48 mm` bulky parts, and `C2` discharge guide.

## Next steps

1. Optionally add DXF export for the hub plywood rings (`hub_rings_3mm.dxf`) so the laser cut pack is 100% complete.
2. Inspect `cad/out/viewer.html` (aligned shaft, `2+1` proportions, `−22.5° / −15°` index toggle, split chute).
3. Start physical bench tests (**`D1–D3`**, hardened **`P5`** camera test) and cut one calibration bin.
