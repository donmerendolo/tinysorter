# Prototyping 01 · CAD `v0.6` bench tests, first cuts and cut list

Date: 2026-12-24 *(updated 2026-12-25 for CAD `v0.7–v0.8` hardware)*. Baseline: **`2+1` (`28` bins)** — current interactive BOM and DXF pack live in [GitHub Pages](../../cad/README.md).
Status: **Ready to execute** (`G7` physical validation pending).

> **Hardware sync note (`v0.7–v0.8`).** Filename kept for stable links. Hardware instructions below have been updated to match `v0.7–v0.8`: **zero heat-set inserts** (captured M3 nuts in `bearing_housing`), **zero cross-drilled spring pins** (PETG slit-jaw flap clamp on hand-filed `0.5 mm` flats, `M3 × 35` servo screws), and the laser-cut plywood helical cradle (no extra 2020 cradle rails). See `cad/out/bom.html` for the exact live DXF pack and fastener counts (`42` DXFs in `v0.8`).

This guide supersedes the older pre-CAD bench notes (`64 mm` windows, `30°` upper bins, `4+1`, `6806`, MDF, and `~560 mm` belt). **Do not order the full BOM until Stage 0 and Stage 1 pass.**

Ground rule: every measured result tagged `[M]` overrides earlier `[E]` Estimates and `[C]` Calculations, and is required before moving [ADR 0002](../adr/0002-inverted-drum-architecture.md) to `Accepted`.

---

## Stage 0 · Zero-cost bench kill-tests

Requires only cardboard, tape, a kitchen scale, a measuring jug, mixed LEGO pieces, and a phone camera (240 fps).

### M1 · Real bulk density & `0.52 L` bin fill

- **Setup:** Weigh `1.0 L` of loose mixed Technic/FLL pieces (`<= 80 mm`; exclude rubber and long `> 80 mm` beams).
- **Predicted `[E]`:** `~260–265 g/L` (`0.26 kg/L`).
- **Action if off:** If measured density differs by `> ±20%`, update `lego_density_kg_l` in `cad/src/tinysorter_cad/params.py` and re-run `uv run tinysorter-cad report`.

### M2 · `D1–D3` Drop, bounce, lip friction and gap test (`v0.6` exact `2+1` heights)

- **Setup:** Build a temporary `90 × 90 mm` cardboard vertical drop chute matching `v0.6` drop distances from `feeder_plate_top` (`658 mm`):
  - **`162 mm`** to level 1 bin rim (`45°` upper bin, `22°` slanted front)
  - **`356 mm`** to level 2 bin rim (`45°` upper bin, `22°` slanted front)
  - **`570 mm`** to bottom bin floor (`30°` bottom bin, `Ø600` ring)
- Build one test window with a **`41.6°` open flap**, **`40.0°` lip** (`3 mm` downward shingle overlap, **`55.2 mm` throat**, `10.5 mm` overlap, `5.2 mm` vertical lip clearance).
- **Runs:**
  1. Drop **200 real pieces** (`<= 48 mm` on levels 1 & 2; `49–80 mm` to bottom) **without foam first** (`eva_thickness = 0.0` default). Film side-on at **240 fps** (`D2`).
  2. If bounce-outs occur, add `2 mm` EVA on the upper back wall and/or bottom floor only, and re-run.
  3. Drop **100 tiny `1×1` plates, tiles, pins, and thin Technic panels (`~1.2–1.6 mm`)** (`D3`) across both the mouth lip gap and the `0.5 mm` flap side gap.
- **Pass criteria:**
  - `>= 196 / 200` pieces enter and stay inside their bin at each height.
  - `0` bounce-outs (with or without EVA — record which).
  - `0` pass-throughs through the chute–bin gap.
  - `0` wedges in the `0.5 mm` flap side gap and `0` friction stalls on the `40.0°` lip.

### M3 · Hardened `P5` camera & filament contrast test

- **Setup:** `100` mixed pieces with **`>= 50%` black and Light Bluish Gray** (matches real attachment stats in [document 04](../research/04-part-distributions-and-bin-sizing.md#5-colors-and-camera)), under soft, diffused, daylight-balanced LED lighting.
- Compare **ash gray (`#9B9EA0`)** vs **Nardo gray (`#757575`)** backgrounds with your existing laptop, webcam / OV9732 module, and `sorter-v2` / Brickognize detection.
- **Pass criteria:** Reliably detects Light Bluish Gray and black parts without blowing out exposure. If ash gray loses gray parts, print C4 rotor/stator in Nardo gray.

---

## Stage 1 · Calibration laser cuts & small FDM fit prints

Spend money on **one sheet of `3 mm` birch plywood**, one small spool of **PETG (or ABS/ASA)**, and a handful of bearings/fasteners before committing to the full machine.

### L1 · Single-bin kerf & tipping calibration (`bin_45deg_3mm.dxf`, `269 × 261 mm`)

1. Measure your real `3 mm` **birch plywood** (never MDF) thickness with calipers (often `2.8–3.2 mm`) and run a quick kerf test cut.
2. Update `ply`, `kerf`, and `joint_fit` in `cad/src/tinysorter_cad/params.py` and re-run `uv run tinysorter-cad build`.
3. Cut **1** `45°` upper bin (`bin_45deg_3mm.dxf`). Check snug dry-fit tabs, one-handed pickup feel, and **flat-table tipping** in all five states:
   - empty (`19.5 mm` predicted margin)
   - `25%` packed against the `22°` front (`14.8 mm` predicted)
   - `50%` packed against the front (`15.8 mm` predicted)
   - brim-full with a flat top (`~0.475 L`, `17.4 mm` predicted)
   - normal sloping heap (`~0.52 L`, `18.8 mm` predicted)
4. Count how many `3×5` L-beams fit in one `0.52 L` bin (`~60–65` predicted `[E]`).

### L2 · Single-mouth, flap & RC linkage rig (`hood_3mm.dxf`, `384 × 220 mm`)

- Cut one modular mouth (`hood_3mm.dxf`) plus a short test section of the `90 × 90 mm` chute sides.
- Assemble with:
  - **`Ø3 mm` steel pivot rod** (two hand-filed `0.5 mm` flats, 15 mm long — **no cross-drilled holes**)
  - two **`3 × 7 mm` flanged bushings** (or `683ZZ` `3 × 7 × 3 mm` miniature bearings — same `Ø7 mm` seat)
  - printed PETG **`flap_panel`** (two slit jaws clamped with `2× M3 × 5` countersunk screws + captured M3 nuts), `crank_arm`, `rod_collar`, and `servo_standoff`s (`M3 × 35` servo screws)
  - `16 mm` external RC pushrod + **`MG995` servo**
  - **`0.13–0.25 mm` PTFE or UHMW-PE low-friction slide tape** on the inside cheek surfaces next to the flap (adjusting for tape thickness against the `0.5 mm` gap — **never use rubber**)
- **Checks:**
  - Smooth downward shingle step (`3 mm` flap overlap over `40°` lip).
  - Verify `0.5 mm` flap side gap immediately and **again after 48 h in ambient humidity** (birch plywood moves).
  - Cycle **500–1,000 strokes**: check the two PETG slit-jaw clamps on the `Ø3 mm` rod for slip or play.

### P1 · Small FDM fit prints (PETG, ABS or ASA — never PLA on motor/head parts)

Print at `>= 5` walls and `40%` infill before printing the full `198 g` `motor_bracket`:

1. **`shaft_collar`** — check 2020 slip fit and M5 T-nut screw clamp.
2. **`top_collar` + `magnet_cap`** — check `6807` (`35 × 47 × 7 mm`) fit, 2020 end seat, and `Ø8 × 2.5 mm` diametric magnet press fit.
3. **`bearing_housing` + `as5600_holder`** — check `2 mm` round register self-centering, `1.5 mm` fixed magnet gap (`0.5–3.0 mm` AS5600 datasheet window), and **4 side-loaded captured M3 nuts (zero heat-set inserts)**.
4. **`tensioner_slide`** — test-drop all **3× M5 hex nuts** and thread an **M5 × 40** cap screw before committing to the full `motor_bracket`.

---

## Stage 2 · Exact `v0.6` (`2+1`) cut list & hardware checklist

Use this **only after Stage 0 and Stage 1 pass**.

### 2020 aluminum extrusion (`10.53 m` total for `c1_c4`, 90° cuts only)

| Qty | Length | Part |
|---:|---:|---|
| 4 | `639 mm` | Corner posts |
| 1 | `599 mm` | Rear `chute_post` |
| 1 | `553 mm` | Central rotating shaft |
| 11 | `620 mm` | `4×` base beams, `2×` base cross beams, `4×` top beams, `1×` gantry beam |

*(The `v0.8` laser-cut plywood helical cradle uses zero extra 2020 cradle rails — all presets share the exact `10.53 m` frame cut list above. `c1_c4` adds `3 × 228 mm` = `0.68 m` of 2020 inside V2's C1 stand.)*

### Sawn boards (no DXF — straight cuts)

- `feeder_plate`: **`682 × 660 × 9 mm`** plywood (`97 × 97 mm` chute cutout + countersunk M5 mounting holes)
- `base_board`: **`240 × 240 × 6 mm`** plywood

### Complete laser-cut pack (`11` core DXFs + feeder DXFs in `cad/out/`, `2+1` quantities)

| File | Sheet size (mm) | Qty (`2+1`) | Fits `400 × 300`? |
|---|---|---:|---|
| `bin_45deg_3mm.dxf` | `269 × 261` | `16` | Yes |
| `bin_30deg_bottom_3mm.dxf` | `355 × 273` | `12` | Yes |
| `hub_rings_3mm.dxf` | `349 × 292` | `2` (`3` for `3+1`) | Yes |
| `bottom_deck_locators_3mm.dxf` | `289 × 291` | `2` | Yes |
| `chute_upper_3mm.dxf` | `396 × 221` | `1` | Yes |
| `chute_lower_3mm.dxf` | `396 × 281` | `1` | Yes |
| `hood_3mm.dxf` | `384 × 220` | `1` | Yes |
| `hood_top_3mm.dxf` | `370 × 183` | `1` | Yes |
| `deck_ribs_6mm.dxf` | `309 × 270` | `1` | Yes |
| `hub_assembly_gauge_3mm.dxf` | `106 × 227` | `1` | Yes |
| **`bottom_deck_6mm.dxf`** | **`580 × 580`** | `1` | **No** (order / rout / larger bed) |

### Key drive & motion hardware checks before ordering

- **`NEMA 23`** (~1.8–2.0 A, ~1.2–1.5 N·m): **verify shaft length `>= 24 mm`** so the `20T` pulley grips `>= 13 mm` past the `9 mm` plate. Limit **TMC2209 current to `~0.9–1.1 A`** and acceleration so a stall never exceeds the `~44 N` belt rating.
- **Closed GT2 belt:** **`960-2GT-10`** (`+1.63 mm` near slot center) or **`950-2GT-10`** (`−3.43 mm`), plus `20T` GT2 pulley (`10 mm` wide, `Ø6.35 mm` bore).
- **Motor & tensioner fasteners:** `2× M5 × 20` + `2× M5 × 25` (motor slots through slide) + **`1× M5 × 40`** cap screw (tensioner) + `4×` M5 base T-slot screws + M5 hex nuts.
- **Bearings & sensors:** `6807` (`35 × 47 × 7 mm`), `200 mm` Lazy Susan, `AS5600` breakout + **`Ø8 × 2.5 mm` diametric magnet**, slotted optical index sensor.
- **Flap hardware (`2+1`):** `2× MG995` servos, `2× Ø3 mm` steel pivot rods, `4×` `3 × 7 mm` flanged bushings (or `683ZZ`), `2× 16 mm` RC pushrods, `0.13–0.25 mm` PTFE/UHMW-PE tape.
- **Chute joint check:** lightly break/sand the upper inside edges of the `75 mm` cuff and feel for a step after bolting (real plywood thickness & warp vary).
- **Bottom-bin indexing:** verify drum stops within `±0.6°` (`1.95 mm` gap at inner edge of `90 mm` stream).
- **Optional warm-run check:** re-check GT2 belt tension after the first warm day of running (or swap `motor_bracket` to a `6 mm` birch-plywood / vertical corner-post mount if creep appears).

---

## Measured results log (`[M]`)

Copy completed rows into a new physical-test devlog when tests run.

| Test | Date | Setup / notes | Measured `[M]` | Pass? | CAD / param update |
|---|---|---|---|---|---|
| `M1` density `1 L` | — | — | — | — | — |
| `M2` `D1` level 1 (`162 mm`) | — | — | — / 200 | — | — |
| `M2` `D1` level 2 (`356 mm`) | — | — | — / 200 | — | — |
| `M2` `D1` bottom (`570 mm`) | — | — | — / 200 | — | — |
| `M2` `D2` bounce (240 fps) | — | bare vs EVA | — | — | — |
| `M2` `D3` gap & `0.5 mm` wedge | — | 100 thin pieces | — | — | — |
| `M3` `P5` camera contrast | — | ash vs Nardo | — | — | — |
| `L1` `45°` bin kerf & CoG | — | `ply` / `kerf` / `fit` | — | — | — |
| `L2` mouth + 1,000 cycles | — | tape + 48 h humidity | — | — | — |
| `P1` FDM fit prints | — | PETG / ABS / ASA | — | — | — |
