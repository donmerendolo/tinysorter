# Deferred Backlog · tinysorter (by phase)

Ideas, DFM details, and fabrication items intentionally **kept out of Phase-1 schematic CAD (`v0.23`)** so concept review stays free of cognitive dilution. The complete previous Phase-3 implementation remains permanently recoverable from git tag **`v0.19`**.

Promote an item from this list into `cad/` **only** after the owner and orchestrator explicitly open its target phase gate.

## Phase 2 · Structural & kinematic architecture

- **`6 mm` birch shelf stiffness & hub clamping:** underneath `r = 58 mm` printed `shelf_hub` flange (integrated on `bottom_journal`), `6 × M5 × 20` bolts, top `shelf_clamp_ring` (see [Research 05](research/05-desktop-compact-feasibility-and-review-findings.md) §5; ~`9×` lower washer bearing stress vs hanging `3 mm` birch).
- **Isostatic bearing seating:** `6204-ZZ` / `6204-2RS` fixed axially at the bottom bearing, floating axially in the upper bearing, integrated `index_sensor` mounting ear on `bottom_bearing_housing`.
- **`mini_helical` real drive & roller mechanics:** `79T`/`20T` module-2 `20°` involute gear mesh (`contact_ratio = 1.69`), `3 × 608` roller bearings, lift-off cradle loads, flip-to-empty `45°` flight wall.
- **`C3` stand stiffness & adjustable drop:** T-panel birch stand supporting `80 mm` default drop and `100 mm` **B1** fallback.
- **Core-mounted `PG5` access, mounting & cooling (`v0.21–v0.23`):** `nema17_pg5` sits enclosed in `upper_mount` flush under `feeder_plate`, dipping `7 / 8 mm` inside the `Ø84 mm` hollow core (`15 / 20 mm` journal-to-`shelf_1` clearance); design bolt access, ventilation slots, and removal without dismantling `C4` `[E]`.
- **Y-diverter `flap_1` direct-drive servo & end-stop (`v0.22–v0.23`):** `92°` swing puts `MG995` directly on the hinge with no mechanical hard stop (and takes L2/L3 drop impacts); evaluate physical stops or return/centering behavior in Phase 2 `[E]`.

## Phase 3 · DFM, fasteners & fabrication

- **Preferred fastener palette + explicit justified exceptions:** stock `M3`/`M5`/`M8` only, zero heat-set inserts, zero tapped/drilled aluminum, zero modeled helical threads, zero wood countersinks; non-palette lengths allowed only with a declared 1-line engineering rationale surfaced in G6 review.
- **Laser-cut fabrication & DXFs:** `<= 400 × 300 mm` bed nesting, kerf compensation, `calibration_6mm.dxf` coupon, folded corrugated cardboard DXF flat patterns (`bin_*_cardboard.dxf`), zero laser-cut PVC.
- **Bin retention:** press-fit PETG `bin_clip` stops (`clip_fit = 0.05 mm`) with smooth cardboard bin floors (recoverable from `v0.19`).
- **Electronics bay hardware:** `4`-board birch PSU cradle (zero zip ties, `psu_cuts == 0`), printed `switch_guard` and `buck_clip`, Neutrik D-type panel-mount `USB-C` feedthrough (documented `1.71 mm` ligament exception to the `2.0 mm` wood rule), `KCD1` `24 V` master switch, `24 → 6 V` servo buck, wire-tie slots outside the drum.
- **Chute fabrication:** 2-piece bolted split shell (`chute_top` + `chute_lower`) on both presets, `40 mm` outer-wall print-foot skirt on `desktop_2lvl` so the ramp edge never prints in mid-air, `45°` `-Y` flange corner chamfer (`FLANGE_CORNER = 66 mm`), nut pockets & straight hex-key access, `0 mm²` unsupported overhang checks, `min_wall >= 1.1 mm` *(watch items: `0.534 mm` edge sample at the L1 lip corner and `0.825 mm` at the slanted end of `flap_2` from `v0.23`; `0.87 mm` nose spot over `flap_2` from `v0.21`)*.
- **`C4` base-ring overhang over the `129 × 145 mm` mouth (`v0.23`):** ~25% of `C4`'s circular base ring (including its exit) stands over the plate opening; secure around the remaining 75% and/or add an integrated support pad on the chute rim `[C]`.
- **Bill of materials & thumbnails:** `bom.py`, `bom.html`, `thumbs.py`, EU pack pricing & `?focus=` deep links (with tightened `bin_.*cardboard` / `birch_6mm_\d+` regexes from `v0.19` commit `69ce900`).

## Phase 4 · Prototype & bench validation (`B1–B5`)

- **Bench tests `B1–B5`** ([ADR 0003](adr/0003-desktop-compact-architecture.md)): `1×15` & `5×11` through unmodified V2 `C3 → C4` at `80/100 mm` (`v0.23` gives `C4` travel `212°`, straight-down drop `Ø79.13 mm`, geometric yaw spans `85°` for `1×15` & `56°` for `5×11` past `C4`, `65°` / `90°` in throat, and all-angle `0°–90°` `1×15` Bin-1 fit; validate real nose-first exit, tumbling, and bounce), `mini_helical` metering, cardboard bin bounce & mikado capacity, `1080p`/`2K` vs `4K` camera on `C4`, `PG5` indexing & backlash.
- **Real vendor quotes & headline cost:** keep headline EUR build-cost totals omitted from `README.md` until `[M]` quotes, shipping, and laser-cutting prices are measured.
- **Firmware notes:** `5.18:1` real StepperOnline `PG5` ratio (not `5.0:1`), optical index pulse at `60°`, bin 1 angles **`−7° / 8° / 11.75°`** (`3lvl`) and **`−7° / 11.75°`** (`2lvl`), and `v0.23` L1 cheek slack is **`1.62°`** (`> 4×` a `0.36°` full step `[C]`, though microstepping remains good practice for smooth motion).
- **Optional upgrades (deferred):** dedicated status OLED (`2–7 €` `[E]`) for laptop-free demos; Motedis internal brackets (`Innenwinkel` slot 6).

## Tooling & workflow backlog (Kaizen)

- **Shipped in `v0.22`:** `slack` dict in `tinysorter-cad check-layout`.
- **Multi-view / multi-pose `snap`** (`v0.21` Brief 1 `#3b`, `v0.23` Brief 1 `#6`): contact-sheet / closed-and-open side-by-side output in `tinysorter-cad snap` — parked until needed.
- **Maintained pure-Python layout optimizer (`tinysorter-cad search`)** (`v0.21` Brief 1 `#4` / Brief 2 `#1`, `v0.23` Brief 1 `#2`): reusable search over chute, `C4`, `C3`, and helix poses replacing throwaway scripts (**Accepted** — queued for next tooling pass).
- **Chute thinnest-wall watch line in `report`** (`v0.21` Brief 2 `#4`): parked for Phase 3 (`min_wall >= 1.1 mm`; `0.534 mm` / `0.825 mm` / `0.87 mm` spots already logged above).
- **Pending from `v0.22` Brief 1:** `check-layout --set field=value` (`#1`, echoed in `v0.23` `#3` — **Accepted**), sort `slack` / `--tightest N` (`#2`), move `SLEEVE`/`HEAD_LOW`/`cheek_low` into `params.py` (`#3`), `snap --flap 0` (`#4`) *(all four **Accepted** for next tooling pass)*.
- **Triaged from `v0.23` Brief 1:**
  - **Pure-Python re-check of every reported `flat_yaw` spot (`#4`):** **Accepted** (high ROI — would have caught the `v0.22` tie bug immediately).
  - **Include helix motor & cradle stand in `helix_bounds` (`#5`):** **Accepted** (high ROI — closes a real footprint blind spot between `check-layout` and CAD).
  - **Relative speed budget (`#1`):** **Parked** (keep the hard `<= 10 s` solo budget in `AGENTS.md` to catch real regressions like `_flat_base`, while noting background load sensitivity).
