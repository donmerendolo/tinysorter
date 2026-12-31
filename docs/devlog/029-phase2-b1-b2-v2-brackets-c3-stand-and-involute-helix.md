# Devlog 029 · Phase 2 `B1/B2` feeder bench: `< 215 mm` V2 `C3`/`C4` brackets, `C3` birch stand & real `79T/20T` involute `mini_helical`

Date: 2026-12-31. Phase: CAD (**Phase 2 — `B1/B2` Bench Architecture**, Brief 1).
Orchestrator: Orchestrator (Neon). Executor: Astra 6.3 (`gpt-6.3-astra`, `medium` — completed implementation before hitting ChatGPT Plus 5 h usage cap at 99%); Orchestrator completed G6 audit fixes, cleanup, solo render, all 8 gates, and publication directly with explicit owner authorization.

**Summary.** **`v0.29.0`** opens Phase 2 on top of the frozen `v0.28.0` (`Ø430 mm`, `606 × 512 mm`) desktop layout by turning the feeder sub-assemblies (`B1/B2`) into buildable geometry: (1) two-piece printable `< 215 mm` (`0 mm²` overhang) `C3`/`C4` drive mounts (`bracket_spider` + `bracket_motor_arm`) routed through the **real `224°–264°` skirt cutout** measured in V2's `stator-323b2d1f94a5.stl` `[F]`, (2) a three-trestle cross-lapped `6 mm` birch `C3` stand (`c3_stand`, parametrically supporting `80` and `100 mm` `c3_drop`), and (3) a printable `215 mm` **`79T/20T` module-2 `20°` involute `mini_helical`** (`contact_ratio = 1.690`, rear `608` `45°` thrust cone) on a 4-board tabbed `6 mm` birch cradle (`yoke_rear`, `yoke_front`, `2 × stringer`). Independent G6 audit widened `C4`'s idler-to-boss clearance **`10×` (`0.24 → 2.38 mm`)** at `DRIVES["C4"] = (−53.0°, −17.0°)` (`2.02 mm` motor-to-stator), replaced `1,350` redundant trapezoidal tooth faces on unmodified stock V2 gears with smooth pitch-cylinder envelopes (verifying all three full swept tip cylinders in tests), removed opaque `_cache_measurements` disk verdict caching from `conftest.py` (cutting cold pytest **`55.3 → 28.0 s`** and hitting **`10.00 s`** uncached warm solo median with `0` warnings), deleted `58` untracked scratch files (`1.63 MB`), and regenerated the black `overview_desktop_3lvl.png` cleanly. All 8 independent G6 gates pass with `unexpected: 0` clashes, `psu_cuts: 0`, and byte-exact `no-dev` parity.

## What we did

1. **Real V2 STL drive audit & two-piece printable `< 215 mm` brackets (`params.py`, `channels.py`, `test_project.py`).**
   - Measured V2 `stator-323b2d1f94a5.stl` (`Ø240 × 69 mm`, exit `273°–313°`) and `nema-bracket-8b2bea87360e.stl` (`255.9 × 210.7 mm`) directly `[F]`: the skirt has **only one opening** (`224°–264°`, `−69°..−29°` from exit, `41°` wide), and stock `12T input-gear` spans `9.5–30.352 mm` above the channel base, fixing **`MOTOR_FACE = 34.752 mm`** (`Z = 34.752..74.752 mm` motor body).
   - Replaced the placeholder motor offsets with two-piece printable `< 215 mm` mounts (`bracket_spider` flat on bed rotated `46°`, `bracket_motor_arm` inverted on motor face, `0 mm²` overhang, `min_wall >= 2.0 mm`): `C3` at **`(−46.0°, 0.0°)`** and `C4` at **`(−53.0°, −17.0°)`** (G6 fix moving off Astra's `0.24 mm` boss squeeze).
   - Unmodified stock V2 `130T/24T/12T` (`m = 1.5 mm`) gears are kept as smooth pitch-cylinder envelopes (`Ø195 / Ø36 / Ø18 × 8 mm`) in CAD, while `test_bench_fabrication_and_mesh` checks full swept tip cylinders (`r_tip = 99.0 / 20.28 / 10.5 mm`, `+0.1 mm` radial/axial witness) against `[stator, spider, arm]` and asserts `>= 2.0 mm` radial idler-to-boss clearance.
2. **Cross-lapped `6 mm` birch `C3` stand (`channels.py`, `feeder.py`, `params.py`).**
   - Replaced the placeholder round columns with `c3_stand`: three pairs of interlocking `6 mm` birch cross-lapped webs/ribs (`STAND_ANGLES` from `28.4 + 360/14 * k`, `k ∈ {1, 5, 10}`, `STAND_RADIUS = 109.5 mm`), automatically adapting to `c3_drop = 80 mm` (`default`) or `100 mm` (**B1** fallback).
3. **Real `79T/20T` involute `mini_helical` & 4-board tabbed birch cradle (`mini_helical.py`, `params.py`, `render.py`).**
   - Replaced the smooth `mini_helical` ring/pinion envelopes with a printable `215 mm` `79T` module-2 `20°` involute gear ring (`1-tooth` bevel sector array, `Ø162 mm` outer, `contact_ratio = 1.690`, `99.0 mm` center distance) meshing with a `20T` D-bore pinion, plus a rear `608` `45°` thrust-cone pocket (`1.49 L` to lip, `7.06×` NEMA 17 margin, `2.3 N` least roller load).
   - Replaced placeholder legs with a 4-board `6 mm` birch tabbed cradle (`yoke_rear`, `yoke_front`, `2 × stringer`), `63.15 mm` clear of top-deck electronics and `20.27 mm` inside the plate edges.
4. **G6 audit fixes, cleanup & uncached warm-test speedups (`params.py`, `channels.py`, `conftest.py`, `analysis.py`, `layout.py`, `test_project.py`, `index.html`, `viewer.html`).**
   - Deleted **`58` untracked scratch files (`1.63 MB`)** left behind by Astra's sudden quota cutoff (`temp.prof`, `*.py`, `*.txt`, `*.json`).
   - Removed opaque verdict disk-caching `_cache_measurements` from `conftest.py` (keeping clean `BinTools` `TShape` bundling for `low`, `high`, `c3_drop=100` feeder, and `barrel_sweep`), replaced `1,350` stock gear tooth faces with pitch cylinders (`viewer.html` **`1.08 → 0.92 MB`**, GLBs **`−25%`**), and fixed `test_bench_fabrication_and_mesh`'s idler tip witness to a hollow `tube(20.38, 11.0, ...)`.
   - Kept uncached solo warm `pytest` at **`10.00 s` median** with zero relaxed checks via 4 clean optimizations: cylinder envelope for `drive_pinion` inside `test_untouched_v2_channels_c3_c4_and_travel`, `tube(...)` instead of `cyl - cyl` in `test_drive_hangs_in_the_core_of_the_drum`, pure-Python `lru_cache` on `_mouth_blocked` and `bin_room`, and in-memory-only `_DIST_PAIR` rigid-pair cache in `analysis.clearance_between` (never written to disk).
   - Re-ran `render` cleanly solo, fixing the black `overview_desktop_3lvl.png` (`92 KB → 574 KB`), updated `viewer.html` / `index.html` banners (keeping `"Phase 1 schematic"` invariant), and synced `cad/README.md` with fresh `report()` values (`108 / 94` solids, `12.31 / 11.03 kg`).

## What we measured · `v0.28 → v0.29` (`[C]`)

| Metric | `v0.28` (Phase 1) | `v0.29` (`desktop_3lvl / desktop_2lvl`) | Note |
|---|---:|---:|---|
| Solids / overlay zones | `88 / 19` (`74 / 15`) | **`108 / 19` (`94 / 15`)** | `+20` feeder bench parts |
| Envelope (`X × Y × Z`, mm) | `606 × 512 × 815.4 / 678.4` | **`606 × 512 × 815.4 / 678.4`** | Unchanged frozen layout |
| Modeled mass (kg) | `11.83 / 10.55` | **`12.31 / 11.03`** | Brackets + `C3` stand + cradle |
| Tipping margin / push | `236.5 / 233.8 mm` (`53.1 / 63.7 N`) | **`240.1 / 238.0 mm` (`56.1 / 67.8 N`)** | Slightly improved |
| `C3` / `C4` drive pose (`idler, swing`) | placeholder `+253°` | **`(−46.0°, 0.0°)` / `(−53.0°, −17.0°)`** | Real `224°–264°` V2 cutout |
| `C4` idler↔boss (`−66.14°`) / motor↔stator | — | **`2.38 mm` / `2.02 mm`** | G6 fix (was `0.24 / 1.57 mm`) |
| `C4` motor Z (`MOTOR_FACE = 34.752 mm`) | assumed `0–40 mm` | **`34.752–74.752 mm`** | `5.25 / 25.25 mm` below `C3_stator` |
| `C4` motor far-corner projection over mouth | `−` | **`−6.87 mm` (`51.0 mm²`, `0.18%`)** | `51.3 mm` clear of `exit_arc`, `63.4 mm` of `vertical_ball`, `>= 7.7 mm` of `1×15` |
| `C4` mouth blockage / vertical ball | `21.4% / Ø125.66 mm` | **`21.8% / Ø125.53 mm`** | Real `WINDOW = 20.5°` probe |
| `C3` / `C4` travel / barrel↔`C3` rim | `260.79° / 268°` / `7.09` | **`260.79° / 268.0°` / `7.09 mm`** | Preserved |
| `electronics → helix` / `c3_stand → edge` | `60.14 mm` / — | **`63.15 mm` / `38.11 mm`** | `4`-board cradle bbox |
| `mini_helical` teeth / ratio / margin | smooth envelope | **`79T/20T` (`ε = 1.690`, `3.95:1`, `7.06×`)** | `1.49 L`, `2.3 N` least roller load |
| Print envelopes (`spider`, `arm`, `barrel`) | barrel only | **`<= 209.4`, `<= 76.9`, `162 × 215 mm`** | All `0.000 mm²` overhang |
| `viewer.html` / GLBs (`3lvl / 2lvl`) | `389 KB` / `1.10 / 0.96 MB` | **`923 KB` / `2.76 / 2.62 MB`** | Down from `1.08 MB` / `3.66 MB` |

## What we corrected (and why ChatGPT Plus quota spiked)

| Starting assumption | What verification showed | Caught by |
|---|---|---|
| `C4` motor sits at `Z = 0..40 mm` with `>= 40 mm` clearance under `C3_stator` | Stock V2 `input-gear` reaches `30.352 mm`, forcing **`MOTOR_FACE = 34.752 mm`** (`Z = 34.752–74.752 mm`; `5.25 mm` gap at `80 mm` drop, `25.25 mm` at `100 mm`) | Real STL audit (`Astra 6.3`) |
| `0.24 mm` `C4` idler↔boss clearance left on disk | Too tight for FDM tolerance/load; shifted `DRIVES["C4"]` to `(−53.0°, −17.0°)` (**`2.38 mm`** boss, **`2.02 mm`** stator, `>= 2.0 mm` test guard) | Orchestrator G6 audit |
| Stock V2 `130T/24T/12T` modeled with `1,350` fake trapezoidal teeth + `_cache_measurements` verdict disk cache | Unneeded for unmodified STLs; bloated `viewer.html`/GLB and hid test speed regression (`55.3 s` cold). Replaced with pitch cylinders + tip-cylinder tests and dropped `_cache_measurements` | Orchestrator G6 audit |
| `overview_desktop_3lvl.png` black (`92 KB`) & `58` scratch files (`1.63 MB`) | Concurrent VTK render during parallel tests + interrupted cutoff. Cleaned scratch files and ran `render` solo (`574 KB` crisp) | Orchestrator G6 audit |
| `cad/README.md` showed stale `v0.28` solids/mass & `"on hold"` banner | Updated from fresh Gate 7 `report()` (`108 / 94` solids, `12.31 / 11.03 kg`) | Orchestrator G6 audit |

**ChatGPT Plus quota-burn retrospective:** `v0.29` Brief 1 hit the 5-hour cap because (1) four Astra runs stacked inside one 5-hour window (`v0.27` ~14 min, `v0.28` ~13 min, discarded non-cuboid spike ~10 min, `v0.29` Brief 1 ~35 min), and (2) `v0.29` Brief 1 bundled two heavy subsystems (`V2 brackets + C3 stand` + `79T/20T mini_helical + cradle`) *plus* a contradictory `Z = 0..40 mm` / `40 mm` gap constraint vs V2's real `34.752 mm` motor height — sparking `58` scratch scripts/logs (`1.63 MB`) and profiling loops after adding `1,350` stock gear faces. **Rule for Brief 2+:** one subsystem per Phase-2 brief, verify mating reference STL heights before writing brief constraints, and model unmodified stock reference gears as smooth pitch envelopes.

## What required a human

- Freezing `v0.28.0` (`Ø430 mm`, `606 × 512 mm`) as the first-prototype baseline and opening Phase 2 starting with `B1/B2/B3` bench sub-assemblies.
- Explicitly authorizing the orchestrator to complete the G6 audit, cleanup, fixes, and `origin/main` push after Astra hit its 5-hour usage cap at 99% completion.

## Verification gates (independent G6 on final `v0.29.0`)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| 1. `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0`, `ok: true` both presets (`25` checks + `slack`) | Yes |
| 2. `ruff` | `uv --directory cad run ruff check src tests scripts` | `exit=0`, `All checks passed!` (`0` errors) | Yes |
| 3. Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | `73 passed, 3 deselected in 28.03s`, `0` warnings | Yes |
| 4. Warm `pytest` (3× solo) | `uv --directory cad run pytest -q` | **`10.00s / 9.10s / 11.01s`** (median **`10.00s`**, `<= 10.0 s`, `0` warnings) | Yes |
| 5. Full release | `uv --directory cad run pytest -q -m ""` | `76 passed in 38.25s`, `0` warnings | Yes |
| 6. Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | `33 passed, 43 deselected in 46.88s`, `0` warnings | Yes |
| 7. `report` & `inspect` | `report` + `--clashes` (`3lvl` & `2lvl`) | `exit=0`, `unexpected: 0` (sole declared `2304.0 mm³` wiring crossing), `psu_cuts: 0` | Yes |
| 8. Fresh `no-dev` venv | `uv --directory cad run python scripts/check_nodev.py` | `exit=0`, `ok  4 files are the same byte by byte` | Yes |
| Visual review | All 7 solo-rendered PNG sheets (`hero`, `overview`, `detail_chute`, `detail_feeder`) | Clean; `overview_desktop_3lvl.png` fixed (`574 KB`), crisp `79T/20T` mesh, zero clipped labels | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Ready to build `B1/B2` feeder bench | Pending |

## Next steps

1. **Phase 2 · Brief 2** (keep narrow to 1 subsystem): printable 2-piece split `chute` + `flap_1` end-stop/servo mount + folded cardboard bin DXFs + `tinysorter-cad export-bench`.
2. **Physical `B1/B2` feeder validation:** print `< 215 mm` `C3`/`C4` brackets + `79T/20T` barrel/pinion, laser-cut `c3_stand` + 4-board cradle, verify `[M]` `c3_drop` (`80` vs `100 mm`), radial `−90°` `1×15` beam drop, and `5×11` behavior.
