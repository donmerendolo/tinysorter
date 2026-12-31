# Devlog 027 · CAD v0.27 wider `84/60 mm` lower chute, top-deck electronics, `-X` side PSU & upper homing sensor

Date: 2026-12-31. Phase: CAD (Phase 1 Schematic).
Orchestrator: Orchestrator (Neon). Executor: Astra 6.3 (`gpt-6.3-astra`, Brief 1 at `reasoningEffort: medium` — completed end-to-end in `~14 min` with all 8 gates green and zero quota hit).

**Summary.** **`v0.27.0`** removes the remaining lower-frame wiring and updates legacy `Ø380 mm` chute widths for the **`Ø430 mm`** drum at **`+0 mm` footprint and `+0 mm` height** (`565 × 505 × 815.4 / 678.4 mm`, `under_plate = 511 / 374 mm`). Four owner-requested improvements landed cleanly: (1) widening **`chute_middle` `70 → 84 mm`** and **`chute_lower` `50 → 60 mm`** (`+20%` each, keeping `>= 6.22 mm / 1.70°` at the lip and `>= 4.00 mm / 1.15°` `15 mm` inward into the converging bin wedge), catching a premature `L2 → L3` funnel pinch in `params.py:widths`; (2) relocating **`keepout_electronics`** up onto the empty front-left **`(−X, −Y)`** top deck (`120 × 210 × 58 mm`, `1.46 L`, `>= 41.1 mm` clear of the complete helix and cradle; closed lid required in Phase 3) and shrinking **`keepout_wiring`** to a compact **`24 × 16 mm`** low-voltage grommet directly beneath it (`2304.0 mm³` declared crossing vs `5280.0 mm³`, `60.83 mm` off drum); (3) mounting the unmodified **`keepout_psu`** (`35 × 67 × 197 mm`, `psu_cuts == 0`) upright on the rear-left **`−X`** side wall (`z = 30–227 mm`, `5.0 mm` off `post_2`, **`53.24 mm`** off drum vs `29.76 mm` in `v0.26`); and (4) moving **`index_sensor`** and its homing flag up onto **`upper_mount` / `top_journal`** (inside `r <= 36 mm`, `8.44 mm` clear of `bin_L1_1`, `53.0 mm` above `shelf`, preserving **`60°`** index pulse) so the lower half is **100% passive with zero wiring**. All 8 independent G6 gates pass with `0` warnings (median solo warm `pytest` **`7.61 s`**), `unexpected: 0` clashes, and byte-exact `no-dev` parity.

## What we did

1. **Widened lower chute for `Ø430 mm` (`params.py`, `layout.py`, `render.py`, `test_project.py`).**
   - Set **`chute_middle = 84.0 mm`** (`12 × 30°` bins: `7.37 mm / 1.99°` per side at `lip_x`, `4.37 mm / 1.25°` `15 mm` inward from nominal outer front wall) and **`chute_lower = 60.0 mm`** (`16 × 22.5°` bins: `6.22 mm / 1.70°` at `lip_x`, `4.00 mm / 1.15°` `15 mm` inward). `desktop_2lvl` uses the `60 mm` outlet at Level 2.
   - **Pre-commit catch by Astra 6.3:** the original `L2 → L3` transition started at `hinge(2)[1] - TONGUE - 1`, pinching the widened `84 mm` Level-2 lip prematurely. Moving it down to **`lip(2)[1] - lip_edge - 1.5`** preserves the full `84 mm` opening and `48.2°` (`1.12` rise/run) slope, keeping `chute_halves` at **`184.0 / 207.5 mm`** (`3lvl`, `Y` width `76.0 → 90.0 mm`) and **`190.0 / 58.5 mm`** (`2lvl`, `Y` width `56.0 → 66.0 mm`).
   - Added pure-Python `delivery()` (`lower_bin_delivery` in `check-layout` + 8 `slack` keys: `>= 6.0 mm / 1.6°` lip, `>= 3.5 mm / 1.0°` inward), verified against CAD bin-floor inner-wall lines in `test_project.py`, plus negative guardrails (`chute_middle = 90`, `chute_lower = 64`) in `test_slack_is_negative_where_a_check_fails`.
2. **Top-deck `keepout_electronics` & compact `24 × 16 mm` grommet (`params.py`, `inspect.py`, `test_invariants.py`, `test_project.py`).**
   - Moved `keepout_electronics` to **`(−X, −Y)`** atop `feeder_plate` (`x = −239..−119`, `y = −235..−25`, `z = plate_top..plate_top + 58`; `120 × 210 × 58 mm`, **`1.46 L`** vs `1.42 L` in `v0.26`), with `>= 41.1 mm` horizontal separation from the full 7-solid helix and cradle, `1.0 mm` from plate edge, and verified clear of both camera sight cones.
   - Shrank `keepout_wiring` from the old `44 × 20 mm` USB-A shaft (`5280.0 mm³` crossing) to a **`24 × 16 mm`** low-voltage pass-through grommet directly beneath the electronics enclosure (`z = under_plate − 20 .. feeder_plate_top`, **`2304.0 mm³`** sole declared crossing in `inspect.py:DECLARED`, **`60.83 mm`** off the swept drum).
   - Scoped the `18 mm` / `10 mm` radial drum-exclusion cylinders in `test_invariants.py:test_keepouts_stay_free` strictly below `feeder_plate` (`z in [0, under_plate]`) and added explicit top-deck electronics checks (`>= 80 mm` above the spinning drum, sitting flush on `feeder_plate`, below both camera sight cones, `>= 40 mm` off `roller_cradle` and `barrel_sweep`).
3. **Upright rear-left `−X` side PSU (`params.py`, `layout.py`, `test_project.py`).**
   - Moved unmodified certified external **`keepout_psu`** (`35 × 67 × 197 mm` incl. `2 × 15 mm` plugs, `psu_cuts == 0`) upright onto the `−X` frame wall in rear-left **`(−X, +Y)`** (`x = −240..−205`, `y = 173..240`, `z = 30..227 mm`), **`5.0 mm`** off `post_2` and **`53.24 mm`** off the swept drum (`+23.48 mm` vs `v0.26`'s `29.76 mm`). AC exits at desk level (`z ~ 30 mm`); only one thin `24 V` DC lead climbs the `−X` post.
   - Added pure-Python `electronics_on_deck` checks (`electronics_to_plate_edge`, `electronics_to_helix >= 40 mm`) in `check-layout` (now **25 checks** with `slack`) and verified them against CAD.
4. **Upper homing sensor & passive lower mount (`drum.py`, `frame.py`, `test_project.py`).**
   - Removed the homing flag from `bottom_journal` and added a radial arm + upright finger on square-keyed **`top_journal`** (`FLAG_R = 29.5 mm`, `FLAG_WIDE = 8.0 mm`, preserving **`FLAG_AT = −60.0°`** so firmware stays unchanged).
   - Replaced the bottom optical switch with a downward-facing optical fork hanging from **`upper_mount`** (`5 mm` slot, inside `r <= NECK = 36 mm`, **`8.44 mm`** clear of `bin_L1_1`, **`53.0 mm`** above `shelf`) and shrank `LOWER_MOUNT` symmetrically from `(−28, 50, 28)` to **`(−28, 28, 28)`** — leaving the lower half of the machine **100% passive with zero wiring**.
   - Updated `test_zero_rotating_wires_and_continuous_360` to verify `index_sensor` sits above `level_z(1) + 5 mm`, inside `NECK`, touching `upper_mount`, `>= 6 mm` from `bin_45`, and triggered once per revolution at `60°` by `top_journal`.
5. **Renders, docs inside `cad/` & release bump (`render.py`, `cad/README.md`, `cad/pyproject.toml`, `cad/uv.lock`).**
   - Refreshed `overview` / `detail_chute` / `detail_feeder` callouts and captions (incl. lower chute widths, top-deck electronics + `24 × 16 mm` grommet, upright `−X` PSU), documented the Phase-3 closed-lid requirement beside `mini_helical` in `cad/README.md`, and bumped `cad/pyproject.toml` to **`0.27.0`** (`uv.lock` synced; `[project] dependencies = ["build123d>=0.15.0"]` unchanged).

## What we measured · SBCE trade-off table (`v0.26 → v0.27`, `[C]`)

| Metric | `v0.26` | `v0.27` (`desktop_3lvl / desktop_2lvl`) | Delta / note |
|---|---:|---:|---|
| Envelope `3lvl / 2lvl` (mm) | `565×505×815.4 / 678.4` | **`565×505×815.4 / 678.4`** | `+0 mm` footprint & height |
| `under_plate` / plate top / loading H | `511/517/689 · 374/380/552` | **`511/517/689 · 374/380/552`** | Unchanged |
| `chute_middle` / `chute_lower` (mm) | `70 / 50` | **`84 / 60`** | **`+20% / +20%`** for `Ø430 mm` drum |
| `L2` (12-bin) delivery slack (`lip` / `−15 mm`) | `14.4 / 11.4 mm` (`3.93° / 3.29°`) | **`7.37 / 4.37 mm` (`1.99° / 1.25°`)** | `>= 6.0 mm / 1.6°` & `>= 3.5 mm / 1.0°` |
| `L3` (16-bin) delivery slack (`lip` / `−15 mm`) | `11.2 / 9.0 mm` (`3.09° / 2.62°`) | **`6.22 / 4.00 mm` (`1.70° / 1.15°`)** | Same on `2lvl` Level 2 |
| `chute_halves` `3lvl` (mm) | `184.0 / [106.5×76.0×207.5]` | **`184.0 / [106.5×90.0×207.5]`** | `<= 212 mm` guard kept |
| `chute_halves` `2lvl` (mm) | `190.0 / [77.2×56.0×58.5]` | **`190.0 / [77.2×66.0×58.5]`** | `<= 220 mm` bed limit |
| `keepout_electronics` | `120×45×263` (`1.42 L`, under `+Y`) | **`120×210×58` (`1.46 L`, top `−X,−Y`)** | `41.1 mm` clear of helix + cradle |
| `keepout_wiring` grommet | `44×20 mm` (`5280 mm³` crossing) | **`24×16 mm` (`2304 mm³` crossing)** | Low-voltage only, flush under box |
| `keepout_psu` → drum (`psu_cuts == 0`) | `29.76 mm` (inner `−X,+Y`) | **`53.24 mm` (upright `−X` wall)** | **`+23.48 mm`**, `5.0 mm` off `post_2` |
| `keepout_wiring` → drum | `53.49 mm` | **`60.83 mm`** | **`+7.34 mm`** |
| Homing sensor & `LOWER_MOUNT` | `lower_mount` `(−28, 50, 28)` | **`upper_mount`, `(−28, 28, 28)`** | `8.44 mm` to `bin_L1_1`, `53.0 mm` to `shelf` |
| Lower-half wiring | PSU + electronics + homing + servos | **1–2 chute servo leads only** | Plus 1 thin `24 V` cord on `−X` post |
| Modeled mass `3lvl / 2lvl` (kg) | `11.62 / 10.36` | **`11.64 / 10.36`** | `88 / 74` solids, `19 / 15` zones |
| Tipping margin & push `3lvl / 2lvl` | `232.0 / 229.5 mm` (`51.2/61.4 N`) | **`232.0 / 229.5 mm` (`51.2/61.4 N`)** | Identical (keepouts excluded) |
| `PG5` running margin `3lvl / 2lvl` | `4.18× / 5.39×` (`5.18:1`) | **`4.18× / 5.39×`** (`5.18:1`) | Index **`60°`**, `0.3475°` full step |
| `viewer.html` / GLBs (`3lvl / 2lvl`) | `387 KB` / `1.10 / 0.95 MB` | **`389 KB` / `1.10 / 0.96 MB`** | Clean 7 PNG sheets |

## Executor efficiency & catches (`Astra 6.3 · medium`)

- **First clean `medium` run:** Unlike `v0.26` (`xhigh` quota hit), Astra 6.3 at **`reasoningEffort: medium`** finished all 11 `cad/` edits, build, 7 renders, visual inspection, cleanup, and all 8 gates in **`~14 min`** with zero quota exhaustion.
- **Real geometry catch:** Caught that leaving the `L2 → L3` transition at `hinge(2)[1] - TONGUE - 1` pinched the widened `84 mm` Level-2 lip prematurely, and lowered it cleanly to `lip(2)[1] - lip_edge - 1.5` preserving `48.2°` slope.
- **Phase-3 watch items:** Top-deck `keepout_electronics` sits `1.0 mm` inside the `feeder_plate` rim (`(−X, −Y)` corner) and requires a **closed lid** against pieces spilled while loading `mini_helical`. `24 × 16 mm` grommet passes under the box (keep `post`/`top_beam` clearance and strain relief in Phase 3).
- **No Kaizen suggestions emitted:** Astra 6.3's closing report listed no new tooling suggestions this brief.

## What required a human

- Spotting that `70 / 50 mm` lower chute widths were un-updated relics from `Ø380 mm` on the `detail_chute` screenshot (`+20%` width gain at `+0 mm` height/footprint).
- Proposing moving electronics and the homing sensor onto the top deck while keeping the PSU upright on the `−X` side wall so the lower half stays nearly wire-free.

## Verification gates (independent G6 on final `v0.27.0`)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| 1. `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0`, `ok: true` both presets (**25 checks** + `slack` incl. `lower_bin_delivery`, `electronics_on_deck`) | Yes |
| 2. `ruff` | `uv --directory cad run ruff check src tests scripts` | `exit=0`, `All checks passed!` (`0` errors) | Yes |
| 3. Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | `72 passed, 3 deselected in 14.68s`, `0` warnings | Yes |
| 4. Warm `pytest` (3× solo) | `uv --directory cad run pytest -q` | **`7.61s / 7.62s / 7.30s`** (median **`7.61s`**, `<= 10.0 s`, `0` warnings) | Yes |
| 5. Full release | `uv --directory cad run pytest -q -m ""` | `75 passed in 16.69s`, `0` warnings | Yes |
| 6. Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | `33 passed, 42 deselected in 11.91s`, `0` warnings | Yes |
| 7. `report` & `inspect` | `report` + `--clashes` (`3lvl` & `2lvl`) | `exit=0`, `unexpected: 0` (sole declared `2304.0 mm³` `24×16×6` grommet crossing), `psu_cuts: 0` | Yes |
| 8. Fresh `no-dev` venv | `uv --directory cad run python scripts/check_nodev.py` | `exit=0`, `ok  4 files are the same byte by byte` | Yes |
| Visual review | All 7 PNG sheets (`hero`, `overview`, `detail_chute`, `detail_feeder`) | Clean; widened `84/60 mm` chute, top-deck electronics + grommet, upright `−X` PSU, zero clipped labels | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## Next steps

1. Owner review of live `v0.27.0` `viewer.html` (widened `84 / 60 mm` lower chute, front-left top-deck electronics box + `24 × 16 mm` grommet, upright rear-left `−X` PSU, upper optical homing sensor).
2. Next queued tooling pass on Astra 6.3 (`medium`): `.gitattributes` (`eol=lf`), `helix_to_mouth`, `helix_to_c4`, `check-layout --set`, chute-relative sweep sampling, and `tinysorter-cad search`.
3. Phase-2 gate decision: structural/kinematic detailing (`< 220 mm` `C3`/`C4` brackets, `PG5` mounting/cooling, `flap_1` hard stop, `6 mm` shelf hubs, upper `index_sensor` bracket, closed-lid electronics box) when ready.
