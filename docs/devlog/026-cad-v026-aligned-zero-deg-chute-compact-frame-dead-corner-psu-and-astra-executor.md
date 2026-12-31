# Devlog 026 · CAD v0.26 aligned `0°` chute, compact `565×505 mm` frame, under-`C3` `C4` motor, dead-corner PSU & Astra 6.3 executor

Date: 2026-12-31. Phase: CAD (Phase 1 Schematic).
Orchestrator: Orchestrator (Neon). Executor: Astra 6.3 (`gpt-6.3-astra`, Brief 1; hit ChatGPT Plus usage limit right before final sequential gates — independent G6 audit completed by orchestrator).

**Summary.** **`v0.26.0`** is the first milestone executed by **Astra 6.3 (`gpt-6.3-astra`)** with real optimization freedom inside explicit Phase-1 constraints (`Ø430 mm` drum, `8 × 45°` Level 1, shapes-only sorting target). It aligns the chute back to **`chute_angle = 0°`** inside four structural `2020` corner posts while shrinking the machine from `600 × 525 × 832.4 mm` to **`565 × 505 × 815.4 mm`** (**`−9.4%`** footprint area, **`−17 mm`** height on `3lvl`; **`678.4 mm`** on `2lvl`). Four genuine engineering choices drove the gain: (1) tucking `C4_nema17` **under `C3`'s rim** at `+240°` (`141.4 mm` stock gear radius, `16.5 mm` from nearest column, `73.2 mm` from plate edge), freeing `+Y`; (2) flaring the intake asymmetrically on `−X` and `−Y` at `48.2°` while keeping a **`10.0 mm` `mouth_support` plate strip** over `+Y` (widening immediately beneath with zero upward ledge) and deepening `chute_depth` to `80.0 mm` (`277.1 cm²` opening, **`19.1%`** `C4` blockage, **`Ø132.41 mm`** vertical ball drop, **`12.34 mm`** radial landing, **`32.72 mm`** beam-to-cheek clearance); (3) packing the unmodified PSU, electronics bay, and wiring corridor into two rows inside the **`(−X, +Y)` dead corner** (`29.76 / 24.64 / 53.49 mm` from the drum, `psu_cuts == 0`); and (4) hitting the **`42 mm` / `48 mm` `front_height` elbow** while fixing `reduction = 5.18` (real `PG5` ratio → **`4.18× / 5.39×`** running margin). All 8 independent G6 release gates pass with `0` warnings — and median solo warm `pytest` **dropped from `9.08 s` to `7.31 s`**.

## What we did

1. **Compact aligned-`0°` frame & `front_height` elbow (`params.py`, `layout.py`, `test_project.py`).**
   - Aligned `chute_angle = 0.0°` squarely on `+X` and shrunk `frame_x = (−240, 325)` (`−35 mm`) and `frame_y = (−240, 265)` (`−20 mm`), keeping all four full-height `2020` corner posts and whole `525 / 465 mm` beams (`21.0 mm` plate border, `18.0 mm` chute-to-frame clearance, `118.65 mm` to top beam and posts).
   - Set `HEIGHTS` `front_height` to **`42 / 42 / 42 mm`** (`desktop_3lvl`) and **`48 / 48 mm`** (`desktop_2lvl`), lowering `under_plate` to **`511 / 374 mm`** (`517 / 380 mm` plate top, `689 / 552 mm` loading height) and shortening `chute_halves` to **`184.0 / 207.5 mm`** (`<= 212 mm` guard on `3lvl` lower half) and **`190.0 / 58.5 mm`** (`2lvl`).
   - Updated `reduction` from nominal `5.0` to the actual **`5.18`** StepperOnline `PG5` planetary ratio `[F]`.
2. **`C4_nema17` tucked under `C3`'s rim (`params.py`, `channels.py`, `test_project.py`).**
   - Moved `MOTOR_SPOTS["C4"]` from `(141.4, 131.0, 131.0)` to **`(141.4, 240.0, 240.0)`** — keeping the stock gear radius while placing the motor neatly between the channels beneath `C3`'s stator (`40.0 mm` below `C3_stator`, `16.5 mm` from `c3_column_1`, `100.57 mm` from mouth, `73.18 mm` from plate edge).
   - Pulled `c4_at` inward to **`(189.5, 129.5)`**, `c4_exit = −75.0°`, `c3_bearing = 180.0°`, `helical_heading = 109.0°`, `helical_lip_radius = 101.5 mm`, and `helical_lip_side = 40.0 mm` (`barrel_to_c3_rim = 7.09 mm`, `helix_to_plate_edge = 15.71 mm`, `C3 / C4` travel **`265.79° / 255.0°`**).
3. **Asymmetric mouth flare, `mouth_support = 10.0 mm` & deeper `chute_depth = 80.0 mm` (`params.py`, `chute.py`, `layout.py`, `render.py`, `test_invariants.py`, `test_project.py`).**
   - Flared the intake at `48.2°` toward `−X` (drum) and `−Y` (`−98.35 mm`) while extending a **`10.0 mm` strip of `feeder_plate`** over `+Y` (`+65.0 mm`) to support `C4`'s stator; the interior widens immediately beneath the plate leaving zero upward-facing ledge (`mouth = 169.7 × 163.3 mm`, **`277.1 cm²`**).
   - Increased `chute_depth` to **`80.0 mm`** and `mouth_rise` to **`25.4 mm`** (`flap_1 = 101.35 mm`, `Ø77.0 / Ø99.55 mm` balls, `Ø71.8 / Ø77.0 mm` behind closed `flap_2`, `0.0 mm` outer-wall step). This cut `C4` mouth blockage to **`19.1%`**, grew straight-down drop to **`Ø132.41 mm`**, increased radial `1×15` landing to **`12.34 mm`**, and expanded `beam_to_cheek_mm` to **`32.72 mm`**.
4. **Two-row `(−X, +Y)` dead-corner PSU/electronics/wiring layout (`params.py`, `zones.py`, `layout.py`).**
   - Centralized `corner_keepouts` on `SorterConfig`: upright unmodified PSU (`67 × 35 × 197 mm` incl. plugs) sits in the inner row (`29.76 mm` from drum, `32.0 mm` from `post_2`), `electronics` (`120 × 45 × 263 mm`) sits along `+Y` (`24.64 mm` from drum, `5.0 mm` from `post_2`, **`7.0 mm`** gap from PSU), and `wiring` (`44 × 20 mm`, rising `60 mm` above plate) clears the drum by `53.49 mm` (preserving the sole declared `5280.0 mm³` `feeder_plate ↔ keepout_wiring` crossing).
   - Added pure-Python `corner_clears_drum` check in `layout.py` (`check-layout` now runs 23 checks with `slack`).
5. **Checker hardening & performance (`analysis.py`, `channels.py`, `layout.py`, `params.py`, `test_invariants.py`, `test_project.py`).**
   - Added `MAST_POST_RADIUS = 7.0` so `masts_to_edge` measures the real outer mast surface (`18.51 mm`), added pure-Python `beam_entry_across` (`5.40 mm`), added continuous sub-degree `bin_room` proof across `0°–90°`, updated `landing` probe lift `12 → 16 mm` to match the increased margin, and bumped `CAD` version to **`0.26.0`** (`uv.lock` synced; `[project] dependencies = ["build123d>=0.15.0"]` unchanged).
   - Added `@cached_property` on `throat` and `cheek_low`, plus an exact `Bnd_OBB` prefilter (expanded by `search / 2`) in `analysis.py:clearance_to_faces` — cutting median solo warm `pytest` from **`9.08 s` to `7.31 s` (`−19.5%`)**.

## What we measured · SBCE trade-off table (`v0.25 → v0.26`, `[C]`)

| Metric | `v0.25` | `v0.26` (`desktop_3lvl / desktop_2lvl`) | Delta / note |
|---|---:|---:|---|
| Envelope `3lvl` (mm) | `600 × 525 × 832.4` | **`565 × 505 × 815.4`** | `−35 × −20 × −17 mm` (`−9.4%` area) |
| Envelope `2lvl` (mm) | `600 × 525 × 683.4` | **`565 × 505 × 678.4`** | `−35 × −20 × −5 mm` |
| `frame_x` / `frame_y` (mm) | `(−245, 355)` / `(−240, 285)` | **`(−240, 325)` / `(−240, 265)`** | Tighter symmetric-`−X`/`−Y` envelope |
| `under_plate` / plate top / loading H `3lvl` | `528 / 534 / 706` | **`511 / 517 / 689`** | `c3_lamp_top = 805 mm` |
| `under_plate` / plate top / loading H `2lvl` | `379 / 385 / 557` | **`374 / 380 / 552`** | `c3_lamp_top = 668 mm` |
| `chute_halves` `3lvl` / `2lvl` (mm) | `185/215.5` · `189/58.5` | **`184/207.5` · `190/58.5`** | `<= 212 mm` guard on `3lvl` lower half |
| `front_height` `3lvl` / `2lvl` (mm) | `50, 50, 50` · `54, 54` | **`42, 42, 42` · `48, 48`** | `wall_height` unchanged (`92/78/78`, `98/85`) |
| `bin_litres` (drop cone) `3lvl` / `2lvl` | `0.68/0.48/0.36` · `0.73/0.39` | **`0.56/0.41/0.32` · `0.65/0.36`** | Honest drop-zone cone |
| `bin_flat_litres` `3lvl` / `2lvl` | `0.62/0.39/0.28` · `0.68/0.31` | **`0.51/0.31/0.23` · `0.59/0.27`** | Level-rim capacity |
| `chute_angle` / `c4_at` / `c4_exit` | `−4°` / `(203, 143.5)` / `−78°` | **`0°` / `(189.5, 129.5)` / `−75°`** | Aligned chute (`15°` off bin axis) |
| `c3_bearing` / `helical_heading` | `176° / 108°` | **`180° / 109°`** | `lip_r = 101.5`, `lip_side = 40.0` |
| Mouth area / size (cm² / mm) | `237.6` (`158 × 150`) | **`277.1` (`169.7 × 163.3`)** | **`+16.6%`**, `mouth_support = 10 mm` |
| `c4_mouth_blocked_pct` | `20.7%` | **`19.1%`** | `−1.6` pp (`<= 25%` limit) |
| `vertical_ball` / `exit_arc_margin` | `Ø120.0` / `16.48 mm` | **`Ø132.41` / `17.36 mm`** | **`+12.4 mm`** vertical drop |
| `1×15` entry min / crosswise / yaw spans | `7.7 / — mm` / `180°/180°` | **`5.43 / 5.40 mm` / `180°/180°`** | `entry_margin_x/y = 23.67 / 36.47` |
| `landing_along_exit_tangent` / `across` | `10.51 / 4.77 mm` | **`12.34 / 4.77 mm`** | **`+1.83 mm`** radial landing |
| `beam_to_cheek_mm` (tangent / across) | `21.94 / 3.50 mm` | **`32.72 / 3.50 mm`** | **`+10.78 mm`** cheek room |
| `bin_room` min / `5×7` L2 / `cheek_slack` | `6.05 / 4.88 mm / 1.60°` | **`6.05 / 4.88 mm / 1.60°`** | Zero dead zones, `43.45 mm` spare |
| `flap_1` length / balls (rest / open) | `94.8 mm` / `Ø72 / Ø93` | **`101.35 mm` / `Ø77.0 / Ø99.55`** | `Ø71.8 / Ø77.0 mm` behind closed `flap_2` |
| `C3 / C4` travel / barrel↔`C3` rim | `272.15° / 258.0°` / `9.79 mm` | **`265.79° / 255.0°` / `7.09 mm`** | Healthy clearance margins |
| Edge buffers: `C3/C4` / helix / masts / `C4_nema17` | `22.0 / 23.7 / 46.0 / 19.7` | **`15.5 / 15.71 / 18.51 / 73.18 mm`** | All `>= 15 mm` (masts incl. `R7` radius) |
| `plate_border` / `mouth↔beam` / `mouth↔post` / `chute↔frame_x` | `51.5 / 121.1 / 127.3 / 48.3` | **`21.0 / 118.65 / 118.65 / 18.0 mm`** | Whole rectangular border kept |
| Corner keepouts → drum (`psu / elec / wire`) | `75.5 / 25.5 / — mm` | **`29.76 / 24.64 / 53.49 mm`** | `7 mm` PSU↔elec, `32 / 5 mm` to `post_2` |
| `PG5` running margin `3lvl / 2lvl` | `3.67× / 4.88×` (`5.0:1`) | **`4.18× / 5.39×`** (`5.18:1`) | `8.37× / 10.77×` holding, `1.30 mm` step |
| Tipping margin & push `3lvl / 2lvl` | `245.0 / 241.6 mm` (`53.7/65.4 N`) | **`232.0 / 229.5 mm` (`51.2/61.4 N`)** | 4-corner foot polygon |
| Modeled mass `3lvl / 2lvl` | `11.92 / 10.62 kg` | **`11.62 / 10.36 kg`** | `88 / 74` solids, `19 / 15` zones |
| Plate halves / quarters (mm) | `283/317 × 525` / `<= 317 × 262.5` | **`278/287 × 505` / `<= 287 × 252.5`** | Hobby `400 × 300 mm` OK in quarters |
| `2020` cuts `3lvl` / `2lvl` (mm) | `4×518/369, 363/214, 4×560, 5×485` | **`4×501/364, 346/209, 4×525, 5×465`** | Whole-mm straight cuts |
| `viewer.html` / GLBs (`3lvl / 2lvl`) | `0.39 MB` / `1.10 / 0.95 MB` | **`387 KB` / `1.10 / 0.95 MB`** | `psu_cuts == 0` |
| Firmware `index_deg` `3lvl` / `2lvl` | `−26.5, −19, −15.25°` / `−26.5, −15.25°` | **`−22.5, −15.0, −11.25°` / `−22.5, −11.25°`** | Index `60°`, `0.3475°` full step `[C]` |

## Deviations, executor quota handoff & G6 findings

- **Astra 6.3 `xhigh` quota handoff:** This first ChatGPT Plus delegate run was launched with `reasoningEffort: xhigh`, which exhausted the Plus usage window right after Astra 6.3 finished all 12 `cad/` edits, rebuilt `cad/out/`, rendered all 7 review sheets, and got warm tests to `~9.04 s` — just before running the final sequential 8 release gates and writing its summary. All code remained intact in the working tree; the orchestrator completed the full diff review, deleted 3 temporary diagnostic `cad/out/snap-*.png` files, ran all 8 gates independently, updated living docs, and published `v0.26.0` without touching ChatGPT quota again.
- **New effort policy (recorded in `AGENTS.md` §4):** Default Astra 6.3 to **`medium`** for routine briefs, **`high`** only for major architectural changes, and never **`xhigh`** unless the owner asks explicitly.
- **Tighter Phase-1 margins worth noting (all passing):** `plate_border` sits at `21.0 mm` (`1.0 mm` slack above `20 mm`), `channels_to_edge` at `15.5 mm` (`0.5 mm` slack), `helix_to_edge` at `15.71 mm` (`0.7 mm` slack), `cheek_angle` slack at `0.1°`, `beam_entry` at `0.43 mm` slack, and `beam_to_cheek_across` at `0.50 mm` slack. `C4_nema17` clears `C3_stator` by `40.0 mm` and `c3_column_1` by `16.5 mm`, while still staying `0.4 mm` from `C4`'s own stator at the stock `141.4 mm` gear radius (Phase-3 bracket watch item).
- **Phase-3 watch item:** `feeder_plate` `mouth_support = 10.0 mm` reaches over the `+Y` chute wall to carry `C4`'s stator; the interior widens immediately beneath the plate with zero upward ledge, which is clean for parts flow and should be verified structurally when adding Phase-3 `C4` fasteners.
- **No Kaizen list returned:** Astra 6.3 stopped on quota before emitting its closing report, so no new executor Kaizen items were queued this milestone.

## What required a human

- Locking sorting scope to **shapes only (`part_ref`)** (colors and families treated as noise).
- Choosing **`Ø430 mm`** over `Ø380 mm` (avoiding `1×15` and `5×7` dead zones).
- Asking to realign the chute to `0°`, giving Astra 6.3 real optimization freedom, and flagging the `xhigh` reasoning effort cost on ChatGPT Plus.

## Verification gates (independent G6 on final `v0.26.0`)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| 1. `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0`, `ok: true` both presets (23 checks + `slack` incl. `corner_clears_drum`, `beam_entry_across`) | Yes |
| 2. `ruff` | `uv --directory cad run ruff check src tests scripts` | `exit=0`, `All checks passed!` (`0` errors) | Yes |
| 3. Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | `72 passed, 3 deselected in 14.29s`, `0` warnings | Yes |
| 4. Warm `pytest` (3× solo) | `uv --directory cad run pytest -q` | **`7.29s / 7.31s / 7.48s`** (median **`7.31s`**, `<= 10.0 s`, `0` warnings) | Yes |
| 5. Full release | `uv --directory cad run pytest -q -m ""` | `75 passed in 18.29s`, `0` warnings | Yes |
| 6. Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | `33 passed, 42 deselected in 14.52s`, `0` warnings | Yes |
| 7. `report` & `inspect` | `report` + `--clashes` (`3lvl` & `2lvl`) | `exit=0`, `unexpected: 0` (sole declared `5280.0 mm³` wiring/plate crossing), `psu_cuts: 0` | Yes |
| 8. Fresh `no-dev` venv | `uv --directory cad run python scripts/check_nodev.py` | `exit=0`, `ok  4 files are the same byte by byte` | Yes |
| Visual review | All 7 PNG sheets + 3 pre-cleanup diagnostic snaps | Clean; aligned `0°` chute, compact frame, `C4_nema17` under `C3`, clear two-row `(-X, +Y)` PSU/elec corner | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## Next steps

1. Owner review of live `v0.26.0` `viewer.html` (aligned `0°` chute, `565 × 505 mm` footprint, `C4_nema17` tucked under `C3`, `(-X, +Y)` two-row PSU/electronics corner, `42 / 48 mm` fronts).
2. Next queued tooling pass (using Astra 6.3 at **`medium`**): `.gitattributes` (`eol=lf`), `helix_to_mouth`, `helix_to_c4`, `check-layout --set`, chute-relative sweep sampling, and `tinysorter-cad search`.
3. Phase-2 gate decision: open structural/kinematic detailing (`< 220 mm` `C3`/`C4` brackets, `PG5` mounting/cooling, `flap_1` hard stop, `6 mm` shelf hubs) when ready.
