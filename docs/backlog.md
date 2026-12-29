# Deferred Backlog · tinysorter (by phase)

Ideas, DFM details, and fabrication items intentionally **kept out of Phase-1 schematic CAD (`v0.24`)** so concept review stays free of cognitive dilution. The complete previous Phase-3 implementation remains permanently recoverable from git tag **`v0.19`**.

Promote an item from this list into `cad/` **only** after the owner and orchestrator explicitly open its target phase gate.

## Phase 2 · Structural & kinematic architecture

- **`6 mm` birch shelf stiffness & hub clamping:** underneath `r = 58 mm` printed `shelf_hub` flange (integrated on `bottom_journal`), `6 × M5 × 20` bolts, top `shelf_clamp_ring` (see [Research 05](research/05-desktop-compact-feasibility-and-review-findings.md) §5; ~`9×` lower washer bearing stress vs hanging `3 mm` birch).
- **Isostatic bearing seating:** `6204-ZZ` / `6204-2RS` fixed axially at the bottom bearing, floating axially in the upper bearing, integrated `index_sensor` mounting ear on `bottom_bearing_housing`.
- **`mini_helical` real drive & roller mechanics:** `79T`/`20T` module-2 `20°` involute gear mesh (`contact_ratio = 1.69`), `3 × 608` roller bearings, lift-off cradle loads, flip-to-empty `45°` flight wall.
- **`C3` stand stiffness & adjustable drop:** T-panel birch stand supporting `80 mm` default drop and `100 mm` **B1** fallback.
- **Core-mounted `PG5` access, mounting & cooling (`v0.21–v0.24`):** `nema17_pg5` sits enclosed in `upper_mount` flush under `feeder_plate`, now clearing **`7 / 6 mm` above the Level-1 bins** on `v0.24` (`29 / 34 mm` journal-to-`shelf_1` clearance); design bolt access, ventilation slots, and removal without dismantling `C4` `[E]`.
- **Redesigned compact `< 220 mm` `C3` / `C4` motor brackets (`v0.24`):** V2's stock `256 mm` `nema-bracket` exceeds `220 mm` beds and puts `C4_nema17` directly over the chute mouth (`−46.6°`); design `< 220 mm` brackets keeping V2 `stator` + `rotor` untouched (`C3_nema17` under `C3` at `r = 55 mm`, `C4_nema17` above the plate at `+165°` / `141.4 mm`, checking `0.4 mm` stator↔motor clearance) `[C]/[E]`.
- **Y-diverter `flap_1` direct-drive servo, end-stop & `1.2 mm` open slit (`v0.22–v0.24`):** `92°` swing puts `MG995` directly on the hinge with no mechanical hard stop (and takes L2/L3 drop impacts); with `v0.24`'s `0`-step flat vertical back wall, open `flap_1` leaves a straight **`1.20 mm` vertical slit** (blocks LEGO, passes dust; validate `tip_gap` against print warp) `[E]`.

## Phase 3 · DFM, fasteners & fabrication

- **Preferred fastener palette + explicit justified exceptions:** stock `M3`/`M5`/`M8` only, zero heat-set inserts, zero tapped/drilled aluminum, zero modeled helical threads, zero wood countersinks; non-palette lengths allowed only with a declared 1-line engineering rationale surfaced in G6 review.
- **Laser-cut fabrication & DXFs:** spacious `v0.24` plates cut in **2 halves (`<= 600 × 500 mm`, `323 / 297 × 480 mm`)** on standard FabLab beds or **4 quadrants (`<= 400 × 300 mm`, `<= 323 × 240 mm` + `90°` `215 × 215 mm` shelves aligned with `8/12/16` bin walls)** on hobby beds; kerf compensation, `calibration_6mm.dxf` coupon, folded corrugated cardboard DXF flat patterns (`bin_*_cardboard.dxf`), zero laser-cut PVC.
- **Bin retention:** press-fit PETG `bin_clip` stops (`clip_fit = 0.05 mm`) with smooth cardboard bin floors (recoverable from `v0.19`).
- **Electronics bay hardware:** `4`-board birch PSU cradle (zero zip ties, `psu_cuts == 0`), printed `switch_guard` and `buck_clip`, Neutrik D-type panel-mount `USB-C` feedthrough (documented `1.71 mm` ligament exception to the `2.0 mm` wood rule), `KCD1` `24 V` master switch, `24 → 6 V` servo buck, wire-tie slots outside the drum.
- **Chute fabrication:** 2-piece bolted split shell (`chute_top` + `chute_lower`) on both presets, `40 mm` outer-wall print-foot skirt on `desktop_2lvl` so the ramp edge never prints in mid-air, `45°` `-Y` flange corner chamfer (`FLANGE_CORNER = 66 mm`), nut pockets & straight hex-key access, `0 mm²` unsupported overhang checks, `min_wall >= 1.1 mm` *(watch items: `0.547 mm` edge sample at the L1 lip corner from `v0.24`; `0.825 mm` at the slanted end of `flap_2` from `v0.23`; `0.87 mm` nose spot over `flap_2` from `v0.21`)*.
- **`C4` base-ring overhang over the `158 × 150 mm` mouth (`v0.24`):** part of `C4`'s circular base ring (on both sides of its exit) stands over the plate opening; secure around the remaining rim and/or add an integrated support pad on the chute rim `[C]`.
- **`C4_nema17` stator clearance (`v0.24`):** `0.4 mm` between `C4_nema17` and the stator wall at the stock `141.4 mm` gear radius (`+165°`); add a few mm clearance if switching to a custom belt/pinion ratio in Phase 3 `[C]`.
- **Bill of materials & thumbnails:** `bom.py`, `bom.html`, `thumbs.py`, EU pack pricing & `?focus=` deep links (with tightened `bin_.*cardboard` / `birch_6mm_\d+` regexes from `v0.19` commit `69ce900`).

## Phase 4 · Prototype & bench validation (`B1–B5`)

- **Bench tests `B1–B5`** ([ADR 0003](adr/0003-desktop-compact-architecture.md)): `1×15` & `5×11` through unmodified V2 `C3 → C4` at `80/100 mm` (`v0.24` gives `C3` travel `290.15°`, `C4` travel `245°`, `22.8%` `C4` mouth blockage, straight-down drop `Ø121.3 mm`, `180° / 180°` yaw spans past `C4` and `90°` in throat, and all-angle `0°–90°` `1×15` Bin-1 fit `6.05 mm` min with `4.76 / 4.77 mm` live landings and `~2 mm` cheek clearance on tangent exit; validate real nose-first exit, tumbling, and bounce), `mini_helical` metering, cardboard bin bounce & mikado capacity, `1080p`/`2K` vs `4K` camera on `C4`, `PG5` indexing & backlash.
- **Real vendor quotes & headline cost:** keep headline EUR build-cost totals omitted from `README.md` until `[M]` quotes, shipping, and laser-cutting prices are measured.
- **Firmware notes:** `5.18:1` real StepperOnline `PG5` ratio (not `5.0:1`), optical index pulse at `60°`, bin 1 angles **`−17.5° / −10° / −6.25°`** (`3lvl`) and **`−17.5° / −6.25°`** (`2lvl`), and `v0.24` L1 cheek slack is **`1.60°`** (`> 4×` a `0.36°` full step `[C]`, though microstepping remains good practice for smooth motion).
- **Optional upgrades (deferred):** dedicated status OLED (`2–7 €` `[E]`) for laptop-free demos; Motedis internal brackets (`Innenwinkel` slot 6).

## Tooling & workflow backlog (Kaizen)

- **Shipped in `v0.22`:** `slack` dict in `tinysorter-cad check-layout`.
- **Shipped in `v0.24`:** pure-Python `flat_yaw` spot self-check (`v0.23` `#4`), full-group `helix_bounds` incl. motor & cradle (`v0.23` `#5`), `c4_mouth_blocked_pct` in `check-layout`, median-of-3 warm pytest budget & release `version`-bump policy in `AGENTS.md` (`v0.24` `#3`/`#4`).
- **Multi-view / multi-pose `snap`** (`v0.21` Brief 1 `#3b`, `v0.23` Brief 1 `#6`): contact-sheet / closed-and-open side-by-side output in `tinysorter-cad snap` — parked until needed.
- **Maintained pure-Python layout optimizer (`tinysorter-cad search`)** (`v0.21` Brief 1 `#4` / Brief 2 `#1`, `v0.23` Brief 1 `#2`): reusable search over chute, `C4`, `C3`, and helix poses replacing throwaway scripts (**Accepted** — queued for next tooling pass).
- **Chute thinnest-wall watch line in `report`** (`v0.21` Brief 2 `#4`): parked for Phase 3 (`min_wall >= 1.1 mm`; `0.547 mm` / `0.825 mm` / `0.87 mm` spots already logged above).
- **Pending from `v0.22` Brief 1:** `check-layout --set field=value` (`#1`, echoed in `v0.23` `#3` — **Accepted**), sort `slack` / `--tightest N` (`#2`), move `SLEEVE`/`HEAD_LOW`/`cheek_low` into `params.py` (`#3`), `snap --flap 0` (`#4`) *(all four **Accepted** for next tooling pass)*.
- **Triaged from `v0.23` Brief 1:**
  - **Relative speed budget (`#1`):** **Superseded / refined in `v0.24`** — hard `<= 10 s` cap kept, evaluated as median of 3 solo warm runs.
- **Triaged from `v0.24` Brief 1:**
  - **Gate runner command (`#1`):** **Parked** (manual parallel/solo command chain is simple enough for now; revisit if release cycles grow).
  - **Beam-to-cheek clearance in `check-layout` (`#2`):** **Accepted** (high ROI — tracks the tight `~2 mm` tangent-exit gap numerically).
  - **Warm budget as median of 3–5 solo runs (`#3`):** **Accepted** (updated in `AGENTS.md` §3).
  - **Allow 1-line `version` bump in `pyproject.toml` in release briefs (`#4`):** **Accepted** (updated in `AGENTS.md` §2).
  - **Add `.gitattributes` with `eol=lf` (`#5`):** **Accepted** (queued for next tooling/hygiene pass).
