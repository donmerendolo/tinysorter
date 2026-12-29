# Devlog 025 · CAD v0.25 radial `+Y` `C4`, asymmetric `600×525 mm` frame, raised `50/54 mm` fronts & drop-cone payload

Date: 2026-12-29. Phase: CAD (Phase 1 Schematic).
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 (Brief 1).

**Summary.** **`v0.25.0`** resolves two subtle flaws flagged during owner review of `v0.24`: (1) `C4` previously sat behind the mouth (`−20°`), ejecting `1×15` beams **sideways** across Bin 1 (`4.76 mm` landing, `~1.4 mm` to cheeks); moving `C4` to the **`+Y` side (`−78°`, `chute_angle = −4°`)** turns CW-ejected beams **nose-first radially** (`10.51 mm` landing, **`21.94 mm`** cheek clearance, `20.7%` blockage, `258°` `C4` travel). (2) Replacing scalar `frame_half` with asymmetric **`frame_y = (−240, 285)`** (`600 × 525 mm` total) relocates `PSU`, electronics, and wiring onto the elongated `+Y` wall (`245.0 / 241.6 mm` tipping). Raising `front_height` to **`50 / 50 / 50 mm`** (`3lvl`) and **`54 / 54 mm`** (`2lvl`) reclaims dead bin air inside the `220 mm` `chute_lower` limit (`215.5 mm`), while `bins.py:payload()` switches to an honest 3D drop-zone cone (`0.68 / 0.48 / 0.36 L` & `0.73 / 0.39 L`) reported alongside `bin_flat_litres`. Kaizen `#2` (`beam_to_cheek_mm`) lands in pure-Python `check-layout`. All 8 independent G6 gates pass with `0` warnings (warm solo `pytest` median **`9.08 s`**), `unexpected: 0` clashes, and byte-exact `no-dev` parity.

## What we did

1. **Asymmetric `frame_y` & `+Y` electronics bay (`params.py`, `frame.py`, `layout.py`, `zones.py`, `analysis.py`, `render.py`, `test_invariants.py`, `test_project.py`).**
   - Replaced scalar `frame_half` and `@property def frame_y` with 2-tuple `frame_y: tuple[float, float] = (-240.0, 285.0)` alongside `frame_x = (-245.0, 355.0)` (`600 × 525 mm`, `−40 mm` shorter in `X`, `+45 mm` deeper in `+Y`). Drum-to-beam clearances are `10 mm` (`−X`), `5 mm` (`−Y`), and `50 mm` (`+Y`).
   - Moved `keepout_psu`, `keepout_electronics`, and `keepout_wiring` to the `+Y` wall (`75.5 / 25.5 mm` off the drum, `psu_cuts == 0`, sole declared `5280.0 mm³` `feeder_plate ↔ keepout_wiring` crossing preserved at `(-100, 250)`), keeping `keepout_bin_pullout` and `keepout_servos` on `−Y`.
   - Updated `analysis.py:plate_parts(..., rows=2)` to split `Y` at `(y0 + y1) / 2` so all four hobby laser-cut plate quadrants stay `<= 317 × 262.5 mm` (`<= 400 × 300 mm`).
2. **Radial `+Y` `C4` (`params.py`, `channels.py`, `chute.py`, `layout.py`, `test_project.py`).**
   - Moved `C4` to `(203.0, 143.5)` at `c4_exit = -78.0°`, `chute_angle = -4.0°`, `c3_bearing = 176.0°`, and `helical_heading = 108.0°` (clearing the chute mouth by `8.2 mm`, whereas `120°` hung the cradle over the hole).
   - Repositioned `C4_nema17` to `+131°` on the stock `141.4 mm` radius (`19.67 mm` from `+Y` edge, `152.02 mm` from mouth); shifted one `C3` column to real V2 dovetail `GROOVES[5]`.
   - Updated `test_untouched_v2_channels_c3_c4_and_travel` to assert the real reason stock `−46.6°` fails on `v0.25` (`1.4 cm²` mouth overlap; clear of `C3` by `47 mm`, helix by `27 mm`, and plate edge).
   - Raised `hood_low` in `chute.py` so flat radial `1×15` beams clear the visor by `1.5 mm`; fixed `cheek_low` bend phase (`3.71 → 4.0 mm` at `19°`, added to `test_drum_rotates_cleanly`); lowered L1 funnel start `1 mm` to remove a `0.09 mm` sliver edge; fixed two positive-`chute_angle` assumptions in `layout.py`.
3. **Raised `front_height` & honest drop-zone cone `payload()` (`params.py`, `bins.py`, `analysis.py`, `test_project.py`).**
   - Set `HEIGHTS` `front_height` to **`(50, 50, 50) mm`** (`desktop_3lvl`) and **`(54, 54) mm`** (`desktop_2lvl`), keeping `chute_halves` at **`185.0 / 215.5 mm <= 220 mm`**.
   - Replaced `bins.py:payload()` with a 3D `Cone` at `repose_deg = 25°` centered halfway between inner back wall and `low_from` (`middle = 109–119 mm`), capped at `front_height - 4 mm` and `wall_height - 8 mm`, and added `flat_litres()` exposed in `report` as `bin_flat_litres`.
4. **Accepted Kaizen `#2` & `v0.25.0` outputs (`layout.py`, `params.py`, `pyproject.toml`, `uv.lock`, `cad/README.md`).**
   - Added pure-Python `beam_to_cheek()` (`beam_to_cheek_mm` & `beam_to_cheek_across_mm` + slacks) in `layout.py` / `check-layout`, verified against exact OCCT cheek planes in `test_layout_checker_matches_cad`. Moved `LOW_FRONT`, `HOOD_OUT`, `LEAN_IN`, `cheek_low`, and `cheek_face` into `params.py`.
   - Bumped `cad/pyproject.toml` to **`0.25.0`** (`uv.lock` synced; `[project] dependencies = ["build123d>=0.15.0"]` unchanged), rebuilt `cad/out/` (`viewer.html` stamped `v0.25.0`, 7 PNG sheets refreshed), copied `docs/images/tinysorter-v025.png`, and updated `cad/README.md`.

## What we measured · SBCE trade-off table (`v0.24 → v0.25`, `[C]`)

| Metric | `v0.24` (`a14013e`) | `v0.25` (`desktop_3lvl / desktop_2lvl`) | Delta / note |
|---|---:|---:|---|
| Envelope `3lvl` (mm) | `620 × 480 × 785.4` | **`600 × 525 × 832.4`** | `−20 × +45 × +47 mm` |
| Envelope `2lvl` (mm) | `620 × 480 × 667.4` | **`600 × 525 × 683.4`** | `−20 × +45 × +16 mm` |
| `frame_x` / `frame_y` (mm) | `(−285, 335)` / `±240` | **`(−245, 355)` / `(−240, 285)`** | `+Y` bay (`75.5 / 25.5 mm` off drum) |
| `under_plate` / plate top / loading H `3lvl` | `481 / 487 / 659` | **`528 / 534 / 706`** | `c3_lamp_top = 822 mm` |
| `under_plate` / plate top / loading H `2lvl` | `363 / 369 / 541` | **`379 / 385 / 557`** | `c3_lamp_top = 673 mm` |
| `chute_halves` `3lvl` / `2lvl` (mm) | `169/199.5` · `174/58.5` | **`185/215.5` · `189/58.5`** | `<= 220 mm` bed limit |
| `front_height` `3lvl` / `2lvl` (mm) | `34, 34, 35` · `39, 53` | **`50, 50, 50` · `54, 54`** | `wall_height` unchanged (`92/78/78`, `98/85`) |
| `bin_litres` (drop cone) `3lvl` / `2lvl` | `0.45/0.34/0.27` · `0.52/0.39`* | **`0.68/0.48/0.36` · `0.73/0.39`** | `*recomputed at v0.24 fronts` |
| `bin_flat_litres` `3lvl` / `2lvl` | `0.39/0.24/0.18` · `0.46/0.30`* | **`0.62/0.39/0.28` · `0.68/0.31`** | `+59–63%` flat fill on `3lvl` |
| `chute_angle` / `c4_at` / `c4_exit` | `+5°` / `(87.2, 47.6)` / `−20°` | **`−4°` / `(203, 143.5)` / `−78°`** | Radial `+Y` `C4` (`12°` off midline) |
| `c3_bearing` / `helical_heading` | `230°` / `180°` | **`176°` / `108°`** | Helix `8.2 mm` clear of mouth |
| `c4_mouth_blocked_pct` | `22.8%` | **`20.7%`** | `−2.1` pp (`<= 25%` limit) |
| `vertical_ball` / `exit_arc_margin` | `Ø121.3` / `22.75 mm` | **`Ø120.0` / `16.48 mm`** | `>= 110 / 10 mm` limits |
| `1×15` entry min / yaw spans | `12.6 mm` / `180°/180°` | **`7.7 mm` / `180°/180°`** | `entry_margin_x/y = 10.99 / 36.98` |
| `landing_along_exit_tangent` / `across` | `4.76 / 4.77 mm` | **`10.51 / 4.77 mm`** | **`+5.75 mm`** radial landing |
| `beam_to_cheek_mm` (tangent / across) | `~1.4 / 3.5 mm`* | **`21.94 / 3.50 mm`** | `*recomputed; Kaizen #2 shipped` |
| `bin_room` min / `5×7` L2 / `cheek_slack` | `6.05 / 4.88 mm / 1.60°` | **`6.05 / 4.88 mm / 1.60°`** | Zero dead zones, `43.45 mm` spare |
| `C3 / C4` travel / barrel↔`C3` rim | `290° / 245°` / `9.79 mm` | **`272.15° / 258.0°` / `9.79 mm`** | `+13°` `C4` travel |
| Edge buffers: `C3` / `C4` / helix / masts / `C4_nema17` | `21.4 / — / 20.5 / 75.0 / 85.6` | **`22.0 / 22.5 / 23.7 / 46.0 / 19.7 mm`** | All `>= 15 mm` |
| `plate_border` / `mouth↔beam` / `mouth↔post` | `30.6 / 116.0 / 117.9 mm` | **`51.5 / 121.1 / 127.3 mm`** | Generous top-deck space |
| `PG5` running margin `3lvl / 2lvl` | `4.15× / 5.01×` | **`3.67× / 4.88×`** | `7.34× / 9.75×` holding, `23 / 21 mm` above L1 |
| Tipping margin & push `3lvl / 2lvl` | `214.4 / 212.4 mm` (`50.1/58.8 N`) | **`245.0 / 241.6 mm` (`53.7/65.4 N`)** | **`+30.6 / +29.2 mm`** |
| Modeled mass `3lvl / 2lvl` | `11.60 / 10.42 kg` | **`11.92 / 10.62 kg`** | `88 / 74` solids, `19 / 15` zones |
| Plate halves / quarters (mm) | `323/297 × 480` / `<= 323 × 240` | **`283/317 × 525` / `<= 317 × 262.5`** | Hobby `400 × 300 mm` OK in quarters |
| `2020` cuts `3lvl` / `2lvl` (mm) | `4×471/353`, `316/198`, `4×580`, `5×440` | **`4×518/369`, `363/214`, `4×560`, `5×485`** | Whole-mm straight cuts |
| `viewer.html` / GLBs (`3lvl / 2lvl`) | `0.39 MB` / `1.10 / 0.95 MB` | **`0.39 MB` / `1.10 / 0.95 MB`** | `psu_cuts == 0` |
| Firmware `index_deg` `3lvl` / `2lvl` | `−17.5, −10, −6.25°` / `−17.5, −6.25°` | **`−26.5, −19, −15.25°` / `−26.5, −15.25°`** | Index `60°`, `PG5` `5.18:1` `[F]` |

## Deviations, caveats & G6 findings

- **Helix pose:** `120°` placed the cradle over the chute mouth; **`108°`** keeps the full 7-solid helix `8.2 mm` clear of the hole (now asserted by test).
- **`frame_y[0]` & `C4_nema17`:** `frame_y[0]` is `−240` (`−235` touched the drum); `C4_nema17` sits at `+131°` (`+135°` fell `< 15 mm` from the `+Y` edge).
- **Drop-zone cone peak:** formula gives `middle = 109–119 mm` (`0.68 / 0.48 / 0.36 L` & `0.73 / 0.39 L`); moving it forward to `130 mm` reduces L1 by `~15%` (`0.58 / 0.45 / 0.35 L` & `0.63 / 0.37 L`) — validate in **B1/B3**.
- **Tight spots worth tracking:** `beam_landing_along` has `0.50 mm` slack above `10 mm`; `beam_to_cheek_across` has `0.50 mm` slack above `3 mm`; flat radial beam clears the raised visor by `1.5 mm`; crosswise beam falling beside `C4` clears the outer wall by `1.5 mm`.
- **Two real bugs caught pre-commit by Opus:** raised `hood_low` to clear flat radial `1×15` beams, and fixed a latent `3.71 mm` bin-to-cheek dip at `19°` from chute (present in `v0.24`, missed by non-relative test angles).
- **Checker limits updated:** `C3` travel min `270° → 260°`, `C4` travel min `230° → 240°`, `vertical_ball` `100 → 110 mm`, `beam_entry` `4 → 5 mm`, `footprint` `640×500 → 610×525 mm`, `plate_height` `490/375 → 530/380 mm`.
- **Warm test speed note:** median solo warm `pytest` moved from `7.83 s` (`v0.24`) to **`9.08 s`** (`v0.25`) — still comfortably inside the `10.0 s` budget (`0` warnings).

## What required a human

- Spotting dead space above the low `34 mm` bin fronts in `v0.24` and requesting higher `front_height`.
- Catching the sideways `1×15` entry orientation into Bin 1 and proposing moving `C4` to eject beams nose-first radially.
- Proposing placing electronics along the elongated `+Y` wall beside `C4` so `−X` could shrink.

## Verification gates (independent G6 on final `v0.25.0`)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| 1. `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0`, `ok: true` both presets (22 checks + `slack` incl. `beam_to_cheek_mm`) | Yes |
| 2. `ruff` | `uv --directory cad run ruff check src tests scripts` | `exit=0`, `All checks passed!` (`0` errors) | Yes |
| 3. Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | `72 passed, 3 deselected in 17.51s`, `0` warnings | Yes |
| 4. Warm `pytest` (3× solo) | `uv --directory cad run pytest -q` | **`10.14s / 9.08s / 8.90s`** (median **`9.08s`**, `<= 10.0 s`, `0` warnings) | Yes |
| 5. Full release | `uv --directory cad run pytest -q -m ""` | `75 passed in 18.37s`, `0` warnings | Yes |
| 6. Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | `33 passed, 42 deselected in 13.98s`, `0` warnings | Yes |
| 7. `report` & `inspect` | `report` + `--clashes` (`3lvl` & `2lvl`) | `exit=0`, `unexpected: 0` (sole declared `5280.0 mm³` wiring/plate crossing), `psu_cuts: 0` | Yes |
| 8. Fresh `no-dev` venv | `uv --directory cad run python scripts/check_nodev.py` | `exit=0`, `4 files are the same byte by byte` | Yes |
| Visual review | All 7 refreshed PNG sheets (`hero`, `overview`, `detail_feeder`, `detail_chute`) | Clean; `+Y` bay clear, radial `1×15` beam centered in Bin 1, raised fronts, crisp callouts | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## Kaizen / *Soikufu* triage (`v0.25` Brief 1)

| # | Suggestion | Decision | Rationale |
|---:|---|---|---|
| 1 | `helix_to_mouth` in `check-layout` | **Accepted** | High ROI — catches cradle-over-mouth poses before running OCCT (queued in [`backlog.md`](../backlog.md)). |
| 2 | Pure-Python `helix_to_c4` clearance in `check-layout` | **Accepted** | Eliminates throwaway scripts during pose sweeps (queued). |
| 3 | `tinysorter-cad search` command | **Already Accepted** | Queued in [`backlog.md`](../backlog.md) for the next tooling pass. |
| 4 | Chute-relative drum-sweep test angles + auto worst-phase sampling | **Accepted** | Prevents missed cheek-bend dips like `19°` (queued). |
| 5 | Pitching `1×15` beam probe | **Parked** | Flat path is the strict geometric upper bound; measure real tipping in **B1**. |
| 6 | Settle real drop-zone center in B1 trial | **Accepted (Phase 4 · B1/B3)** | Moves Level-1 drop-cone payload by `~15%`. |

## Next steps

1. Owner review of live `v0.25.0` `viewer.html` (radial `+Y` `C4`, `+Y` electronics bay, raised `50 / 54 mm` fronts, drop-cone payloads, and `C4_nema17` at `+131°`).
2. Optional tooling pass: land `.gitattributes` (`eol=lf`), `helix_to_mouth`, `helix_to_c4`, `check-layout --set`, chute-relative sweep sampling, and `tinysorter-cad search`.
3. Phase-2 gate decision: open structural/kinematic detailing (`< 220 mm` `C3`/`C4` motor brackets, `PG5` mounting/cooling, `flap_1` hard stop, `6 mm` shelf hubs) when ready.
