# Devlog 016 · CAD v0.16 zero-glue front-bolted enclosures, PSU birch cradle, top-deck cable saddles, through-bolted casters, smooth guard and commercial MODULES

Date: 2026-12-27. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 *(2 bounded briefs: Brief 1 through-bolted countersunk casters, smoothed motor bracket & commercial MODULES + Brief 2 zero-glue front-bolted tabbed enclosures, >=22 mm cable clearances, PSU cradle & top-deck saddles)*.

**Summary.** CAD `v0.16` closes nine workshop, electrical, mechanical, and code-architecture findings raised during human 3D-viewer inspection of `v0.15`: through-bolted flush `M5 × 16` caster plates (`8` identical plates, zero glue), a continuously curved integrated belt guard on `motor_bracket`, `17` commercial multi-solid products unified as `MODULES`, zero-glue shear-tabbed front-opening enclosures (`controller_box`, `opi_cover`, `servo_buck_cover`) with zero protruding fasteners, `≥ 22.0–22.4 mm` internal wiring clearance inside `controller_box`, a zero-glue `6 mm` birch PSU support cradle nested for free on `caster_plates_6mm.dxf` with `60.5 mm` DC bend space and 24 V distribution items, and `4 ×` top-deck `cable_tie_saddle`s guiding feeder wires into `WIRE_SLOT`. Independent verification: **`235 passed in 611.67s (0:10:11), 0 warnings`** (`113` core + `122` release), `report` exit `0`, **`28` DXFs** (`27/28` fit `400 × 300 mm`), `7` PNG review sheets visually inspected. Nothing has been physically built yet (`G7` pending).

## What changed in v0.16

1. **Through-bolted countersunk `caster_plates_6mm` (zero glue, `8` identical plates).** All eight corner plates are now identical (`9 × Ø5.5 mm` holes, zero `Ø11.5 mm` clearance holes, zero glue between upper and lower `6 mm` plates). `16 ×` flush `M5 × 16` countersunk T-slot screws (lower plate of each pair hand-countersunk to `Ø10 mm`) clamp both `6 mm` plates directly into the 2020 base beams (`1.7 mm` clear of the slot floor, `2.0 mm` of `2.7 mm` T-nut thread engagement; `M5 × 18`, `M5 × 20`, and `M5 × 22` all bottom out), saving `16 ×` M5 washers.
2. **Smoothed integrated `motor_bracket` belt guard.** Both `4.2 mm` vertical skirts now sweep continuously (`R40` outside, `R50` inside) into the side ribs flush with the plate edge, with rounded free vertical edges and root junctions (`151.5 g` / `152 g` in `report()`, `min_wall = 4.2 mm` in `report()` and **`4.19 mm`** on `2 mm` fine sampling — eliminating the `v0.15` `3.59 mm` local notch between the tensioner boss and leg). Preserves **`0 mm²` overhang**, `5.5 mm` clear of the `Ø600` bottom ring, `5.6–7.0 mm` belt clearance over `±9 mm` travel, and `133.8 mm` max dimension.
3. **Commercial indivisible products as `MODULES`.** Grouped `17` bought multi-solid products (`caster`, `as5600_module`, `C2_camera`, `C3_camera`, `C4_camera`, `power_supply`, `usb_hub`, `usb_panel_port`, `fan_4010_24v`, `buck_24v_5v`, `buck_servo_6v`, `mainboard_5axis`, `tmc2209`, `pca9685`, `skr_pico`, `orange_pi_5`, `mini_pc`) as single multi-color leaves in `viewer.html` via `core.MODULES`, `is_module()`, and `pieces()` (fasteners remain separate sibling nodes; the Lazy Susan remains split across `frame` and `drum` for kinematics). Removed `ROWS`, the `BODY` regex, `unit_row`, and the `caster_wheel`/`as5600_chip` duplicates from `bom.py` (`?focus=caster_frame` and `as5600_pcb` are now `caster` and `as5600_module`), and fixed a latent OpenCASCADE tessellation-cache bug in `thumbs.py` that broke `test_viewer_draws_every_part_where_the_cad_has_it[c1_c4]` when sharing a worker process.
4. **Zero-glue, shear-tabbed, front-opening enclosures (`controller_box`, `opi_cover`, `servo_buck_cover`).** Every cover wall keys with `3 mm` shear tabs into closed through-slots in `electronics_plate` or `servo_buck_mount`, pulls together with flush countersunk M3 screws and T-slot nuts, and uses **zero glue anywhere**. All three lids unbolt from the front (`4 × M3 × 12` on `controller_box_lid` and `opi_cover_lid`, `2 × M3 × 12` on `servo_buck_cover_lid`), with **`0 mm` nut/screw protrusion** outside any enclosure envelope (fixing the `v0.15` `1.7 mm` protruding M3 nut on `servo_buck_cover`). Both `test_chute_removes_without_loosening_the_frame` and `test_cuff_removes_without_loosening_the_frame` pass without touching `servo_buck`.
5. **Generous internal wiring clearances inside `controller_box` (`≥ 22 mm`).** Expanded `controller_box` to `191 × 192 × 50 mm` (`74 mm` clear of the `Ø360` drum) and raised all nine cable-entry notches from `9 mm` to **`17 mm`** high (vents stay `4 mm` finger-safe). Measured clearances: **`≥ 22.4 mm`** from every terminal/header face to box walls (eliminating `v0.15`'s `3.5 mm` `buck_24v_5v` clash, `14.1 mm` `PCA9685`, and `14.4 mm` mainboard squeeze), **`≥ 22.0 mm`** between facing boards on 5-axis, and **`≥ 25.0 mm`** header-to-header on dual `SKR Pico`. `electronics_plate_6mm.dxf` stays universal with **`≥ 6.25 mm`** birch ligaments everywhere outside the inherent `1.71 mm` Neutrik D-type cutout (**incompatible with `v0.15`**).
6. **Zero-glue `6 mm` birch PSU cradle (`psu_cradle`), relaxed DC/AC routing & 24 V BOM items.** Added a zero-glue `6 mm` birch ledge and two end cheeks keyed into closed slots of `electronics_plate`, nested for free on `caster_plates_6mm.dxf` (**still `28` DXFs, zero extra laser beds**) to carry the `~600 g` `Mean Well GST120A24` mechanically while zip ties retain it against the plate. Relocated `usb_hub` with its four USB-A ports facing downward (**`≥ 60 mm` clear**), giving **`60.5 mm`** past the rigid DC grommet tip (up from `32 mm`) plus zip-tie slots for a `Ø60 mm` coil of the `1.2 m` DC lead, and **`31 mm`** beside the IEC C14 inlet inside the frame for a **90° right-angle IEC C13 mains cord** (`e_mains`). Added **`e_din4_adapter`** (`3.00 €`, Power DIN 4-pin female to screw terminals) and **`e_wago_24v`** (`2 × 1.00 €`, WAGO 221-415 lever blocks for `+24 V` and `GND`) in `bom.py`.
7. **Top-deck cable management on `feeder_plate`.** Added **`4 ×` commercial `cable_tie_saddle`** on top of `feeder_plate` (`Z = 727`, flush `M3 × 16` from below with washer and nut on top) at `(125, −2, 35°)`, `(55, −28, 30°)`, `(−30, −95, 37°)`, and `(−150, −185, 25°)`, routing `C4`/`C3` → `C2` → `C1`/cradle leads cleanly around the `C2` stand wall into `WIRE_SLOT` (`−275, −210`) with zero clash against channels, `C1` fallback, `laptop_shelf`, `feeder_subplate`, or cartridge lift-off.

## BOM comparison (`v0.15 → v0.16`, `2+1`, `28` bins, `[E]`, `laptop_5axis` baseline)

All prices are estimates `[E]`. Certified external `24 V 120 W` PSU remains non-negotiable (`psu_cuts = 0`).

| | `c1_c4` v0.15 | `c1_c4` v0.16 | `stave_helical` v0.15 | `stave_helical` v0.16 |
|---|---:|---:|---:|---:|
| Exact count (`Used`) | `518.55 €` | **`524.56 €`** | `525.52 €` | **`531.53 €`** |
| With spares (`Order`) | `543.15 €` | **`548.23 €`** | `560.41 €` | **`566.74 €`** |
| EU packs and kits | `452.29 €` | **`458.30 €`** | `457.70 €` | **`462.89 €`** |
| With non-safety further cuts | `429.29 €` | **`435.30 €`** | `434.70 €` | **`439.89 €`** |
| Adult-only bench prototype *(never classroom)* | `411.29 €` | `417.30 €` | `416.70 €` | `421.89 €` |
| Fasteners used (incl. standoffs, saddles & washers) | `647` | `653` | `832` | `838` |
| Small hardware, `Used / Order` | `695 / 965` | `705 / 1005` | `897 / 1275` | `907 / 1310` |
| PLA / PETG (g) | `175 / 582` (`757`) | `175 / 584` (`759`) | `175 / 600` (`775`) | `175 / 603` (`778`) |
| `2020` extrusion (m) | `10.594` | `10.594` | `10.594` | `10.594` |
| `3 mm / 6 mm` laser beds (`400 × 300 mm`) | `39 / 4` | **`39 / 4`** (`2.113 / 0.570 m²` net; `4.68 / 0.84 m²` gross) | `43 / 11` | **`43 / 11`** (`2.342 / 0.811 m²` net; `5.16 / 1.68 m²` gross) |

- **Exact `+6.01 €` category delta (`v0.15 → v0.16`, both feeders):**
  - `Electronics`: **`+5.00 €`** (`117.00 → 122.00 €`: `e_din4_adapter` `3.00 €` + `e_wago_24v` `2.00 €`).
  - `Fasteners`: **`+0.98 €`** (`55.15 → 56.13 €` / `63.31 → 64.29 €`: front-bolted enclosures, `psu_cradle`, `4` top-deck saddles, net of `−16` removed caster M5 washers).
  - `Printed parts`: **`+0.03 €`** (`10.25 → 10.28 €` / `10.51 → 10.54 €`).
  - `Laser-cut sheets`: **`+0.00 €`** (`psu_cradle` nests on `caster_plates_6mm.dxf`).
- **`3+1` delta:** **`+32.87 €`** (unchanged).
- **Standalone electronics configuration deltas vs `laptop_5axis` `[E]`:** `opi_5axis = +190.48 €` (`sheets: opi_box_3mm`), `opi_dual_pico = +216.98 €` (`sheets: opi_box_3mm`), `minipc_5axis = +233.04 €` (`sheets: []`).

## Mass, CoG & tipping (`v0.15 → v0.16`, `tinysorter-cad report`)

| Metric | `c1_c4` v0.15 | `c1_c4` v0.16 | `stave_helical` v0.15 | `stave_helical` v0.16 |
|---|---:|---:|---:|---:|
| Empty mass (kg) | `23.83` | **`23.91`** | `24.74` | **`24.81`** |
| Empty CoG (mm) | `[2.5, −6.3, 480.9]` | **`[1.9, −6.7, 481.0]`** | `[7.5, −10.3, 490.7]` | **`[6.8, −10.7, 490.7]`** |
| Empty edge margin / push | `260.7 mm` / `49.5 N` | **`260.3 mm` / `49.5 N`** | `256.7 mm` / `54.6 N` | **`256.3 mm` / `54.6 N`** |
| Worst-column edge margin / push | `256.6 mm` / `49.9 N` | **`256.2 mm` / `50.0 N`** | `252.8 mm` / `55.0 N` | **`252.4 mm` / `55.1 N`** |
| Bounding box, with shelf (mm) | `[790.0, 660.0, 1232.0]` | **`[790.0, 660.0, 1232.0]`** | `[790.0, 660.0, 1141.8]` | **`[790.0, 660.0, 1141.8]`** |
| Bounding box, no electronics (mm) | `[682.0, 660.0, 1232.0]` | **`[682.0, 660.0, 1232.0]`** | `[682.0, 660.0, 1141.8]` | **`[682.0, 660.0, 1141.8]`** |

## Output file sizes (raw / gzip level 9)

| File | v0.15 raw | v0.16 raw | v0.16 gzip |
|---|---:|---:|---:|
| `viewer.html` | `5,135,721 B` | **`5,292,443 B`** | `1,725,783 B` |
| `bom.html` | `1,487,013 B` | **`1,491,268 B`** | `327,562 B` |
| `bom.json` | `122,154 B` | **`124,386 B`** | `20,639 B` |
| `index.html` | `6,557 B` | **`6,558 B`** | `1,893 B` |
| `tinysorter_c1_c4.glb` | `10,959,820 B` | **`11,352,800 B`** | `1,217,983 B` |
| `tinysorter_stave_helical.glb` | `15,833,536 B` | **`16,226,616 B`** | `1,924,692 B` |

## Deviations & before-building checks

1. **Caster screw length (`M5 × 16`, not `M5 × 20/22`):** flush countersunk `M5 × 16` screws clear the 2020 slot floor by `1.7 mm` with `2.0 mm` of `2.7 mm` T-nut thread engagement; `M5 × 18` already bottoms out by `0.3 mm`. Hand-countersink the four beam holes on the lower plate of each pair to `Ø10 mm` (sinking `0.7 mm` deeper engages the full T-nut).
2. **`3 mm` cover board ligaments (`3.02 mm`):** `electronics_plate_6mm.dxf` keeps **`≥ 6.25 mm`** wood ligaments everywhere except the inherent `1.71 mm` inside the Neutrik D-type cutout. The thin `3 mm` birch walls/lids of `controller_box`, `opi_cover`, and `servo_buck_cover` drop to **`3.02 mm`** between ventilation slats and T-slot nut pockets — handle gently during assembly.
3. **Plate & enclosure compatibility (`v0.15 → v0.16`):** `electronics_plate_6mm.dxf`, `electronics_box_3mm.dxf`, and `opi_box_3mm.dxf` changed substantially (closed shear-tab slots, wider box, relocated hub, `psu_cradle` slots); a `v0.15` plate does **not** fit `v0.16`. On `caster_plates_6mm.dxf`, the four upper plates from `v0.15` match `v0.16`, while the four lower plates are replaced.
4. **Assembly notes:** screw `servo_buck_cover` walls onto `servo_buck_mount` **before** bolting the mount to `chute_post`; use a short `2 mm` hex key to remove `controller_box_lid` inside the `74 mm` drum gap; leave ~`150 mm` slack on the `4010` fan lead so the front lid swings aside; use a 90° right-angle IEC C13 mains cord (`31 mm` clear inside the frame beside the C14 inlet).
5. **Renamed viewer focus IDs:** `?focus=caster_frame` → `?focus=caster` and `?focus=as5600_pcb` → `?focus=as5600_module`.
6. **G6 cleanup:** synced one stale `757 g → 759 g` print mass line in `cad/README.md`.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (`GST120A24-R7B` datasheet dimensions/mass/`1.2 m` DIN-4 R7B cable `[F]`; `[E]` tags on adapter/WAGO pricing) |
| G2 · Calculation | Passed (independent **`235 passed in 611.67s (0:10:11), 0 warnings`**, `113` core + `122` release, `report` exit `0`) |
| G3 · Disagreements | Passed (`M5 × 16` caster screw limit caught vs `M5 × 20/22` brief; `3.02 mm` cover ligaments and `v0.15` plate incompatibility documented) |
| G4 · Hygiene | Passed (`0` leaks, only approved `REPO_URL` in HTML, `bom.json` URL-free, `28` DXFs — `27/28` fit `400 × 300 mm`) |
| G5 · Reference intact | Passed (`6/6` `reference/` repos clean; `private/` `13` & `step/` `10` untouched) |
| G6 · Audit | Passed (`spawn` `4/4`, runtime deps `["build123d>=0.15.0"]` only, `psu_cuts=0`, `detail_electronics.png` + `detail_feeder_plate.png` + `detail_cartridge_and_drive.png` + `overview_stave_helical.png` + `tinysorter-v016.png` inspected, `cad/README.md` `759 g` synced) |
| G7 · Physical test | Pending |
