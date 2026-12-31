# Devlog 028 · CAD v0.28 optimal `−90°` radial `C4`, throat-centered discharge & crosswise flare drop

Date: 2026-12-31. Phase: CAD (Phase 1 Schematic).
Orchestrator: Orchestrator (Neon). Executor: Astra 6.3 (`gpt-6.3-astra`, Brief 1 at `reasoningEffort: medium` — completed end-to-end in `~13 min` with all 8 gates green).

**Summary.** **`v0.28.0`** moves **`C4`** to its unconstrained optimal radial-alignment pose relative to the chute: **`(231.0, 129.5) @ −90.0°`**, within **`0.16 mm`** of the throat midpoint in `X` and `7 mm` beyond `hinge_1 = 224 mm`. Eliminating `v0.27`'s `15°` exit skew cuts a `1×15` beam's lateral entry footprint from **`38.6 mm` to `8.0 mm`**, raises `exit_arc_margin` from **`17.36 → 29.17 mm` (`+68%`)**, lifts `1×15` throat entry margin from **`5.43 → 13.40 mm` (`2.5×`)**, improves Bin-1 radial landing from **`12.34 → 14.64 mm`**, and opens `beam_to_cheek_mm` from **`32.72 → 43.51 mm`**, at the cost of **`+41 × +7 mm`** in footprint (**`606 × 512 mm`**, `+0 mm` height `815.4 / 678.4 mm`, four corners still `<= 328 × 256 mm` for `400 × 300 mm` hobby laser beds). Re-optimizing `C3` (`178°`), `mini_helical` (`102°`), and `C4_nema17` (`+253°`) keeps **`C3 / C4` travel at `260.79° / 268.0°`**. A new honest crosswise `1×15` drop path (`params.py:beam_across_entry` + `zones.py:beam_drop(90)`) enters beside `C4`'s rotor at `y = −35.67 mm`, slides down the `48.2°` `−Y` flare, centers at `y = 0`, and passes strict OCCT sweep verification (`3.07 mm` tightest entry clearance). All 8 independent G6 gates pass with `0` warnings (`8.28 s` warm solo median), `unexpected: 0` clashes, and byte-exact `no-dev` parity.

## What we did

1. **Optimal `−90°` radial `C4` pose (`params.py`, `layout.py`, `test_project.py`).**
   - Moved `c4_at` from `(189.5, 129.5)` to **`(231.0, 129.5)`** and `c4_exit` from `−75.0°` to **`−90.0°`** (`0°` skew straight along `−X`), centering discharge within `0.16 mm` of the throat midpoint (`[157.7, 304.0]`).
   - Kept **`mouth_support = 10.0 mm`** (`C4` stator support over `+Y` with zero upward ledge), preserving `21.4%` blockage (`<= 25%`), `Ø125.66 mm` straight-down ball drop (`>= 115 mm`), `180° / 180°` yaw spans, `29.17 mm` exit-arc margin, `13.40 mm` throat margin, `14.64 mm` radial landing, and `43.51 mm` cheek clearance.
   - Tightened 5 `layout.py` limits to lock in the gains: `exit_arc_margin >= 25 mm`, `vertical_ball >= 115 mm`, `beam_entry >= 11 mm`, `beam_landing_along >= 13.5 mm`, and `beam_to_cheek >= 40 mm`.
2. **Re-optimized top deck & minimal frame growth (`params.py`, `layout.py`, `test_invariants.py`, `test_project.py`).**
   - Set `c3_bearing = 178.0°`, `helical_heading = 102.0°` (retaining `lip_r = 101.5`, `lip_side = 40.0`, **`7.09 mm`** barrel↔`C3` rim clearance, **`20.27 mm`** helix-to-edge margin), and `MOTOR_SPOTS["C4"] = (141.4, 253.0, 253.0)` (`40.0 mm` below `C3_stator`, **`16.5 mm`** from `c3_column_1`, `83.34 mm` from mouth, `74.94 mm` from plate edge). Existing camera masts stay unchanged (`25.51 mm` surface margin).
   - Grew only **`frame_x = (−240, 366)`** (`+41 mm`) and **`frame_y = (−240, 272)`** (`+7 mm`) → **`606 × 512 mm`** (`566 / 472 mm` whole-mm beams, `62.0 mm` plate border, `59.0 mm` chute-to-frame clearance), preserving `+0 mm` height (`under_plate = 511 / 374 mm`, `815.4 / 678.4 mm` overall), `4` corner posts, `electronics_to_helix = 60.14 mm`, `psu_to_drum = 57.81 mm`, and `wiring_to_drum = 60.83 mm`.
   - Note for `feeder_plate` laser beds: halves measure `278 / 328 × 512 mm` (`512 mm` exceeds `500 mm` cap without rotation), while four hobby quarters measure **`<= 328 × 256 mm`** (`<= 400 × 300 mm`).
3. **Honest crosswise `1×15` flare drop (`params.py`, `zones.py`, `layout.py`, `test_project.py`).**
   - Replaced the obsolete `aside = cx + sqrt(...)` formula (which assumed `C4` sat on the `−X` side of the mouth) with **`beam_across_entry`**: enters inside `C4`'s open exit notch at **`y = −35.67 mm`** (`3.07 mm` tightest clearance to `feeder_plate`/`C4_rotor`/`C4_stator`), slides down the `48.2°` `−Y` flare, centers at `y = 0` by the far throat edge, and passes full OCCT sweep verification into Bin 1 (`landing_across = 4.77 mm`, `beam_to_cheek_across = 3.50 mm`).
   - Updated `test_slack_is_negative_where_a_check_fails` for the new pose (`c4_exit = −120°`, `chute_angle = 35°`, `c4_at = (231, 120)`, `mouth_support = 55`).
4. **Speed-preserving optimizations (`layout.py`, `test_project.py`, `cad/pyproject.toml`, `cad/uv.lock`, `cad/README.md`).**
   - Added bounding-rectangle pruning to `_vertical_ball`, zero-angle fast path to `in_chute`, batched cheek rays + single-built column probe in `test_level_1_drops_into_bin_1_alone` (zero checks relaxed or dropped).
   - Bumped `cad/pyproject.toml` to **`0.28.0`** (`uv.lock` synced; `[project] dependencies = ["build123d>=0.15.0"]` unchanged) and updated `cad/README.md` (`[C]`).

## What we measured · SBCE trade-off table (`v0.27 → v0.28`, `[C]`)

| Metric | `v0.27` | `v0.28` (`desktop_3lvl / desktop_2lvl`) | Delta / note |
|---|---:|---:|---|
| Frame (`X × Y`, mm) | `565 × 505` | **`606 × 512`** | `+41 × +7 mm` (`+8.7%` area) |
| Overall height `3lvl / 2lvl` (mm) | `815.4 / 678.4` | **`815.4 / 678.4`** | `+0 mm` (`under_plate = 511 / 374`) |
| `C4` pose (`x, y @ exit`) | `(189.5, 129.5) @ −75°` | **`(231.0, 129.5) @ −90°`** | `0.16 mm` from throat midpoint |
| `1×15` exit skew / lateral footprint | `15°` (`38.6 mm`) | **`0°` (`8.0 mm`)** | **`4.8×` narrower** entry |
| `exit_arc_margin` (mm) | `17.36` | **`29.17`** | **`+68%`** (`>= 25` limit) |
| `beam_1x15` throat / X / Y entry (mm) | `5.43 / 23.67 / 36.47` | **`13.40 / 13.40 / 56.00`** | **`2.5×`** throat margin |
| `landing_along_exit_tangent` / `cheek` | `12.34 / 32.72 mm` | **`14.64 / 43.51 mm`** | **`+2.30 / +10.79 mm`** |
| `entry_margin_across` (`−Y` flare) | `5.40 mm` (old side) | **`3.07 mm`** (`y = −35.67`) | Tightest new check (`>= 3.0`) |
| `c4_mouth_blocked_pct` / `vertical_ball` | `19.1% / Ø132.41 mm` | **`21.4% / Ø125.66 mm`** | Still `~2×` the `Ø64` chute |
| `flat_yaw` (`1×15` / `5×11`) | `180° / 180°` | **`180° / 180°`** | Unchanged |
| `C3 / C4` travel / barrel↔`C3` rim | `265.79° / 255.0°` / `7.09` | **`260.79° / 268.0°` / `7.09 mm`** | `+13°` `C4` travel, `C3 >= 260°` |
| `C4_nema17` bearing / to `c3_col` / edge | `+240° / 16.5 / 73.2 mm` | **`+253° / 16.5 / 74.94 mm`** | `40.0 mm` below `C3_stator` |
| `electronics → helix` / `psu → drum` | `41.1 / 53.24 mm` | **`60.14 / 57.81 mm`** | More breathing room |
| `plate_border` / `chute → frame_x` | `21.0 / 18.0 mm` | **`62.0 / 59.0 mm`** | Opens `(+X, −Y)` corner trim option |
| `2020` cuts (`beams`, mm) | `4×525, 5×465` | **`4×566, 5×472`** | `posts = 501 / 364`, `shaft = 346 / 209` |
| Plate halves / quarters (mm) | `278/287 × 505 / <= 287×252.5` | **`278/328 × 512 / <= 328×256`** | Hobby `400 × 300 mm` OK in quarters |
| Tipping margin & push `3lvl / 2lvl` | `232.0 / 229.5 mm` (`51.2/61.4 N`) | **`236.5 / 233.8 mm` (`53.1/63.7 N`)** | Improved stability |
| Modeled mass `3lvl / 2lvl` (kg) | `11.64 / 10.36` | **`11.83 / 10.55`** | `88 / 74` solids, `19 / 15` zones |
| `viewer.html` / GLBs (`3lvl / 2lvl`) | `389 KB` / `1.10 / 0.96 MB` | **`389 KB` / `1.10 / 0.96 MB`** | Clean 7 PNG sheets |

## Executor efficiency & catches (`Astra 6.3 · medium`)

- **Second consecutive clean `medium` run:** completed all 8 `cad/` edits, build, 7 renders, visual checks, and all 8 release gates in **`~13 min`** with zero quota hit.
- **Warm-test budget preserved cleanly:** after initial edits nudged warm runs near `10 s`, Astra batched cheek rays, cached the column probe, and added exact bounding-rectangle pruning to `_vertical_ball` rather than weakening any check (`8.28 s` independent G6 median).
- **Tightest spots to watch:** `entry_margin_across = 3.07 mm` (`0.07 mm` slack above `3.0 mm`), `channels_to_edge = 15.0 mm` (`0.0 mm` slack), `c3_travel_min` (`0.79°` slack above `260°`), and `c4_travel_max` (`2.0°` slack below `270°`). Note that `detail_feeder.png` now reveals a large empty `(+X, −Y)` corner — ideal candidate for a non-cuboid `v0.29` frame trim (recessing the `(+X, −Y)` post and chamfering the plate at `0 €` extra cost).
- **No Kaizen suggestions emitted:** Astra 6.3 did not list additional tooling proposals this run.

## What required a human

- Sketching the unconstrained optimal `C4` pose relative to the chute (`−90°` radial discharge centered over the throat) and approving the `+41 mm` `X` test to measure the real gain.
- Raising the follow-up idea of breaking out of a rectangular cuboid frame to reclaim dead footprint corners (`v0.29` candidate).

## Verification gates (independent G6 on final `v0.28.0`)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| 1. `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0`, `ok: true` both presets (**25 checks** + `slack`, 5 limits tightened) | Yes |
| 2. `ruff` | `uv --directory cad run ruff check src tests scripts` | `exit=0`, `All checks passed!` (`0` errors) | Yes |
| 3. Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | `72 passed, 3 deselected in 19.72s`, `0` warnings | Yes |
| 4. Warm `pytest` (3× solo) | `uv --directory cad run pytest -q` | **`8.28s / 8.28s / 8.12s`** (median **`8.28s`**, `<= 10.0 s`, `0` warnings) | Yes |
| 5. Full release | `uv --directory cad run pytest -q -m ""` | `75 passed in 24.92s`, `0` warnings | Yes |
| 6. Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | `33 passed, 42 deselected in 14.04s`, `0` warnings | Yes |
| 7. `report` & `inspect` | `report` + `--clashes` (`3lvl` & `2lvl`) | `exit=0`, `unexpected: 0` (sole declared `2304.0 mm³` `24×16×6` grommet crossing), `psu_cuts: 0` | Yes |
| 8. Fresh `no-dev` venv | `uv --directory cad run python scripts/check_nodev.py` | `exit=0`, `ok  4 files are the same byte by byte` | Yes |
| Visual review | All 7 PNG sheets (`hero`, `overview`, `detail_chute`, `detail_feeder`) | Clean; pure `−90°` radial `C4` centered on throat, generous `(+X, −Y)` empty corner, zero clipped labels | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## Next steps

1. Owner review of live `v0.28.0` `viewer.html` (radial `−90°` `C4` centered on throat, `0°` skew `1×15` beam drop, crosswise `−Y` flare path, `606 × 512 mm` frame).
2. Candidate **`v0.29` non-cuboid footprint trim**: pull the `(+X, −Y)` corner post inward along the open `+X` side (zero extra posts, straight `90°` cuts), contour/chamfer `feeder_plate`'s dead `(+X, −Y)` corner, and evaluate pulling the base frame depth back to `~480 mm` with a small upper-plate overhang under `C3`/`C4`.
3. Next queued tooling pass (`medium`): `.gitattributes` (`eol=lf`), `helix_to_mouth`, `helix_to_c4`, `check-layout --set`, chute-relative sweep sampling, and `tinysorter-cad search`.
