# Devlog 017 · CAD v0.17 zero-drill ISO bottom bearings, fastener and countersink pruning, calibration coupons and electronics workshop hardening

Date: 2026-12-27. Phase: CAD.
Orchestrator: Orchestrator (Neon). Executor: Claude Opus 5.6 *(2 bounded briefs: Brief 1 zero-drill ISO bottom bearing `6807-2RS + 51107`, M3 `as5600_holder` and laser calibration coupons + Brief 2 fastener/countersink pruning and electronics/BOM workshop hardening)*.

**Summary.** Following a beginner/workshop-trap audit of `v0.16`, CAD `v0.17` eliminates hand-drilled aluminum and brittle/fiddly assembly steps across two bounded briefs: the `15 €` Lazy Susan is replaced by an ISO **`6807-2RS` + `51107`** bearing stack inside a self-aligning (`±2 mm`) printed `bottom_bearing_housing` (zero tapped or drilled metal); the sole **`M2`** screw in the machine is gone (`as5600_holder` upgraded to `2 × M3 × 10` with `3.8 mm` wall beside the holes); two laser kerf/gear test coupons (`calibration_3mm.dxf`, `calibration_6mm.dxf`) are cut first; fastener rows drop from **`43 → 32`** on `stave_helical` (`29` on `c1_c4`) with single-length `M8 × 40` and **`44` fewer countersunk screws** (`134 → 90`, `42` fewer wood countersinks — zero in `3 mm` enclosures, `psu_cradle`, `base_board`, `electronics_plate`, or `feeder_plate` frame bolts); and electronics/BOM guidance hardens with a modeled `KCD1` `24 V` master rocker switch (`power_switch`, `21` commercial `MODULES`), **`4 ×` WAGO 221-415**, PWM-dimmed LEDs, a `5 V`-powered USB hub, USB-B panel-port recommendation, and ferrule/pigtail/I²C/firmware notes. Independent verification: **`247 passed in 632.12s (0:10:32), 0 warnings`** (`123` core + `124` release), `report` exit `0`, **`30` DXFs** (`29/30` fit `400 × 300 mm`), PNG review sheets visually inspected. Nothing has been physically built yet (`G7` pending).

## What changed in v0.17

1. **Zero-drill ISO bottom bearing stack (`6807-2RS` + `51107`).** Completely removed the `15 €` hand-drilled aluminum Lazy Susan (`lazy_susan_lower` + `turntable_upper`), its eight `M5` countersunk bolts/nuts, and `SECOND_HALF` from `bom.py`.
   - **`51107` axial thrust ball bearing (`35 × 52 × 12 mm`, `20 kN` axial, `3.50 €`)** sits directly on `base_board` (`Z = 94–106 mm`; `bottom_bearing_housing` is open below, so zero FDM layers carry the axial drum weight).
   - **`bottom_collar`** (`0.2 g` PETG spacer ring, `Ø35.1 × Ø38.8 × 1.2 mm`, `Z = 106–107.2 mm`) transfers loaded drum weight (`~11.64 kg` / `114 N`) from the `6807` inner ring to the `51107` rotating upper race.
   - **Second `6807-2RS` (`35 × 47 × 7 mm`, same SKU as the top bearing, `qty = 2`, `10.00 €`)** sits at `Z = 107.2–114.2 mm`, aligned beside the GT2 belt midplane (`109.5–119.5 mm`) with its outer ring free axially so it carries radial belt pull only.
   - **`bottom_bearing_housing` (`~32 g` PETG, `0 mm²` overhang, `4.0 mm` wall round bearings / `3.5 mm` under nuts):** bolts from underneath `base_board` via `4 × m5_button_16` through **`Ø9.5 mm`** alignment holes (`FOOT_PLAY = 4.75 mm`) on wide `m5_penny` (DIN 9021) washers into captured `M5` nuts in the foot, giving **`±2 mm` radial self-alignment** in any direction with the drum installed.
   - **`drive_wheel_188t` (`~182 g`, down from `203 g`, `0 mm²` overhang, `4.3 mm` wall over bearings):** integrates the `Ø34.75 mm` bottom journal directly (`2.0 mm` radial clearance to housing), keeping **all machine Z heights unchanged** (`feeder_plate_top = 727.0 mm`, `loading_mouth = 1232.0 / 833.3 mm`). Central `2020` shaft grows `+8 mm` (**`572 mm`**).

2. **Hardened `as5600_holder` & zero `M2` fasteners.** Eliminated the sole `M2` SKU in the machine (`m2_cap_6` removed). The AS5600 breakout now mounts with `2 × m3_csk_10` from below (unified from `m3_csk_8`) plus washers and nuts on top, widening the wall beside the holes to **`3.8 mm`** (up from `1.0 mm`; `1.5 mm` straight bore above each countersink, `1.0 mm` clear of `magnet_cap`). The upper `bearing_shim` is split into two pads so the longer AS5600 mounting screws pass between them during lift-off; `as5600_holder` main bolts lengthen to `m3_csk_35` (shared with the servos). Non-magnetic **brass or nylon** hardware is recommended in the BOM for the `magnet_cap` `M3 × 8` grub screw and nut (and the two `AS5600` `M3 × 10` screws/nuts) to protect the `±0.58°` bottom-bin indexing tolerance.

3. **Laser calibration coupons (`calibration_3mm.dxf`, `calibration_6mm.dxf`).** Added two small offcut tool DXFs (`0.50 €` each, under `TOOLS` and linked from `index.html`) to cut **before** the full sheet pack:
   - **`calibration_3mm.dxf`** (`92.2 × 56.3 mm`, `2` parts): `dry_fit` and `joint_fit` slots, M3 T-slot nut pocket, `Ø3.2` and `Ø5.5 mm` holes.
   - **`calibration_6mm.dxf`** (`92.2 × 86.1 mm`, `3` parts): `6 mm` tab/slot fits, M3 T-slot, and a **6-tooth `m = 2.5, 20°` involute gear sector** to test mesh with the printed `drive_pinion`.

4. **Fastener SKU & hand-countersink pruning.**
   - **`stave_helical` fastener rows cut `43 → 32`** (`c1_c4`: `29` rows). **`13` SKUs removed vs `v0.16`:** `m2_cap_6`, `m5_csk_12`, `m3_cap_8`, `m3_csk_25`, `m3_csk_30`, `m3_grub_3`, `m3_grub_12`, `m5_cap_16`, `m5_cap_20`, `m5_csk_10`, `m5_csk_14`, `m8_cap_30`, and `m8_cap_35` (plus `2` added: `m5_penny` and `m5_button_16`). Note: `m3_csk_8` (Brief 1) was also unified to `m3_csk_10` in Brief 2.
   - Every `M8` axle bolt is now **`m8_cap_40`** (one length); both grub screws are **`m3_grub_8`**; `crank_arm`, `rod_collar`, and `servo_horn` tiny bag-included screws move inside commercial `MODULES` (expanding **`MODULES` `17 → 21`** alongside `power_switch`).
   - `shaft_coupler` flange thickened `5 → 7 mm` (`6.33 mm` min wall) to share **`m5_cap_25`** with casters and the feeder sub-plate.
   - **Countersunk screws cut `134 → 90` on `stave_helical`** (`−44` countersunk screws, `−42` hand-cut wood countersinks; `c1_c4`: **`70`** countersunk screws). Zero countersinks remain in `controller_box`, `opi_cover`, `servo_buck_cover`, `psu_cradle`, `electronics_plate`, `base_board`, `cartridge_gear_hoop` front face, top-deck zip-tie saddles, or `feeder_plate` frame bolts.
   - **`feeder_plate` frame bolts** moved from `±200` to **`±210 mm`** along the top beams using `m5_button_16` on **`2 × m5_washer`** in plain `Ø5.5 mm` holes (clearing `C4`, eliminating eight manual countersinks; `m5_csk_16` would bottom out into the 2020 slot floor).

5. **Electronics & BOM workshop hardening.**
   - **Modeled `power_switch` (`KCD1` `24 V` master rocker, `e_switch_fuse = 4.00 €` incl. inline `2 A` slow-blow aux fuse, `MODULES`):** placed in a `19.2 × 13 mm` cutout on `electronics_plate_6mm.dxf` beside `usb_panel_port` across all four active electronics configs (`≥ 16 mm` wood around it; `electronics_plate` keeps `≥ 6.25 mm` ligaments outside the Neutrik D-type cutout).
   - **`e_wago_24v`:** increased from `2 ×` to **`4 ×` 5-way WAGO 221-415** (`4.00 €`), giving 8 free ports per rail (`+24 V` / `GND`).
   - **`v2_leds`:** BOM explicitly routes all three `24 V` LED rings to a mainboard PWM MOSFET output (`HB`, `HE0`, or `FAN`) for dimming rather than raw `24 V`.
   - **`e_usb` (`9.00 → 11.00 €`):** upgraded to a `5 V`-powered 4-port USB 2.0 hub (fed from the `24 → 5 V` buck above it) with a note to force **MJPEG** so three cameras share USB 2.0 bandwidth.
   - **`e_usb_panel` (`4.00 €`):** recommends **USB-B** outside the Neutrik D-type port (spec-compliant, single orientation), warning that passive USB-C female-to-female couplers often wire only one orientation.
   - **`e_wire` (`10.00 → 14.00 €`):** adds `16–18 AWG` bootlace ferrules (never tin screw-terminal wires), JST-XH/Dupont connectors and heat-shrink, `2 m` camera USB lead limit note, NEMA 17 middle-coil swap tip, `18 AWG` USB-C power pigtail for Orange Pi 5, `3.3 V`/`5 V` I²C & `AS5600` pull-up check, and a clear firmware note for `opi_dual_pico` (`PCA9685` needed with Sorter V2 firmware).

## BOM comparison (`v0.16 → v0.17`, `2+1`, `28` bins, `[E]`, `laptop_5axis` baseline)

All prices are estimates `[E]`. Certified external `24 V 120 W` PSU remains non-negotiable (`psu_cuts = 0`).

| | `c1_c4` v0.16 | `c1_c4` v0.17 | `stave_helical` v0.16 | `stave_helical` v0.17 |
|---|---:|---:|---:|---:|
| Exact count (`Used`) | `524.56 €` | **`531.11 €`** | `531.53 €` | **`538.12 €`** |
| With spares (`Order`) | `548.23 €` | **`556.60 €`** | `566.74 €` | **`574.71 €`** |
| EU packs and kits | `458.30 €` | **`464.85 €`** | `462.89 €` | **`469.16 €`** |
| With non-safety further cuts | `435.30 €` | **`441.85 €`** | `439.89 €` | **`446.16 €`** |
| Adult-only bench prototype *(never classroom)* | `417.30 €` | `423.85 €` | `421.89 €` | `428.16 €` |
| Fasteners used (incl. standoffs, saddles & washers) | `653` | `685` (`29` rows, `70` CSK) | `838` (`43` rows, `134` CSK) | **`874` (`32` rows, `90` CSK)** |
| Small hardware, `Used / Order` | `705 / 1005` | `737 / 1070` | `907 / 1310` | `943 / 1405` |
| PLA / PETG (g) | `175 / 584` (`759`) | `182 / 596` (`778`) | `175 / 603` (`778`) | `182 / 614` (`796`) |
| `2020` extrusion (m) | `10.594` | `10.602` | `10.594` | `10.602` |
| `3 mm / 6 mm` laser beds (`400 × 300 mm`) | `39 / 4` | **`39 / 4`** (`2.115 / 0.574 m²` net; `4.69 / 0.85 m²` gross) | `43 / 11` | **`43 / 11`** (`2.344 / 0.815 m²` net; `5.17 / 1.69 m²` gross) |

- **Exact category delta (`v0.16 → v0.17`, `c1_c4 +6.55 €` / `stave_helical +6.59 €`):**
  - `Electronics`: **`+12.00 €`** (`122.00 → 134.00 €`: `e_switch_fuse +4.00 €`, `e_usb +2.00 €`, `e_wago_24v +2.00 €`, `e_wire +4.00 €`).
  - `Motion, bearings and sensors`: **`−6.50 €`** (`77.20 → 70.70 €`: Lazy Susan `−15.00 €`, 2nd `6807-2RS +5.00 €`, `51107 +3.50 €`).
  - `Laser-cut sheets`: **`+1.00 €`** (`calibration_3mm.dxf` + `calibration_6mm.dxf`, `2 × 0.50 €` offcut pricing).
  - `Printed parts`: **`+0.23 €`** (`10.28 → 10.51 €` / `10.54 → 10.77 €`).
  - `Fasteners`: **`−0.22 €` / `−0.18 €`** (`56.13 → 55.91 €` / `64.29 → 64.11 €`).
  - `2020 extrusion`: **`+0.04 €`** (`51.91 → 51.95 €`, `+8 mm` central shaft).
- **`3+1` delta:** **`+32.74 €`** (down from `+32.87 €`).
- **Standalone electronics configuration deltas vs `laptop_5axis` `[E]`:** `opi_5axis = +190.56 €` (`sheets: opi_box_3mm`), `opi_dual_pico = +217.06 €` (`sheets: opi_box_3mm`), `minipc_5axis = +233.04 €` (`sheets: []`).

## Mass, CoG & tipping (`v0.16 → v0.17`, `tinysorter-cad report`)

| Metric | `c1_c4` v0.16 | `c1_c4` v0.17 | `stave_helical` v0.16 | `stave_helical` v0.17 |
|---|---:|---:|---:|---:|
| Empty mass (kg) | `23.91` | **`23.77`** | `24.81` | **`24.69`** |
| Empty CoG (mm) | `[1.9, −6.7, 481.0]` | **`[1.7, −6.8, 484.2]`** | `[6.8, −10.7, 490.7]` | **`[6.8, −10.9, 494.1]`** |
| Empty edge margin / push | `260.3 mm` / `49.5 N` | **`260.2 mm` / `49.2 N`** | `256.3 mm` / `54.6 N` | **`256.1 mm` / `54.3 N`** |
| Worst-column edge margin / push | `256.2 mm` / `50.0 N` | **`256.0 mm` / `49.7 N`** | `252.4 mm` / `55.1 N` | **`252.2 mm` / `54.8 N`** |
| Drum NEMA 17 margin (`180°/3 s`) | `2.36` | **`2.36`** (`2.27` on `3+1`) | `2.36` | **`2.36`** (`2.27` on `3+1`) |
| GT2 belt margin (`180°/3 s`) | `3.28` | **`3.29`** | `3.28` | **`3.29`** |
| Feeder NEMA 17 margin | — | — | `3.46` | **`3.45`** |
| Bounding box, with shelf (mm) | `[790.0, 660.0, 1232.0]` | **`[790.0, 660.0, 1232.0]`** | `[790.0, 660.0, 1141.8]` | **`[790.0, 660.0, 1141.8]`** |

## Output file sizes (raw / gzip level 9)

| File | v0.16 raw | v0.17 raw | v0.17 gzip |
|---|---:|---:|---:|
| `viewer.html` | `5,292,443 B` | **`5,213,103 B`** | `1,678,691 B` |
| `bom.html` | `1,491,268 B` | **`1,490,217 B`** | `331,376 B` |
| `bom.json` | `124,386 B` | **`130,400 B`** | `23,445 B` |
| `index.html` | `6,558 B` | **`6,824 B`** | `1,935 B` |
| `tinysorter_c1_c4.glb` | `11,352,800 B` | **`11,333,040 B`** | `1,182,903 B` |
| `tinysorter_stave_helical.glb` | `16,226,616 B` | **`16,153,200 B`** | `1,881,838 B` |

## Deviations & before-building checks

1. **Backwards compatibility (`v0.16 → v0.17`):**
   - `feeder_plate` frame bolts moved from `±200` to `±210 mm` with plain `Ø5.5 mm` holes and **`m5_button_16` on two `m5_washer`s** — omitting the second washer bottoms the screw into the 2020 slot floor. A `v0.16` `feeder_plate` does **not** fit `v0.17`.
   - `base_board` switches from four countersunk Lazy Susan holes (`±56, ±40 mm`) to four plain `Ø9.5 mm` alignment holes (`±32 mm`).
   - `electronics_plate_6mm.dxf` adds the `KCD1` `power_switch` cutout and drops all countersinks.
   - `drive_wheel_188t` integrates the `Ø34.75 mm` journal and `shaft_2020` grows `+8 mm` to `572 mm`.
2. **`KCD1` switch retention & DC rating:** KCD1 snap clips are sized for `1–3 mm` panels — add a drop of hot glue from behind in `6 mm` birch, and verify **≥ 6 A at 24 V DC** (many cheap KCD1 switches list AC ratings only).
3. **Inline aux fuse sizing:** the `2 A` slow-blow inline fuse protects fan + both converters; step up to `3 A` if an `Orange Pi 5` under peak load trips it.
4. **`opi_dual_pico` firmware caveat:** Sorter V2's RP2040 firmware drives servos via a `PCA9685` over I²C (`+3 €`, not modeled); add one or adapt firmware to drive servo PWM directly from board pins.
5. **Non-magnetic screws beside the encoder magnet:** use **brass or nylon** for the `M3 × 8` grub screw and nut inside `magnet_cap` (and recommended for the two `AS5600` `M3 × 10` screws/nuts) so steel does not distort the diametric field inside the `±0.58°` bottom-bin tolerance.
6. **`51107` center deflection on `6 mm` birch `base_board`:** the `~114 N` loaded drum weight bears on `~10 cm²` at the center of the `120 mm` span between cross beams. Hand-calculated deflection is `< 0.5 mm` (`~0.12 mm` analytic), well inside the `0.5–3.0 mm` AS5600 magnet gap, but untested physically — verify under load in test `D5`.
7. **G6 doc sync in `cad/README.md`:** synced `777 → 778 g` below-plate print mass, `44 → 43` `v0.16` fastener row baseline, `38 → 42` wood countersinks (`44` CSK screws overall), and added the two calibration coupons to the laser pack summary (`30` DXFs).

## Verification gates

| Gate | Status |
|---|---|
| G1 · Sources | Passed (`6807-2RS` `35×47×7`, `51107` `35×52×12` `20 kN` axial, `AS5600` `23×23` M3 holes, `MKS TinyBee`/`BTT SKR 3` `102×76 mm` mounting `[F]`; `[E]` tags on BOM prices) |
| G2 · Calculation | Passed (independent **`247 passed in 632.12s (0:10:32), 0 warnings`**, `123` core + `124` release, `report` exit `0`) |
| G3 · Disagreements | Passed (`m5_csk_16` bottoming out on `feeder_plate` caught → `m5_button_16` on `2` washers at `±210 mm`; `m3_csk_8` unified to `m3_csk_10`; `m5_cap_16/20` eliminated via `m5_button_16` and `7 mm` coupler flange) |
| G4 · Hygiene | Passed (`0` leaks, only approved `REPO_URL` in HTML, `bom.json` URL-free, `30` DXFs — `29/30` fit `400 × 300 mm`) |
| G5 · Reference intact | Passed (`6/6` `reference/` repos clean; `private/` `13` & `step/` `10` untouched) |
| G6 · Audit | Passed (`spawn` `4/4`, runtime deps `["build123d>=0.15.0"]` only, `psu_cuts=0`, `detail_electronics.png` + `detail_cartridge_and_drive.png` + `detail_feeder_plate.png` + `overview_stave_helical.png` + `tinysorter-v017.png` inspected, `cad/README.md` synced) |
| G7 · Physical test | Pending |
