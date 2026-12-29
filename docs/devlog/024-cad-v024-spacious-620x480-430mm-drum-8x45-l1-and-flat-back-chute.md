# Devlog 024 · CAD v0.24 spacious 620×480 mm / Ø430 mm drum, 8×45° Level 1, zero-step vertical chute and V2 motor fix

Date: 2026-12-29. Phase: CAD (Phase 1 Schematic).
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 (Brief 1).

**Summary.** Rather than fighting `0–1.6 mm` margins on a `500 × 395 mm` frame, **`v0.24.0`** expands the Phase-1 desktop envelope to a deliberately spacious **`620 × 480 mm`** with a **`Ø430 mm` (`R = 215 mm`) drum**. That single step resolves every open geometric compromise from `v0.23`: Level 1 returns to **`8 × 45°` bins (`36 / 24` total)** with **zero `1×15` dead zones** (`6.05 mm` min room across `0°–90°`, `4.76 / 4.77 mm` live un-rotated landings), `5×7` frames now fit even in Level 2 (`4.88 mm` min room), the outer back wall becomes **one continuous flat vertical plane (`0°`, `0 mm` step)**, pulling `C4` back off the mouth cuts blockage from **`43.4%` to `22.8%`** (`Ø121.3 mm` vertical ball drop, **`180° / 180°`** flat yaw spans), channel travel lengthens to **`290.15°` (`C3`) / `245°` (`C4`)**, and direct slicing of V2's STLs fixes stale `v0.8` motor placeholders in `channels.py`. Accepted Kaizen items `#4` (`flat_yaw` spot self-check) and `#5` (full-group `helix_bounds`) ship alongside `c4_mouth_blocked_pct`. All 8 independent G6 gates pass with `0` warnings (warm solo `pytest` median **`7.83 s`**), `unexpected: 0` clashes, and byte-exact `no-dev` venv parity.

## What we did

1. **Spacious drum (`R = 215 mm` / `Ø430 mm`) & restored `8 × 45°` Level 1 (`params.py`, `bins.py`, `test_invariants.py`).**
   - Switched `BIN_COUNTS = (8, 12, 16)`, `FACETS = {8: 2, 12: 1, 16: 1}`, `BIN_LABEL` (`bin_45deg`), and `PRESETS` (`desktop_3lvl`: `36` bins, `desktop_2lvl`: `24` bins).
   - Verified flat `1×15` beams clear **every** yaw `0°–90°` in Bin 1 (`6.05 mm` least room at `65°`, `43.45 mm` radial spare) and land continuously without turning at both `C4`'s exit tangent (`4.76 mm`) and pure crosswise (`4.77 mm`), plus `5×7` frames (`56 × 40 × 7.4 mm`) clear Level 2 (`12 × 30°`) at every angle (`4.88 mm` least room).
   - Updated `test_drum_rotates_cleanly` sweep to cover the `45°` Level-1 symmetry period (`16` steps of `2.8125°`) plus exact face-clearance phases `(0, 15, 22.5, 33.75)`.
   - Kept `PG5` (`5.18:1` `[F]`) dynamic torque margin healthy at **`4.15×` (`3lvl`) / `5.01×` (`2lvl`)**, now clearing `7 / 6 mm` **above** Level-1 bins.
2. **Zero-step flat vertical back wall, pulled-back `C4`, longer `C3`/`C4` travel & spacious margins (`params.py`, `chute.py`, `zones.py`, `analysis.py`, `render.py`, `test_project.py`).**
   - Removed the degenerate outer step segment from `chute_body()` (`flap_1_length = 94.8 mm`, `chute_depth = 75 mm`, `throat[2] == chute_far`), yielding **one continuous `0°` vertical outer face** from `feeder_plate` (`481 / 363 mm`) down to `foot` (`189.01 / 207.01 mm`) with `0.0 mm` step and clean OCCT faces (`min face > 1 mm²`, `min edge > 0.3 mm`, `is_valid == True`).
   - Replaced `test_c4_exit_arc_100pct_in_mouth`'s legacy `hinge(1)`-straddle assertion with the physically true Y-diverter check (`100%` of `C4`'s `44°` exit arc inside the mouth with `>= 10 mm` margin, dropping vertically onto resting `flap_1` and clean into Bin 1 / ramp when open).
   - Pulled `C4` back to `(87.2, 47.6)` (`c4_exit = -20°`, `c3_bearing = 230°`, `chute_angle = +5°`, `chute_entry = 150 mm`, `mouth = 158 × 150 mm` / `237.6 cm²`), cutting `C4` mouth blockage **`43.4% → 22.8%`**, lifting straight-down ball drop to **`Ø121.34 mm`**, widening flat yaw spans past `C4` to **`180° / 180°`** (`90°` each way in the throat), and lengthening travel to **`290.15°` (`C3`) / `245.0°` (`C4`)**.
   - Anchored `keepout_electronics` (`45 × 120 × 263 mm`) and `keepout_wiring` cleanly from `frame_x[0]` and `frame_y` in the `(-X, +Y)` corner outside the `Ø430 mm` drum; extended `keepout_bin_pullout` (`PULL_OUT = 175 mm`).
   - Plate cuts: `323 / 297 × 480 mm` in 2 halves (`<= 600 × 500 mm` FabLab beds), or four quarters `<= 323 × 240 mm` (`<= 400 × 300 mm` hobby beds), matching `90°` `215 × 215 mm` shelf quadrants aligned with `8`, `12`, and `16` bin walls. All prints remain `<= 220 × 220 mm` (`chute_halves <= 199.5 mm`, `helical_barrel = 215 mm`).
   - Added `an.first_hits()` (`IntCurvesFace_ShapeIntersector`) for fast ray-cast sealing checks in `test_flap_1_seals_the_other_way`.
3. **Real V2 motor & column fix (`channels.py`, `params.py`, `test_project.py`).**
   - Replaced stale `v0.8` `MOTOR_SPOTS` after direct slicing of V2 STLs (`stator`, `nema-bracket`, `output-gear`, `idler-gear`, `input-gear`) showed an open bottom center (`r_min = 103.00 mm`), `11` outer dovetails every `25.7°` (`28.4°..285.5°`), and a `224°–266°` skirt cutout placing the stock motor on a `256 mm` bracket at `(r = 141.4 mm, exit − 46.6°)` — directly over `C4`'s mouth (now proven by a negative check in `test_untouched_v2_channels_c3_c4_and_travel`).
   - `C3_nema17` hangs beneath `C3` at `(55 mm, 180°)` inside the `80 mm` stand, with `C3` columns at real V2 dovetail grooves `(1, 6, 10)`; `C4_nema17` stays above the plate at **`+165°`** on the stock `141.4 mm` gear radius (`151.87 mm` from mouth, `85.59 mm` from plate edge). V2 `stator` and `rotor` STLs stay untouched.
4. **Accepted Kaizen `#4` & `#5` + blockage metric (`layout.py`, `mini_helical.py`, `test_project.py`).**
   - **Kaizen `#4`:** pure-Python `flat_clearance()` re-check inside `layout._flat_yaw` verifying every returned `(yaw, spot)` against `C4` rotor, stator, stator ends, and mouth edges.
   - **Kaizen `#5`:** `layout.helix_bounds()` (pure Python stdlib) now covers the full 7-solid `mini_helical` group (barrel + gear ring + `helical_nema17` + `roller_cradle` + rollers + pinion), verified in `test_layout_checker_matches_cad`.
   - Added `c4_mouth_blocked_pct` to `layout.check()` (exact polar-sector integration, zero NumPy/OCCT imports).
   - Bumped `cad/pyproject.toml` to **`0.24.0`** (`uv.lock` synced; `[project] dependencies = ["build123d>=0.15.0"]` untouched), rebuilt `cad/out/` (`viewer.html` stamped `0.24.0`, 7 PNG sheets refreshed), copied `docs/images/tinysorter-v024.png`, and updated `cad/README.md`.

## What we measured · SBCE trade-off table (`v0.23 → v0.24`, `[C]`)

| Metric | `v0.23` (`25b2700`) | `v0.24` (`desktop_3lvl / desktop_2lvl`) | Delta / note |
|---|---:|---:|---|
| Total bins `3lvl / 2lvl` | `34 / 22` | **`36 / 24`** | L1 restored to `8 × 45°` (`2` facets) |
| Envelope `3lvl` (mm) | `500 × 395 × 768.4` | **`620 × 480 × 785.4`** | Spacious Phase-1 frame (`<= 640 × 500`) |
| Envelope `2lvl` (mm) | `500 × 395 × 651.4` | **`620 × 480 × 667.4`** | `+120 × +85 × +16 mm` |
| Drum Ø (mm) | `380` | **`430`** (`R = 215`) | `1.29×` bin area |
| `under_plate` / plate top / loading H `3lvl` | `466 / 472 / 642` | **`481 / 487 / 659`** | `c3_lamp_top = 775 mm` |
| `under_plate` / plate top / loading H `2lvl` | `349 / 355 / 525` | **`363 / 369 / 541`** | `c3_lamp_top = 657 mm` |
| Outer back wall step (mm) | `12.72` | **`0.0`** | Single flat `0°` vertical plane |
| `C4` mouth blockage | `43.4%` | **`22.8%`** | `−20.6` pp (`<= 25%` limit) |
| `vertical_ball` under `C4` (mm) | `Ø79.13` | **`Ø121.34`** | `+42.2 mm` |
| `exit_arc_margin` (mm) | `27.96` | **`22.75`** | `>= 10 mm` limit |
| `1×15` / `5×11` flat yaw spans (past `C4`) | `85° / 56°` | **`180° / 180°`** | Any angle in throat (`90°`) |
| `1×15` `bin_room` min (`0°–90°`, mm) | `8.11` (`@5°`) | **`6.05`** (`@65°`) | Zero dead zones, `43.45 mm` spare |
| `1×15` live landing (tangent / crosswise, mm) | `3.97 / 6.10` | **`4.76 / 4.77`** | Both `>= 3.0 mm` |
| `5×7` frame in L2 (`30°`) min room (mm) | `−0.1` *(forced to L1)* | **`4.88`** / n.a. | Fits L2 at every angle |
| L1 cheek angular slack | `1.62°` | **`1.60°`** | `> 4×` a `0.36°` full step |
| Payload per bin `3lvl` / `2lvl` (L) | `0.56/0.30/0.22`; `0.63/0.30` | **`0.63/0.41/0.31`; `0.70/0.41`** | `+13–41%` capacity |
| `C3 / C4` travel / barrel↔`C3` rim | `282.8° / 212°` / `6.11 mm` | **`290.15° / 245.0°` / `9.79 mm`** | Inside `170–295° / 230–270°` |
| Plate border / mouth↔beam / mouth↔post | `15.96 / 5.71 / 36.49 mm` | **`30.6 / 115.98 / 117.85 mm`** | Generous Phase-1 headroom |
| Channels / full `mini_helical` / masts to edge | `1.49 / 4.38* / — mm` | **`21.43 / 20.52 / 75.0 mm`** | `*v0.23` barrel only |
| `C4` motor to mouth / to edge (mm) | — | **`151.87 / 85.59`** | Stock radius `141.4 mm` at `+165°` |
| `PG5` running margin `3lvl / 2lvl` | `6.29× / 7.4×` | **`4.15× / 5.01×`** | `I_ratio = 844 / 666`, `1.35 mm`/step |
| `mini_helical` margin / capacity | `7.05×` / `1.49 L` | **`7.05×` / `1.49 L`** | `215 mm` barrel unchanged |
| Tipping margin `3lvl / 2lvl` | `180.0 / 177.6 mm` | **`214.4 / 212.4 mm`** | `50.1 / 58.8 N` tipping push |
| Modeled envelope mass `3lvl / 2lvl` | `10.20 / 9.18 kg` | **`11.60 / 10.42 kg`** | `88 / 74` solids, `19 / 15` zones |
| `2020` cuts `3lvl` / `2lvl` (mm) | `4×456/339`, `301/184` | **`4×471/353`, `316/198`, `4×580`, `5×440`** | Whole-mm straight cuts |
| Largest chute half (mm) | `149.4×151×160` | **`101.5×76×199.5` (`3lvl`) / `165.4×156×174` (`2lvl`)** | Fits `220 × 220 mm` bed |
| Plate halves / quarters (mm) | `255.5×395`, `244.5×395` | **`323/297 × 480` / `<= 323 × 240`** | `90°` shelves `215 × 215 mm` |
| `viewer.html` / GLBs (`3lvl / 2lvl`) | `387 KB` / `1.10 / 0.95 MB` | **`0.39 MB` / `1.10 / 0.95 MB`** | `psu_cuts == 0` |
| Firmware `index_deg` `3lvl` / `2lvl` | `−7, 8, 11.75°` / `−7, 11.75°` | **`−17.5, −10, −6.25°` / `−17.5, −6.25°`** | Index pulse `60°`, `PG5` `5.18:1` `[F]` |

## Deviations, caveats & G6 findings

- **`C4` motor at `+165°` (not stock `−46.6°`):** stock `−46.6°` lands directly over the chute mouth (`distance_to(hole) == 0`, guarded by a test). Keeping the stock `141.4 mm` gear radius at `+165°` clears the mouth by `151.87 mm`, leaving **`0.4 mm`** between `C4_nema17` and the stator wall (logged in [`backlog.md`](../backlog.md) for Phase-3 `< 220 mm` bracket design).
- **Open `flap_1` straight `1.20 mm` vertical slit:** with `0 mm` step on the flat vertical outer wall, open `flap_1` ends `1.20 mm` before that wall instead of hiding behind an overhang (blocking all LEGO parts; dust passes, `tip_gap` tunable after print — logged in `backlog.md`).
- **Chute cheeks lean `0.3` (`chute_entry = 150 mm`):** keeps `45°` bins free of ledges and flap clashes (`1.60°` angular slack); a `1×15` beam leaving `C4` along its tangent clears both cheeks by `~2 mm` at each end (candidate for `check-layout` via Kaizen `#2`).
- **Tightened / updated limits ratified in ADR 0003:** footprint cap `<= 640 × 500 mm`, `under_plate` cap `<= 490 / 375 mm`, beam-growth test `3.5 mm`/axis (instead of `5 mm`/axis, which moved corners `7.07 mm`).
- **Thin spot watch item (`min_wall >= 1.1 mm` Phase 3):** `0.547 mm` edge sample at the L1 lip corner (`v0.23`: `0.534 mm`).
- **Stale `v0.8` `MOTOR_SPOTS` catch:** direct STL slicing of V2's `stator`/`nema-bracket`/`gear` meshes revealed the placeholder error that previously caused a false `226°–248°` `C4_motor ↔ C3_column` travel block; recorded in [Research 05 §9](../research/05-desktop-compact-feasibility-and-review-findings.md#9-v2-statordrive-stl-audit-and-spacious-ø430-mm-r--215-mm-scaling-v024) and Coupling `#12`.
- **`C4` mouth blockage `22.8%`:** passes the `<= 25%` brief limit (just above the `20%` stretch aim) while achieving `Ø121.34 mm` vertical ball drop and full `180° / 180°` yaw spans.
- **Leftover temp dir cleaned:** deleted `%TEMP%\tmp.X7C9rK7wTI` left by executor's `v0.23` diff check.

## What required a human

- Questioning whether `6 × 60°` neglected intermediate-sized parts (especially on `desktop_2lvl`), prompting the `R = 215 mm` / `8 × 45°` comparison.
- Challenging the artificial `C4` motor-position constraint ("can't C-channel motors go basically anywhere?"), triggering the V2 STL audit that caught the stale `v0.8` placeholder.
- Explicitly prioritizing a deliberately spacious Phase-1 footprint (`620 × 480 mm`, `Ø430 mm` drum) over hugging the `400 × 300 mm` 2-half hobby laser bed.
- Authorizing `CAD v0.24` Brief 1 on Claude Opus 5.6.

## Verification gates (independent G6 on final `v0.24.0`)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| 1. `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0`, `ok: true` on both presets (all 22 checks + `slack`) | Yes |
| 2. `ruff` | `uv --directory cad run ruff check src tests scripts` | `exit=0`, `All checks passed!` (`0` errors) | Yes |
| 3. Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | `72 passed, 3 deselected in 14.49s`, `0` warnings | Yes |
| 4. Warm `pytest` (3× solo) | `uv --directory cad run pytest -q` | **`9.01s / 7.83s / 7.67s`** (median **`7.83s`**, `<= 10 s`, `0` warnings) | Yes |
| 5. Full release | `uv --directory cad run pytest -q -m ""` | `75 passed in 19.15s`, `0` warnings | Yes |
| 6. Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | `33 passed, 42 deselected in 14.28s`, `0` warnings | Yes |
| 7. `report` & `inspect` | `report` + `--clashes` (`3lvl` & `2lvl`) | `exit=0`, `unexpected: 0` (sole declared `5280.0 mm³` wiring/plate crossing), `psu_cuts: 0` | Yes |
| 8. Fresh `no-dev` venv | `uv --directory cad run python scripts/check_nodev.py` | `exit=0`, `4 files are the same byte by byte` | Yes |
| Visual review | All 7 refreshed PNG sheets (`overview`, `detail_chute`, `detail_feeder`, `hero`) | Clean; `0°` flat vertical back wall, `22.8%` `C4` blockage, both `1×15` beams clear in `45°` bin, spacious deck | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## Kaizen / *Soikufu* triage (`v0.24` Brief 1)

| # | Suggestion | Decision | Rationale |
|---:|---|---|---|
| 1 | Gate runner command | **Parked** | Manual solo/parallel command chain is clear for now; revisit if release cycles lengthen. |
| 2 | Beam-to-cheek clearance in `check-layout` | **Accepted** | High ROI — tracks the tight `~2 mm` tangent-exit cheek clearance numerically (queued in [`backlog.md`](../backlog.md)). |
| 3 | Warm budget as median of 3–5 solo runs | **Accepted** | Applied in `AGENTS.md` §3 (`7.83 s` median vs `1.5 s` single-run jitter). |
| 4 | Allow 1-line `version` bump in `pyproject.toml` in release briefs | **Accepted** | Applied in `AGENTS.md` §2 so rebuilt `viewer.html` matches the release without a follow-up rebuild. |
| 5 | Add `.gitattributes` with `eol=lf` | **Accepted** | Eliminates Windows CRLF diff noise (queued in `backlog.md`). |

## Next steps

1. Owner review of live `v0.24.0` `viewer.html` (check spacious `620 × 480 mm` layout, `8 × 45°` L1 bins, `0`-step vertical back wall, `C4` mouth clearance, and `+165°` `C4_nema17`).
2. Optional tooling pass: land `.gitattributes` (`eol=lf`), `beam-to-cheek` metric in `check-layout`, `check-layout --set`, and `tinysorter-cad search`.
3. Phase-2 gate decision: open structural/kinematic detailing (`< 220 mm` `C3`/`C4` motor brackets, `PG5` mounting/cooling, `flap_1` hard stop, `6 mm` shelf hubs) when ready.
