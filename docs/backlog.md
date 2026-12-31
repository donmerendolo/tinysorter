# Deferred Backlog · tinysorter (by phase)

Ideas, DFM details, and fabrication items intentionally **kept out of schematic CAD (`v0.29` Phase 2 `B1/B2` feeder bench + Phase 1 frame/drum/chute)** so concept review stays free of cognitive dilution. The complete previous Phase-3 implementation remains permanently recoverable from git tag **`v0.19`**.

Promote an item from this list into `cad/` **only** after the owner and orchestrator explicitly open its target phase gate.

## Phase 2 · Structural & kinematic architecture

- **`6 mm` birch shelf stiffness & hub clamping:** underneath `r = 58 mm` printed `shelf_hub` flange (integrated on `bottom_journal`), `6 × M5 × 20` bolts, top `shelf_clamp_ring` (see [Research 05](research/05-desktop-compact-feasibility-and-review-findings.md) §5; ~`9×` lower washer bearing stress vs hanging `3 mm` birch).
- **Isostatic bearing seating & upper homing fork (`v0.27`):** `6204-ZZ` / `6204-2RS` fixed axially at the symmetric passive bottom bearing (`LOWER_MOUNT = (−28, 28, 28)`, zero lower wiring); downward-facing `index_sensor` optical fork hangs from `upper_mount` (`r <= 36 mm`, `8.44 mm` clear of `bin_L1_1`, `53.0 mm` above `shelf`) reading a square-keyed `top_journal` flag (`FLAG_R = 29.5 mm`, `60°` pulse).
- **`mini_helical` real drive & roller mechanics:** **Shipped in `v0.29`** (`79T`/`20T` module-2 `20°` involute gear mesh, `contact_ratio = 1.690`, `3 × 608` roller bearings, rear `45°` thrust cone, 4-board tabbed `6 mm` birch cradle; lift-off load and flip-to-empty validated physically in **B2**).
- **`C3` stand stiffness & adjustable drop:** **Shipped in `v0.29`** (`3`-trestle cross-lapped `6 mm` birch `c3_stand` supporting `80 mm` default drop and `100 mm` **B1** fallback).
- **Core-mounted `PG5` access, mounting & cooling (`v0.21–v0.26`):** `nema17_pg5` sits enclosed in `upper_mount` flush under `feeder_plate`, clearing **`22 mm`** vertically above the Level-1 bins on `v0.26` (`44 / 50 mm` journal-to-`shelf_1` clearance); design bolt access, ventilation slots, and removal without dismantling `C4` `[E]`.
- **Redesigned compact `< 215 mm` `C3` / `C4` motor brackets:** **Shipped in `v0.29`** (`bracket_spider` + `bracket_motor_arm`, `0 mm²` overhang, routed through V2's real `224°–264°` skirt cutout with `MOTOR_FACE = 34.752 mm`; `C3 = (−46.0°, 0.0°)`, `C4 = (−53.0°, −17.0°)` with `2.38 mm` boss and `2.02 mm` stator clearance, `5.25 / 25.25 mm` below `C3_stator`; fastener hardware and **B1** stiffness check remain open).
- **Y-diverter `flap_1` direct-drive servo, end-stop & `1.2 mm` open slit (`v0.22–v0.26`):** `92°` swing puts `MG995` directly on the hinge with no mechanical hard stop (and takes L2/L3 drop impacts); `flap_1` is `101.35 mm` on `v0.26`, and with the `0`-step flat vertical back wall, open `flap_1` leaves a straight **`1.20 mm` vertical slit** (blocks LEGO, passes dust; validate `tip_gap` against print warp) `[E]`.

## Phase 3 · DFM, fasteners & fabrication

- **Preferred fastener palette + explicit justified exceptions:** stock `M3`/`M5`/`M8` only, zero heat-set inserts, zero tapped/drilled aluminum, zero modeled helical threads, zero wood countersinks; non-palette lengths allowed only with a declared 1-line engineering rationale surfaced in G6 review.
- **Laser-cut fabrication & DXFs:** `v0.28` plates cut in **2 halves (`278 / 328 × 512 mm`, `512 mm` exceeds `500 mm` depth cap without rotation)** or **4 quadrants (`<= 328 × 256 mm` <= `400 × 300 mm` hobby beds, plus `90°` `215 × 215 mm` shelves aligned with `8/12/16` bin walls)**; kerf compensation, `calibration_6mm.dxf` coupon, folded corrugated cardboard DXF flat patterns (`bin_*_cardboard.dxf`), zero laser-cut PVC.
- **Bin retention:** press-fit PETG `bin_clip` stops (`clip_fit = 0.05 mm`) with smooth cardboard bin floors (recoverable from `v0.19`).
- **Electronics bay hardware:** **closed-lid top-deck enclosure** in `(−X, −Y)` (`120 × 210 × 58 mm`, mandatory lid against LEGO spilled while loading `mini_helical`), `24 × 16 mm` under-electronics low-voltage grommet (`24 V` DC, `PG5`, upper `index_sensor`, 1–2 chute servos), `4`-board birch upright `−X` rear-left PSU cradle (desk-level AC exit, single DC lead up `−X` post, zero zip ties, `psu_cuts == 0`), printed `switch_guard` and `buck_clip`, Neutrik D-type panel-mount `USB-C` feedthrough (documented `1.71 mm` ligament exception to the `2.0 mm` wood rule), `KCD1` `24 V` master switch, `24 → 6 V` servo buck, wire-tie slots outside the drum.
- **Chute fabrication:** 2-piece bolted split shell (`chute_top` + `chute_lower`) on both presets with widened **`84 / 60 mm`** L2/L3 outlets (`184.0 / [106.5×90.0×207.5] mm` on `3lvl`, `190.0 / [77.2×66.0×58.5] mm` on `2lvl`; `5×7` frames gain `16.5 mm` width margin in L2), `40 mm` outer-wall print-foot skirt on `desktop_2lvl` so the ramp edge never prints in mid-air, `45°` `-Y` flange corner chamfer (`FLANGE_CORNER = 66 mm`), nut pockets & straight hex-key access, `0 mm²` unsupported overhang checks, `min_wall >= 1.1 mm` *(watch items: `0.5 mm` edge sample at the L1 lip corners noted in `v0.24–v0.27`; `0.825 mm` at the slanted end of `flap_2` from `v0.23`; `0.87 mm` nose spot over `flap_2` from `v0.21`)*.
- **`C4` base-ring overhang & `10 mm` `mouth_support` strip over the `169.7 × 163.3 mm` opening (`v0.24–v0.26`):** part of `C4`'s circular base ring (on both sides of its exit) stands over the plate opening, supported on `+Y` by a `10.0 mm` strip of `feeder_plate`; verify rim/strip stiffness when adding Phase-3 `C4` fasteners `[C]`.
- **`C4_nema17` stator clearance (`v0.24–v0.28`):** `0.4 mm` between `C4_nema17` and `C4`'s stator wall at the stock `141.4 mm` gear radius (`+253°`); add a few mm clearance if switching to a custom belt/pinion ratio in Phase 3 `[C]`.
- **Bill of materials & thumbnails:** `bom.py`, `bom.html`, `thumbs.py`, EU pack pricing & `?focus=` deep links (with tightened `bin_.*cardboard` / `birch_6mm_\d+` regexes from `v0.19` commit `69ce900`).

## Phase 4 · Prototype & bench validation (`B1–B5`)

- **Bench tests `B1–B5`** ([ADR 0003](adr/0003-desktop-compact-architecture.md)): `1×15` & `5×11` through unmodified V2 `C3 → C4` at `80/100 mm` (`v0.28` gives `C3` travel `260.8°`, `C4` travel `268.0°`, `21.4%` `C4` mouth blockage, straight-down drop `Ø125.66 mm`, `180° / 180°` yaw spans past `C4` and `90°` in throat, **`0°` skew** radial `1×15` landing **`14.64 mm`** with **`43.51 mm`** cheek clearance, crosswise `−Y` flare entry **`3.07 mm`** / landing `4.77 mm` / cheek `3.50 mm`, all-angle `0°–90°` Bin-1 fit `6.05 mm` min; validate real radial exit, `1.5 mm` flat-beam-to-visor clearance, tumbling, and bounce), `mini_helical` metering, cardboard bin bounce & real **drop-zone center** (moves L1 drop-cone payload by `~15%`), `1080p`/`2K` vs `4K` camera on `C4`, `PG5` indexing & backlash.
- **Real vendor quotes & headline cost:** keep headline EUR build-cost totals omitted from `README.md` until `[M]` quotes, shipping, and laser-cutting prices are measured.
- **Firmware notes:** `5.18:1` real StepperOnline `PG5` ratio (now matches `params.py`), optical index pulse at `60°`, bin 1 angles **`−22.5° / −15.0° / −11.25°`** (`3lvl`) and **`−22.5° / −11.25°`** (`2lvl`), and `v0.26` L1 cheek slack is **`1.60°`** (`> 4.6×` a **`0.3475°`** full step `[C]`, though microstepping remains good practice for smooth motion).
- **Optional upgrades (deferred):** dedicated status OLED (`2–7 €` `[E]`) for laptop-free demos; Motedis internal brackets (`Innenwinkel` slot 6).

## Tooling & workflow backlog (Kaizen)

- **Shipped in `v0.22`:** `slack` dict in `tinysorter-cad check-layout`.
- **Shipped in `v0.24`:** pure-Python `flat_yaw` spot self-check (`v0.23` `#4`), full-group `helix_bounds` incl. motor & cradle (`v0.23` `#5`), `c4_mouth_blocked_pct` in `check-layout`, median-of-3 warm pytest budget & release `version`-bump policy in `AGENTS.md` (`v0.24` `#3`/`#4`).
- **Shipped in `v0.25`:** pure-Python `beam_to_cheek_mm` / `beam_to_cheek_across_mm` in `check-layout` (`v0.24` `#2`, verified in `test_layout_checker_matches_cad`), plus `LOW_FRONT`/`HOOD_OUT`/`LEAN_IN`/`cheek_low`/`cheek_face` moved into `params.py` (partial `v0.22` `#3`).
- **Multi-view / multi-pose `snap`** (`v0.21` Brief 1 `#3b`, `v0.23` Brief 1 `#6`): contact-sheet / closed-and-open side-by-side output in `tinysorter-cad snap` — parked until needed.
- **Shipped in `v0.29` Kaizen pass:** `inspect --dfm [--rot rx,ry,rz]` (print/mesh/wall/overhang check in 1 JSON call), pure-Python `check-layout --set field=value` (`v0.22 #1` / `v0.23 #3`), one-command sequential `cad/scripts/gate.py` (promoted from `v0.24 #1` after concurrent VTK render + warm-timing pollution in `v0.29`), gitignored `cad/.scratch/`, and the **test speed philosophy** in `AGENTS.md` replacing the brittle hard `10 s` ceiling.
- **Maintained pure-Python layout optimizer (`tinysorter-cad search`)** (`v0.21` Brief 1 `#4` / Brief 2 `#1`, `v0.23` Brief 1 `#2`, `v0.25` Brief 1 `#3`): **Parked** while the `v0.28` layout is frozen for Phase-2 prototyping (low ROI until a future layout redesign).
- **Chute thinnest-wall watch line in `report`** (`v0.21` Brief 2 `#4`): parked for Phase 3 (`min_wall >= 1.1 mm`; `0.5 mm` / `0.825 mm` / `0.87 mm` spots already logged above).
- **Pending from `v0.22` Brief 1:** sort `slack` / `--tightest N` (`#2`), move remaining `SLEEVE`/`HEAD_LOW` constants into `params.py` (`#3`), `snap --flap 0` (`#4`) *(all three **Accepted** for next tooling pass)*.
- **Triaged from `v0.23` Brief 1:**
  - **Relative speed budget (`#1`):** **Superseded in `v0.29` Kaizen pass** — replaced hard second ceiling with the delta-based **test speed philosophy** in `AGENTS.md` §3 (`--durations=10` once on `> +2 s` jump or `> 1.5 s` test; no opaque verdict caches or profiling spirals).
- **Triaged from `v0.24` Brief 1:**
  - **Gate runner command (`#1`):** **Shipped in `v0.29` Kaizen pass** (`cad/scripts/gate.py`).
  - **Beam-to-cheek clearance in `check-layout` (`#2`):** **Shipped in `v0.25`**.
  - **Warm budget as median of 3–5 solo runs (`#3`):** **Accepted** (updated in `AGENTS.md` §3).
  - **Allow 1-line `version` bump in `pyproject.toml` in release briefs (`#4`):** **Accepted** (updated in `AGENTS.md` §2).
  - **Add `.gitattributes` with `eol=lf` (`#5`):** **Accepted** (queued for next tooling/hygiene pass).
- **Triaged from `v0.25` Brief 1:**
  - **`helix_to_mouth` in `check-layout` (`#1`):** **Accepted** (queued — catches cradle-over-mouth poses before running OCCT).
  - **Pure-Python `helix_to_c4` clearance in `check-layout` (`#2`):** **Accepted** (queued — avoids throwaway search scripts).
  - **`tinysorter-cad search` (`#3`):** **Already Accepted** (queued above).
  - **Chute-relative drum-sweep test angles + auto worst-phase sampling (`#4`):** **Accepted** (queued — prevents missed cheek-bend dips like `19°`).
  - **Pitching `1×15` beam probe (`#5`):** **Parked** (Phase 4 / **B1** — flat path is the strict geometric upper bound; verify real tipping physically).
  - **Settle real drop-zone center in B1 trial (`#6`):** **Accepted (Phase 4 · B1/B3)** — shifts Level-1 drop-cone payload by `~15%`.
- **Triaged from post-`v0.28` non-cuboid spike (Astra 6.3 · `medium`):**
  - **Post-square convex hull as permanent desk-footprint definition (separate from foot-center tipping polygon and 3D `envelope_mm`):** **Accepted** (codified in `docs/agents/methodology.md` Rule 13; implement in `cad/` whenever a non-rectangular chassis is promoted).
