# Devlog 022 · CAD v0.22 L1-overlapping Y-diverter chute, 222 cm² mouth and 4 corner posts

Date: 2026-12-29. Phase: CAD (Phase 1 Schematic).
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 (Brief 1).

**Summary.** Driven by **Axiomatic Decoupling #3** — the owner's proposal to overlap the upper chute with the empty air above Level-1 bin fronts and widen the intake mouth for unfavorable orientations — **`v0.22.0`** introduces a `90°` **Y-diverter `flap_1`** (`48°` rest / `42°` open, `Ø68.1 mm` passage on both sides) topped by a **`138 × 164 mm` (`222.1 cm²`, `+74%`) `48.2°` flared mouth**. Keeping `C4` flush on `feeder_plate` (`c4_z = 0`, flaring below the plate) cuts total height by **`18 mm`** (`776 → 758 mm` / `660 → 642 mm`), restores **all 4 standard corner posts and full `460 mm` perimeter beams** (`15 mm` plate border, tipping margin `179.3 / 177.1 mm`), lifts straight-down drop under `C4` to **`Ø90.45 mm`**, doubles unfavorable flat yaw spans (`1×15`: `58° → 116°`; `5×11`: `41° → 83°`), lifts `C4` travel to **`215°`**, and ships the **`check-layout` `slack`** Kaizen upgrade. All 8 release gates, `inspect --clashes`, visual review, and fresh `no-dev` venv byte-exact parity pass with `0` warnings.

## What we did

1. **L1-overlapping Y-diverter `flap_1` & integrated visor (`params.py`, `chute.py`, `zones.py`).**
   - Placed `flap_1`'s hinge directly over the shaft inner wall (`x = 199 mm`, just outside `r = 190 mm`), leaving `r = 130..190 mm` open above the low Level-1 bin fronts (`33–39 mm`).
   - Rest pose (`flap=None` or `flap=2`): leans inward at `48°`, sealing Level 1 shut (`2.04 mm` shielded tip slit) and funneling L2/L3 pieces outward into the `126 × 74 → 70 × 74 → 50 mm` lower shaft (`Ø68.11 mm` ball passage, outer elbow parallel to resting flap at `>= 48°`, `15°` lower outer taper).
   - Open pose (`flap=1`): leans outward at `42°` (`90°` swing), sealing the L2/L3 shaft shut (`2.16 mm` shielded tip slit) and dropping pieces directly or along `42°` into Bin 1 (`Ø68.14 mm` ball passage).
   - Merged `hood_visor` into `chute_body` (covering the resting tip from below and containing L1 bounce), bringing solid counts to `88 / 74`.
   - Added tapered L1 drop cheeks (`cheek_low`) ending `>= 1.0 mm` inside Bin 1's `45°` inner walls (`4 mm` above turning bins) so parts drop into Bin 1 alone.
   - Kept `keepout_servo_1` on `-Y`, positioned directly on `flap_1`'s hinge (`90°` swing exceeds `flap_2`'s `52°` linkage). Updated `ball_path` and `flow_probes` to trace both Y-diverter branches.
2. **Flared `222.1 cm²` mouth & feeder pose (`params.py`, `channels.py`, `mini_helical.py`).**
   - Shifted `chute_angle` to **`+19.5°`** (smallest angle keeping the lower shaft inside `500 × 395 mm`, maximizing the mouth), `c4_at = (96.6, 44.8)`, `c4_exit = -21.5°`, `c3_bearing = 213°`, and `C3` mast `120°` (`C4` mast `135°`).
   - Kept `C4` flush on `feeder_plate` (`c4_z = 0`) and kept the `215 mm` (`1.49 L`) `mini_helical` unchanged relative to `C3`/`C4`.
   - All four mouth walls flare outward at `48.2°` (`21.33 mm` rise above the `95.9 × 126 mm` throat) up to the **`138 × 164 mm`** chamfered plate opening (`222.1 cm²`).
3. **4 corner posts, full beams & lower core-mounted `PG5` (`params.py`, `frame.py`, `drum.py`).**
   - Restored all 4 corner posts (`446 / 330 mm` whole-mm cuts), full `460 mm` `+Y`/`-Y` `base_beam` and `top_beam` cuts, and a rectangular `500 × 395 mm` `feeder_plate` (`15 mm` solid border, `5 mm` mouth↔`+Y` top beam).
   - Dropped `under_plate` by `18 mm` (`474 → 456 mm` / `358 → 340 mm`). Let `nema17_pg5` extend `17 mm` inside the `Ø84 mm` hollow drum core with `HEAD_LOW = 36 mm` (wide turret head `7 mm` over L1 bins) and shortened `top_journal` (`SLEEVE = 28 mm`, `20 mm` shaft grip, `5 / 11 mm` above `shelf_1`).
   - Shortened `shaft_2020` to `291 / 175 mm` (whole-mm cuts).
4. **Per-flap swing angles, `check-layout` `slack` & version bump (`chute.py`, `export.py`, `viewer.html`, `layout.py`, `pyproject.toml`).**
   - Generalized `open_angle(cfg, level)` (`90°` for `flap_1`, `52°` for `flap_2`), emitted per-flap `turn` in `viewer_scene()`, and updated `viewer.html` (verified by Node.js motion check).
   - Added pure-Python `slack` dict to `layout.check()` (floor-rounded to `0.01`, negative = fail, `0` = limit used up) plus `flat_yaw_deg` and `throat_yaw` checks for both `1×15` beams and `5×11` Technic frames.
   - Bumped `cad/pyproject.toml` to `0.22.0` (`[project] dependencies = ["build123d>=0.15.0"]` unchanged), updated `test_project.py`, `test_invariants.py`, `render.py`, and `cad/README.md`.

## What we measured · SBCE trade-off table (`v0.21 → v0.22`, `[C]`)

| Metric | `v0.21` (`abe5fee`) | `v0.22` | Delta / note |
|---|---:|---:|---|
| Footprint × height `3lvl / 2lvl` (mm) | `500 × 395 × 776.4 / 660.4` | **`500 × 395 × 758.4 / 642.4`** | **`−18.0 mm`** height |
| `under_plate` / plate top / loading H `3lvl` (mm) | `474 / 480 / 650` | **`456 / 462 / 632`** | `−18 mm` |
| `under_plate` / plate top / loading H `2lvl` (mm) | `358 / 364 / 534` | **`340 / 346 / 516`** | `−18 mm` |
| Chute angle / plate hole (mm, area) | `+26°` / `91 × 150` (`127.5 cm²`) | **`+19.5°` / `138 × 164` (`222.1 cm²`)** | **`+74%`** mouth area |
| Straight-down vertical ball under `C4` | `Ø68.27 mm` | **`Ø90.45 mm`** | **`+22.18 mm`** |
| Flat `1×15` yaw span (past `C4`+hole / throat) | `58°` / — | **`116°`** (`−68°..+48°`) / **`49°`** | **`2×`** yaw tolerance |
| Flat `5×11` yaw span (past `C4`+hole / throat) | `41°` / — | **`83°`** (`−38°..+45°`) / **`59°`** | **`2×`** yaw tolerance |
| Smallest `C4` exit-arc margin (mm) | `5.92` | **`36.22`** | **`+30.30 mm`** |
| Plate border / mouth↔`+Y` beam / mouth↔post (mm) | `8.0 / — / 37.42` | **`15.0 / 5.0 / 29.89`** | Rectangular plate, zero overhang |
| `C3 / C4` clockwise travel (deg) | `284° / 201°` | **`284° / 215°`** | **`+14°`** off `200°` floor |
| `mini_helical` / barrel↔`C3` rim | `215 mm (1.49 L)` / `6.11 mm` | `215 mm (1.49 L)` / `6.11 mm` | Unchanged |
| Tipping margin `3lvl / 2lvl` (mm) | `164.2 / 167.1` | **`179.3 / 177.1`** | **`38.4 / 45.7 N`** push |
| Modeled envelope mass `3lvl / 2lvl` (kg) | `10.05 / 9.04` | `10.10 / 9.09` | `88 / 74` solids (`+0.05 kg`) |
| `2020` posts / long beams / shaft `3lvl / 2lvl` (mm) | `4×464/348`, `293+460`, `301/185` | **`4×446/330`, `4×460`, `291/175`** | Whole-mm straight cuts |
| Upper chute half `3lvl / 2lvl` (mm) | `130.6 × 156.4 × 163.0 / 169.0` | `146.7 × 172.1 × 145.0 / 151.0` | `<= 220 mm` bed |
| Drum `PG5` margin `3lvl / 2lvl` (run) | `6.27× / 7.34×` | `6.27× / 7.34×` | Unchanged |
| `viewer.html` / GLBs (`3lvl / 2lvl`) | `389 KB` / `1.11 / 0.96 MB` | `389 KB` / `1.11 / 0.96 MB` | `psu_cuts == 0` |

## Evaluated & rejected sub-concepts

| Concept | Outcome | Engineering rationale |
|---|---|---|
| Raise `C4` on a stand (`c4_z > 0`) for extra funnel height | **Rejected** | With Y-diverter tips low over L1, there is already `21.3 mm` of `48.2°` funnel room *below* `feeder_plate` even at `−18 mm` height, avoiding an extra `C4` stand, open bounce gap, and taller `C3`/helix `[C]`. |
| Perpendicular `flap_1` hinge axis (`X` radial or `Z` vertical) | **Rejected** | Crossing from `r = 155` to `r = 199` tangentially (`X`-axis hinge) traverses chord `dy = sqrt(199² − 155²) = 124.8 mm` (`139–180 mm` vertical drop at `48°`, **`2.8–3.6×`** worse than radial `49 mm` + higher servo torque). Vertical `Z`-axis gates cannot deflect vertical gravity flow and catch long beams on the leading edge `[C]`. |

## What we corrected / noted (caveats)

- **Silent missing cheek taper caught by new test:** Opus's new `test_level_1_drops_into_bin_1_alone` caught that the L1 cheek taper was initially missing from the solid; fixed so cheeks end `>= 1.0 mm` inside Bin-1 walls (`~0.3°` stop tolerance vs `0.36°` full step → **microstepping required in firmware** `[C]`).
- **`C4` base-ring overhang:** ~25% of `C4`'s circular base ring sits over the `138 × 164 mm` hole; support/mounting around the remaining 75% (or a chute rim pad) is logged for Phase 3 (`backlog.md`) `[C]`.
- **`flap_1` servo & end stop:** `MG995` mounts directly on the hinge (`90°` swing) with no mechanical hard stop; servo holds both poses, and power-off sag behavior is a Phase-2 check `[E]`.
- **Zero-slack chosen limits:** `15.0 mm` plate border, `5.0 mm` mouth↔`+Y` top beam, `5.0 mm` `top_journal`↔`shelf_1` (`3lvl`).
- **Thin edge watch item:** `min_wall` reads `0.56 mm` right at the `2 mm` L1 lip edge (not a panel; Phase-3 watch item in `backlog.md`).
- **Yaw spans are geometric lower bounds** (`1 mm` clearance all round); real `1×15` beams exit `C4` nose-first (validate in **B1**).
- **Warm `pytest` margin:** `8.47 s` solo (`68` tests, up from `~5.7–7.2 s`), still under the `10 s` budget.
- **Firmware bin-1 angles shifted:** **`−3° / 4.5° / 8.25°`** (`3lvl`) and **`−3° / 8.25°`** (`2lvl`), index pulse `60°`, real `PG5` ratio `5.18:1` `[F]`.

## What required a human

- Proposing **Axiomatic Decoupling #3** (overlapping the upper chute with Level-1 bins' empty air and widening the intake for unfavorable orientations).
- Prompting quantitative checks of lifting `C4` vs flaring below the plate, and perpendicular vs tangential flap axes.

## Verification gates (independent G6)

| Gate | Command / check | Result | Pass? |
|---|---|---|---|
| 1. `check-layout` | `uv --directory cad run tinysorter-cad check-layout` | `exit=0` (`0.70 s`), `ok: true` on both presets (incl. `slack`) | Yes |
| 2. `ruff` | `uv --directory cad run ruff check src tests scripts` | `exit=0` (`0.22 s`), `0` errors | Yes |
| 3. Cold `pytest` | `uv --directory cad run pytest -q --cache-clear` | `68 passed, 3 deselected in 17.69s`, `0` warnings | Yes |
| 4. Warm `pytest` | `uv --directory cad run pytest -q` | **`68 passed, 3 deselected in 8.47s`** solo (`9.52s` concurrent), `0` warnings | Yes |
| 5. Full release | `uv --directory cad run pytest -q -m ""` | `71 passed in 18.42s` (incl. Node.js per-flap viewer check), `0` warnings | Yes |
| 6. Pure OCCT | `uv --directory cad run pytest -q --exact -k "... or clash_details"` | `33 passed, 38 deselected in 14.63s`, `0` warnings | Yes |
| 7. `report` & `inspect` | `report` + `--clashes` on both presets | `exit=0`, `unexpected: 0` (only declared `5280 mm³` wiring/plate crossing), `psu_cuts: 0` | Yes |
| 8. Fresh `no-dev` venv | `uv --directory cad run python scripts/check_nodev.py` | `exit=0` (`48.3 s`), 4 files byte-exact | Yes |
| Visual review | 6 PNG sheets + 3 custom `snap`s (corner + `flap_1` rest/open sections) | Clean; Y-diverter, `222 cm²` mouth, 4 corner posts, core `PG5`, and `215 mm` helix clear | Yes |
| G7 · Physical prototype | Bench tests **B1–B5** | Not started | Pending |

## Kaizen / *Soikufu* suggestions from Opus `v0.22` Brief 1

1. **`check-layout --set field=value` override:** avoids throwaway scripts during layout searches *(Orchestrator rec: **Accept**)*.
2. **Sort `slack` by tightest margin / `--tightest N`:** surfaces `0.0` limits first *(Orchestrator rec: **Accept**)*.
3. **Move `SLEEVE`, `HEAD_LOW`, and `cheek_low` into `params.py`:** lets `check-layout` check journal, turret, and Bin-1 margins in pure Python *(Orchestrator rec: **Accept**)*.
4. **`snap --flap 0` meaning "all at rest":** matches viewer URL semantics *(Orchestrator rec: **Accept**)*.
5. **Per-test timing diff against last release:** *Orchestrator rec: **Reject / low ROI*** (`pytest --durations=10` already pinpoints slow tests natively).

## Next steps

1. Owner review of the live `v0.22` `viewer.html` (and confirm whether to keep Y-diverter `v0.22` as the Phase-1 baseline).
2. Confirm triage of Kaizen items `#1–#4` (and `tinysorter-cad search`) before opening Phase 2 (`PG5` access/cooling + `flap_1` servo hard stop + shelf hubs) or another Phase-1 concept sweep.
