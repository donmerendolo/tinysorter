# Devlog 015 · CAD v0.15 bolted laptop shelf, vented PCB enclosures, chute 6 V buck, integrated belt guard, panel USB port and spiral clips

Date: 2026-12-26. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 *(2 bounded briefs: Brief 1 enclosures/shelf/buck/cables + Brief 2 integrated belt guard & panel USB port)*.

**Summary.** CAD `v0.15` closes six workshop, electrical, and usability findings raised during human inspection and a dedicated cable-routing / voltage-drop audit of `v0.14`: an optional bolted `6 mm` birch laptop shelf (`0 mm` overhang), vented `3 mm` birch PCB enclosures with a `24 V` `4010` cooling fan, a dedicated `24 → 6 V 5 A` servo buck on `chute_post`, captive spiral `cable_clip_2020` clips paired with under-plate zip-tie saddles and real cable lengths in `bom.py`, fusion of `belt_guard` directly into `motor_bracket`, and a commercial Neutrik D-type panel-mount USB port in `electronics_plate_6mm.dxf`. Independent verification: **`229 passed in 634.58s (0:10:34), 0 warnings`** (`107` core + `122` release), `report` exit `0`, **`28` DXFs** (`27/28` fit `400 × 300 mm`), `7` PNG review sheets visually inspected. Nothing has been physically built yet (`G7` pending).

## What changed in v0.15

1. **Bolted birch laptop shelf (`laptop_shelf_6mm.dxf`, `340.2 × 277.3 mm`).** A `340 × 260 × 6 mm` birch shelf (`X ∈ [-438, -178]`, `Y ∈ [-152, +188]`, `Z = 727..733 mm`) with a glued `6 mm` proud front retaining lip (`laptop_lip`) bolts through `feeder_plate` (`4 × Ø5.5 mm`, `4 × M5 × 25` flush countersunk screws, washers, and locknuts). It supports `100%` of the 14" laptop base (**`0 mm` overhang**, vs `94 mm` in `v0.14`), leaving `4.3 mm` to `C2`, `WIRE_SLOT` open, and the laptop CoG `52 mm` inside the plate edge. It is modeled and cut **only** in `laptop_5axis`; the other configurations leave the four `Ø5.5 mm` holes unused. Machine depth becomes **`790.0 mm`** with the shelf (`682.0 mm` without).
2. **Vented `3 mm` birch PCB enclosures + `24 V` `4010` fan.**
   - `controller_box` (`electronics_box_3mm.dxf`, `394.4 × 284.2 mm`, `153 × 170 × 50 mm`, `74 mm` clear of the `Ø360` drum) covers the upper-right controller bay across all four active configs. Four `M3 × 16` screws from behind `electronics_plate` pull it off over the wiring; all vent slots stay **`≤ 4 mm`** (finger-safe). A `40 × 40 × 10 mm` `24 V` axial fan (`e_fan`, `2.50 €`) blows over the stepper drivers from `5 mm` away.
   - `opi_cover` (`opi_box_3mm.dxf`, `297.4 × 127.2 mm`, `127 × 88 × 33 mm`) covers the `Orange Pi 5` in `opi_5axis` and `opi_dual_pico`, with vents and openings for Ethernet, USB, HDMI, and USB-C. The factory-cased `GST120A24` PSU, USB hub, and Mini-PC stay uncovered.
3. **Dedicated `24 → 6 V 5 A` servo buck (`buck_servo_6v`, `e_buck_servo`, `3.50 €`) on `chute_post`.** Mounted on a `105 mm` tall birch `servo_buck_mount` under a vented `3 mm` birch cover (`3 mm` clear of `chute_upper_outer_wall`, nested on `electronics_box_3mm.dxf`). This eliminates the `v0.14` `~2.05 m` `5 V` servo feed (`17–28%` drop on `26 AWG` wire), drops the `6 V` servo lead to **`~13–20 cm`**, and frees the `5 V 5 A` buck for `Orange Pi 5` + logic. Both `test_chute_removes_without_loosening_the_frame` and `test_cuff_removes_without_loosening_the_frame` pass without touching the mount.
4. **Captive spiral `cable_clip_2020`, under-plate saddles & cable lengths.** Replaced the open C-clip with a `0 mm²`-overhang overlapping spiral/labyrinth-entry PETG clip (`65°` arm overlap, `2.9 mm` curved entry gap, `6` clips along frame runs) and added `4 ×` commercial M3 nylon zip-tie saddles (`cable_tie_saddle`, `0.08 €`, `SPARED`) bolted under `feeder_plate` with flush `M3 × 16` countersunk screws. This cuts the `AS5600` I²C run from `1.11 m` to **`0.38 m`** (`cut 0.48 m`) and the `24 V + PWM` feed to the servo buck to **`0.98 m`** (`cut 1.08 m`). `bom.py` now records realistic wire lengths and gauges (`1.5 m` for `C4`/`C1`/drum steppers and index sensor, `1.5–2.0 m` USB cameras, `16–18 AWG` power).
5. **Integrated `belt_guard` inside `motor_bracket`.** Fused the separate `belt_guard` solid directly into `motor_bracket` as a single support-free PETG print (**`149 g`**, vs `141 + 7.5 = 148.5 g`, `4.0 mm` nominal min wall, **`0 mm²` overhang**, nose flush to `r = 305.5 mm`, `5.5 mm` clear of the `Ø600` ring, `4.0 mm` vertical side skirts with `5.4–7.0 mm` belt clearance over `±9 mm` slot travel, `134.7 × 134.7 × 43.5 mm` fitting a `220 mm` bed). Eliminates one print and `6` M3 fasteners (`2 × M3 × 12` + `2` washers + `2` nuts).
6. **Commercial Neutrik D-type panel-mount USB port (`e_usb_panel`, `4.00 €`).** Added a standard D-type cutout (`Ø24 mm` bore + `2 × Ø3.2 mm` diagonal M3 holes, `19 × 24 mm`) to `electronics_plate_6mm.dxf` at `X = −310, Y = −150, Z = 639` (`88 mm` below the laptop's left USB ports). Modeled in `laptop_5axis` as a USB-C female-to-female coupler fastened with `2 × M3 × 16` flush countersunk screws, washers, and nuts (builders may pick USB-C, USB-B, or a USB-A rear pigtail in the BOM). Standalone configs leave the cutout open (it also fits RJ45 Ethernet or HDMI).

## BOM comparison (`v0.14 → v0.15`, `2+1`, `28` bins, `[E]`, `laptop_5axis` baseline)

All prices are estimates `[E]`. Certified external `24 V 120 W` PSU remains non-negotiable (`psu_cuts = 0`).

| | `c1_c4` v0.14 | `c1_c4` v0.15 | `stave_helical` v0.14 | `stave_helical` v0.15 |
|---|---:|---:|---:|---:|
| Exact count (`Used`) | `502.64 €` | **`518.55 €`** | `509.61 €` | **`525.52 €`** |
| With spares (`Order`) | `527.39 €` | **`543.15 €`** | `544.15 €` | **`560.41 €`** |
| EU packs and kits | `436.80 €` | **`452.29 €`** | `443.33 €` | **`457.70 €`** |
| With non-safety further cuts | `413.80 €` | **`429.29 €`** | `420.33 €` | **`434.70 €`** |
| Adult-only bench prototype *(never classroom)* | `395.80 €` | `411.29 €` | `402.33 €` | `416.70 €` |
| Fasteners used (incl. standoffs & washers) | `587` | `647` | `772` | `832` |
| Small hardware, `Used / Order` | `631 / 925` | `695 / 965` | `833 / 1195` | `897 / 1275` |
| PLA / PETG (g) | `175 / 582` (`757`) | `175 / 582` (`757`) | `175 / 600` (`775`) | `175 / 600` (`775`) |
| `2020` extrusion (m) | `10.594` | `10.594` | `10.594` | `10.594` |
| `3 mm / 6 mm` laser beds (`400 × 300 mm`) | — | **`39 / 4`** (`2.094 / 0.562 m²` net; `4.68 / 0.84 m²` gross) | — | **`43 / 11`** (`2.322 / 0.803 m²` net; `5.16 / 1.68 m²` gross) |

- **Exact `+15.91 €` category delta (`v0.14 → v0.15`, both feeders):**
  - `Electronics`: **`+10.00 €`** (`107.00 → 117.00 €`: `e_buck_servo` `3.50 €`, `e_fan` `2.50 €`, `e_usb_panel` `4.00 €`).
  - `Laser-cut sheets`: **`+3.20 €`** (`57.60 → 60.80 €` / `76.40 → 79.60 €`: `electronics_box_3mm` + `laptop_shelf_6mm`).
  - `Fasteners`: **`+2.70 €`** (`52.45 → 55.15 €` / `60.61 → 63.31 €`: enclosures, shelf, saddles, D-type screws, net of `−6` removed `belt_guard` M3s).
  - `Printed parts`: **`+0.01 €`** (`10.24 → 10.25 €` / `10.50 → 10.51 €`).
- **`3+1` delta:** **`+32.87 €`** (unchanged).
- **Standalone electronics configuration deltas vs `laptop_5axis` `[E]`:** `opi_5axis = +190.24 €` (`sheets: opi_box_3mm`), `opi_dual_pico = +216.74 €` (`sheets: opi_box_3mm`), `minipc_5axis = +233.04 €` (`sheets: []`). Deltas are slightly smaller than in `v0.14` because `laptop_5axis` now carries `laptop_shelf_6mm`, its `4 × M5 × 25` bolts, and `e_usb_panel` (`4.00 €`), which standalone configs omit.

## Mass, CoG & tipping (`v0.14 → v0.15`, `tinysorter-cad report`)

| Metric | `c1_c4` v0.14 | `c1_c4` v0.15 | `stave_helical` v0.14 | `stave_helical` v0.15 |
|---|---:|---:|---:|---:|
| Empty mass (kg) | `23.20` | **`23.83`** | `24.11` | **`24.74`** |
| Empty CoG (mm) | `[8.5, −6.6, 475.6]` | **`[2.5, −6.3, 480.9]`** | `[13.3, −10.7, 485.9]` | **`[7.5, −10.3, 490.7]`** |
| Empty edge margin / push | `258.5 mm` / `47.8 N` | **`260.7 mm` / `49.5 N`** | `253.7 mm` / `52.5 N` | **`256.7 mm` / `54.6 N`** |
| Worst-column edge margin / push | `254.3 mm` / `48.2 N` | **`256.6 mm` / `49.9 N`** | `249.7 mm` / `53.0 N` | **`252.8 mm` / `55.0 N`** |
| Bounding box, with shelf (mm) | `[682.0, 660.0, 1232.0]` | **`[790.0, 660.0, 1232.0]`** | `[682.0, 660.0, 1141.8]` | **`[790.0, 660.0, 1141.8]`** |
| Bounding box, no electronics (mm) | — | **`[682.0, 660.0, 1232.0]`** | — | **`[682.0, 660.0, 1141.8]`** |

## Output file sizes (raw / gzip level 9)

| File | v0.14 raw | v0.15 raw | v0.15 gzip |
|---|---:|---:|---:|
| `viewer.html` | `4,292,371 B` | **`5,135,721 B`** | `1,631,422 B` |
| `bom.html` | `1,355,267 B` | **`1,487,013 B`** | `324,675 B` |
| `bom.json` | `114,642 B` | **`122,154 B`** | `20,033 B` |
| `index.html` | `6,069 B` | **`6,557 B`** | `1,895 B` |
| `tinysorter_c1_c4.glb` | `9,098,772 B` | **`10,959,820 B`** | `1,134,846 B` |
| `tinysorter_stave_helical.glb` | `13,984,260 B` | **`15,833,536 B`** | `1,841,438 B` |

## Deviations & before-building checks

1. **Neutrik D-type internal `1.7 mm` wood ligament:** the standard `Ø24 mm` bore + `19 × 24 mm` diagonal M3 holes leave `1.705 mm` of `6 mm` birch between the bore and its screw holes. That spacing is inherent to the Neutrik D-series standard and sits covered and clamped beneath the coupler flange; every other pair of cuts on `electronics_plate_6mm.dxf` remains **`≥ 6.25 mm`**.
2. **Plate compatibility (`v0.14 → v0.15`):** `electronics_plate_6mm.dxf` adds `8` enclosure M3 holes, the D-type USB cutout, and shifts the `5 V` buck tie slots by `3 mm`. A `v0.14` plate can be hand-drilled to adapt; a fresh cut is cleaner.
3. **Optional coupler behind `Orange Pi 5`:** standalone configs leave the D-type cutout empty; if an `Orange Pi 5` builder fits a deep RJ45 or HDMI coupler there, verify rear plug clearance against the upper USB ports (`+Y` end of the SBC).
4. **Brief 2 `motor_bracket` local fillet root:** the `14`-ray wall probe in `report()` measures `4.0 mm`, while a finer local check found `3.59 mm` at the fillet root where the upper leg joins the plate — still well above `5`-wall PETG thickness.
5. **Tensioner M3 preload note (analytical check):** `tensioner_slide` PETG stress is only `0.46 MPa` at `50 N` (`> 25×` creep margin), whereas leaving the `M3 × 20` motor bolts very loose during tensioning puts bending into the right M3 bolt (`~526 MPa` if fully cantilevered). Keep the four motor M3 bolts lightly snug while turning the `M5 × 50` tensioner screw, then tighten fully.
6. **Chute wire routing under `gantry_beam`:** `19 mm` vertical clearance exists between `gantry_beam` and the shaft head; zip-tie the `24 V + PWM` servo loom snugly under the beam so it cannot sag.
7. **Servo buck voltage setting:** always adjust `buck_servo_6v` to **`6.0 V`** with a multimeter before connecting the MG995 servos.
8. **G6 cleanup:** fixed overlapping DXF labels on the `electronics_box_3mm` tile in `detail_electronics.png` (Brief 2), and synced two stale numbers in `cad/README.md` (`2.37/1.23/2.27/1.17 → 2.36/1.22/2.26/1.16` and `3.6 / 6× → 3.46 / 4.9×`) to match `report()` verbatim.

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (`[E]` tags on hardware/cable pricing; standard Neutrik D-series, `4010` fan, and buck envelope dimensions) |
| G2 · Calculation | Passed (independent **`229 passed in 634.58s (0:10:34), 0 warnings`**, `107` core + `122` release, `report` exit `0`) |
| G3 · Disagreements | Passed (D-type `1.705 mm` inherent ligament documented and scoped; `v0.14` plate adaptation, OPi USB clearance, and tensioner M3 preload flagged) |
| G4 · Hygiene | Passed (`0` leaks, only approved `REPO_URL` in HTML, `bom.json` URL-free, `28` DXFs — `27/28` fit `400 × 300 mm`) |
| G5 · Reference intact | Passed (`6/6` `reference/` repos clean; `private/` `13` & `step/` `10` untouched) |
| G6 · Audit | Passed (`spawn` `4/4`, runtime deps `["build123d>=0.15.0"]` only, `psu_cuts=0`, `detail_electronics.png` + `detail_cartridge_and_drive.png` + overviews + `tinysorter-v015.png` inspected, `cad/README.md` margins synced) |
| G7 · Physical test | Pending |
