# Deferred Backlog · tinysorter (by phase)

Ideas, DFM details, and fabrication items intentionally **kept out of Phase-1 schematic CAD (`v0.22`)** so concept review stays free of cognitive dilution. The complete previous Phase-3 implementation remains permanently recoverable from git tag **`v0.19`**.

Promote an item from this list into `cad/` **only** after the owner and orchestrator explicitly open its target phase gate.

## Phase 2 · Structural & kinematic architecture

- **`6 mm` birch shelf stiffness & hub clamping:** underneath `r = 58 mm` printed `shelf_hub` flange (integrated on `bottom_journal`), `6 × M5 × 20` bolts, top `shelf_clamp_ring` (see [Research 05](research/05-desktop-compact-feasibility-and-review-findings.md) §5; ~`9×` lower washer bearing stress vs hanging `3 mm` birch).
- **Isostatic bearing seating:** `6204-ZZ` / `6204-2RS` fixed axially at the bottom bearing, floating axially in the upper bearing, integrated `index_sensor` mounting ear on `bottom_bearing_housing`.
- **`mini_helical` real drive & roller mechanics:** `79T`/`20T` module-2 `20°` involute gear mesh (`contact_ratio = 1.69`), `3 × 608` roller bearings, lift-off cradle loads, flip-to-empty `45°` flight wall.
- **`C3` stand stiffness & adjustable drop:** T-panel birch stand supporting `80 mm` default drop and `100 mm` **B1** fallback.
- **Core-mounted `PG5` access, mounting & cooling (`v0.21–v0.22`):** `nema17_pg5` sits enclosed in `upper_mount` flush under `feeder_plate`, dipping `17 mm` inside the `Ø84 mm` hollow core (`5 mm` journal-to-`shelf_1` clearance on `3lvl`); design bolt access, ventilation slots, and removal without dismantling `C4` `[E]`.
- **Y-diverter `flap_1` direct-drive servo & end-stop (`v0.22`):** `90°` swing puts `MG995` directly on the hinge with no mechanical hard stop (and takes L2/L3 drop impacts); evaluate physical stops or return/centering behavior in Phase 2 `[E]`.

## Phase 3 · DFM, fasteners & fabrication

- **Preferred fastener palette + explicit justified exceptions:** stock `M3`/`M5`/`M8` only, zero heat-set inserts, zero tapped/drilled aluminum, zero modeled helical threads, zero wood countersinks; non-palette lengths allowed only with a declared 1-line engineering rationale surfaced in G6 review.
- **Laser-cut fabrication & DXFs:** `<= 400 × 300 mm` bed nesting, kerf compensation, `calibration_6mm.dxf` coupon, folded corrugated cardboard DXF flat patterns (`bin_*_cardboard.dxf`), zero laser-cut PVC.
- **Bin retention:** press-fit PETG `bin_clip` stops (`clip_fit = 0.05 mm`) with smooth cardboard bin floors (recoverable from `v0.19`).
- **Electronics bay hardware:** `4`-board birch PSU cradle (zero zip ties, `psu_cuts == 0`), printed `switch_guard` and `buck_clip`, Neutrik D-type panel-mount `USB-C` feedthrough (documented `1.71 mm` ligament exception to the `2.0 mm` wood rule), `KCD1` `24 V` master switch, `24 → 6 V` servo buck, wire-tie slots outside the drum.
- **Chute fabrication:** 2-piece bolted split shell (`chute_top` + `chute_lower`) on both presets, `40 mm` outer-wall print-foot skirt on `desktop_2lvl` so the ramp edge never prints in mid-air, `45°` `-Y` flange corner chamfer (`FLANGE_CORNER = 66 mm`), nut pockets & straight hex-key access, `0 mm²` unsupported overhang checks, `min_wall >= 1.1 mm` *(watch items: `0.87 mm` nose spot over `flap_2` from `v0.21`; `0.56 mm` edge sample right at the `2 mm` L1 lip edge from `v0.22`)*.
- **`C4` base-ring overhang over the `138 × 164 mm` mouth (`v0.22`):** ~25% of `C4`'s circular base ring stands over the flared plate opening; secure around the remaining 75% and/or add an integrated support pad on the chute rim `[C]`.
- **Bill of materials & thumbnails:** `bom.py`, `bom.html`, `thumbs.py`, EU pack pricing & `?focus=` deep links (with tightened `bin_.*cardboard` / `birch_6mm_\d+` regexes from `v0.19` commit `69ce900`).

## Phase 4 · Prototype & bench validation (`B1–B5`)

- **Bench tests `B1–B5`** ([ADR 0003](adr/0003-desktop-compact-architecture.md)): `1×15` & `5×11` through unmodified V2 `C3 → C4` at `80/100 mm` (`v0.22` raises `C4` travel to `215°`, straight-down drop to `Ø90.45 mm`, and geometric yaw spans to `116°` for `1×15` & `83°` for `5×11`; validate real nose-first exit), `mini_helical` metering, cardboard bin bounce & mikado capacity, `1080p`/`2K` vs `4K` camera on `C4`, `PG5` indexing & backlash.
- **Real vendor quotes & headline cost:** keep headline EUR build-cost totals omitted from `README.md` until `[M]` quotes, shipping, and laser-cutting prices are measured.
- **Firmware notes:** `5.18:1` real StepperOnline `PG5` ratio (not `5.0:1`), optical index pulse at `60°`, bin 1 angles **`−3° / 4.5° / 8.25°`** (`3lvl`) and **`−3° / 8.25°`** (`2lvl`), and **microstepping required on drum axis** (`v0.22` L1 cheek margin leaves `~0.3°` stop tolerance vs `0.36°` full step `[C]`).
- **Optional upgrades (deferred):** dedicated status OLED (`2–7 €` `[E]`) for laptop-free demos; Motedis internal brackets (`Innenwinkel` slot 6).

## Tooling & workflow backlog (Kaizen)

- **Shipped in `v0.22`:** `slack` dict in `tinysorter-cad check-layout`.
- **Multi-view `snap`** (`v0.21` Brief 1 `#3b`): contact-sheet output in `tinysorter-cad snap` — parked until needed.
- **Maintained pure-Python layout optimizer (`tinysorter-cad search`)** (`v0.21` Brief 1 `#4` / Brief 2 `#1`): reusable search over chute, `C4`, `C3`, and helix poses replacing throwaway scripts *(recommended: **Accept** on the next geometry pass)*.
- **Chute thinnest-wall watch line in `report`** (`v0.21` Brief 2 `#4`): parked for Phase 3 (`min_wall >= 1.1 mm`; `0.87 mm` / `0.56 mm` spots already logged above).
- **Pending triage from `v0.22` Brief 1:** `check-layout --set field=value` (`#1`), sort `slack` / `--tightest N` (`#2`), move `SLEEVE`/`HEAD_LOW`/`cheek_low` into `params.py` (`#3`), `snap --flap 0` (`#4`) *(orchestrator rec: **Accept** all four)*.
