# ADR 0003 · Desktop compact architecture (2-stage feeder, coaxial PG5 drive, graded levels)

- **Status:** `Proposed` *(defines the desktop redesign for CAD `v0.18`, which will model and compare both `desktop_2lvl` (`24` bins) and `desktop_3lvl` (`36` bins) side-by-side before physical prototyping)*
- **Date:** 2026-12-27
- **Decider:** project owner
- **Supersedes:** [ADR 0002](0002-inverted-drum-architecture.md) on form factor, bin levels, feeder stage count, drum drive train, bearings, homing sensors, bin construction, `1×15` beam handling, and Phase-1 electronics scope *(retains ADR 0002's inverted-drum kinematics, zero moving-on-moving rule, untouched V2 C-channel STLs, certified external PSU rule, zero heat-set inserts, zero tapped aluminum, no helical threads in CAD, and non-commercial audience/licensing scope)*
- **Evidence:** [Sorter V2 audit](../research/01-sorter-v2-audit.md), [inverted drum analysis](../research/03-inverted-drum-architecture-and-cost.md), [real part distributions](../research/04-part-distributions-and-bin-sizing.md), direct STL slicing of unmodified V2 `stator`/`rotor-faceted`/`rotor-finned` meshes `[C]`, and Sorter V2 lab docs (`c-channel-singulation`, `variants`, `usb`, `camera_modes.py`) `[F]`

## Summary

We propose shrinking `tinysorter` from a floor-standing **`682 × 660 × 1,095 mm` (`493 L`)** wheeled cabinet (`v0.17`) into a true **desktop machine (`~455–465 × 395 mm`, `~583–698 mm` tall, `~105–128 L`)** by keeping only what is necessary to sort real robotics LEGO reliably in Phase 1:

1. **Remove the `Ø600` bottom ring:** use a uniform `Ø380 mm` cylinder of flat-cut, folded corrugated cardboard bins (`5–6×` lower inertia, zero `bottom_deck`/`deck_ribs`/`locators`).
2. **Drop from `3–4` V2 C-channels to `2` (`C3 + C4`):** feed `C3` from a **single-piece, support-free 3D-printed mini helical barrel (`Ø150–160 × 180–190 mm`)** sitting inside the free front-left quadrant of the `454 × 390 mm` top plate. Total motors drop to **`4`**, fitting on **a single `BTT SKR Pico`** running V2's RP2040 firmware natively.
3. **Replace the GT2 belt drive with a top coaxial `NEMA 17 PG5` (`5:1` planetary) + flexible coupler:** mounted isostatically over **`2 × 6204-ZZ` (or `6204-2RS`) bearings** (`20 × 47 × 14 mm`, stocked at Motedis EU) with **one optical slotted homing sensor** (no `AS5600`, no belt, no tensioner, no `152 g` corner bracket, no `Ø35 mm` bearings).
4. **Grade bin widths by part length (`≤ 40 mm` small level vs `41–120 mm` / `65–120 mm` wide top entry):** fit **`24` (`desktop_2lvl`) or `36` (`desktop_3lvl`)** bins on `Ø380 mm` while accommodating straight Technic beams up to **`1×15` (`119 × 8 × 7 mm`)** and long axles (`6L–12L`) without touching V2's C-channel STLs.
5. **Defer Phase-2 polish until bench prototypes validate the mechanics:** no laser-cut wood PCB enclosures, bolted laptop shelf, `5` selectable CAD electronics configurations, Neutrik panel USB port, PSU cradle, swivel casters, or `8` bolted tie saddles in Phase-1 CAD.

## Context

- **Why `v0.17` outgrew its name:** `v0.17` reached `682 × 660 × 1,095 mm`, `30` DXFs, and `874` fasteners (`685` in `c1_c4` + `189` added by the `12`-sheet birch `stave_helical`). Most of that size, part count, and iteration overhead came from solving Phase-2 polish before validating the core machine.
- **Why `2` C-channels (`C3 + C4`) are justified `[F]`:** V2's `lab/c-channel-singulation` documents that inter-stage `80 mm` drops do the separation and notes *"3 in series (2 likely sufficient; 3 is safety margin)"*. In `lab/variants.md` (*Belt feeder*), two V2 builders already feed a metered belt directly into `C3 → C4` (removing `C1` and `C2`), reporting `~4 PPM` with fewer double feeds than bulk-dumping into `C1`.
- **Why `1×15` beams (`119 × 8 × 7 mm`) do not require modifying V2 C-channel STLs `[C]`:** In the aggregated robotics dataset ([document 04](../research/04-part-distributions-and-bin-sizing.md)), `98.3%` (`295/300`) of pieces `> 80 mm` are thin straight `8 × 8 mm` beams and axles (`22%` of bulk volume) rather than spheres. Direct slicing of unmodified V2 STL meshes (`stator-323b2d1f94a5.stl`, `rotor-faceted-9885150edbe4.stl`, `rotor-finned-b8986ea64a9d.stl`) shows:
  - Against the `r = 117.0 mm` stator inner wall, a tangential `1×15` beam requires `24.3 mm` of radial groove (`r_mid_inner = 92.7 mm`). The faceted rotor cone leaves `26.6–35.0 mm` clear at `z = 6–9 mm` (`21.4–24.0 mm` right at `z = 3 mm`).
  - `C4`'s `5` fins sit `72°` apart (`127 mm` chord at `r = 108 mm`), while a `1×15` beam spans `61.1°`, fitting between adjacent fins.
  - At the `41–44°` (`81.9–87.7 mm` chord) exit window, a tangential beam can exit nose-first (`8 mm` wide). Only the `80 mm` inter-channel drop (`119 > 80 mm`) and the `C3` `output-guide` require physical validation (and `C3`'s stand height is ours to raise to `100 mm` without altering any V2 STL).
- **Why `40 mm` is the natural split `[C]`:** Across the aggregated robotics dataset, **`86.3%` of pieces (`69%` of part refs, `57%` of volume)** are `≤ 40 mm` (`79.9%` SPIKE Prime, `86.5%` FLL Challenge, `89.0%` Technic, `87.6%` System). Raising the small-part cutoff from `40` to `48 mm` adds only `+0.7%` of pieces in the robotics sample.
- **Why `1:1` direct drive fails inertia ratio while `5:1 PG5` solves it `[C]`:** On a `Ø380 mm` cardboard drum (`I = 0.068 kg·m²` in use and `0.104 kg·m²` brim-full on 2 levels; `0.093` and `0.142 kg·m²` on 3 levels), a raw `1:1` NEMA 17 (`J_m ≈ 6×10⁻⁶ kg·m²`) yields an `11,359:1–23,665:1` load-to-rotor inertia ratio (`f_n ≈ 2.0–2.9 Hz`) and a coarse `6.0 mm` full-step rim move (`1.8°`). A coaxial `5:1` planetary NEMA 17 (`PG5`) reduces reflected inertia `25×` (`454:1–947:1`), multiplies torque `5×` (`~1.8–2.0 N·m`, `> 8×` margin at `180° / 3 s` including `~0.04 N·m` bearing drag), and sharpens full-step rim resolution to `1.2 mm` (`0.36°`) at roughly the same hardware cost as belt + pulley + tensioner.
- **Camera check `[F]`:** V2 jumped from `720p` (`OV9732`) straight to `4K` (`IMX415`) with no documented `1080p` test (`lab/usb.md`, `camera_modes.py`), even though the software lists `1920×1080` and `2560×1440`. Testing a `1080p`/`2K` module on `C4` for ~50–150 Technic shapes is a high-leverage check before committing to `4K`.

## Proposed decision

### Two presets to model and compare in CAD `v0.18`

Both presets share the same `Ø380 mm` drum, `2020` footprint, `C3 + C4` layout, mini helical feeder, coaxial `NEMA 17 PG5` drive, `2 × 6204` bearings, `1 × SKR Pico` electronics, and folded cardboard bins:

| Parameter | `desktop_2lvl` (`24` bins) | `desktop_3lvl` (`36` bins) |
|---|---|---|
| Footprint (`X × Y`) | `~455 × 395 mm` | `~465 × 395 mm` |
| Feeder plate height | `~295 mm` | `~395–410 mm` |
| Mini-helical loading height | `~430 mm` | `~530–545 mm` |
| `C3` stator rim / lamp top | `~444` / `~583 mm` | `~544–559` / `~683–698 mm` |
| Bounding volume | `~105 L` | `~125–128 L` |
| Level 1 (top, wide direct entry) | `8 × 45°` · `41–120 mm` (`90 mm` tall, `1.01 L` @ `75 mm`) | `8 × 45°` · `65–120 mm` (`85–90 mm` tall, `1.01 L` @ `75 mm`) |
| Level 2 (middle, `70 mm` chute) | — | `12 × 30°` · `41–64 mm` (`75–80 mm` tall, `0.63 L` @ `75 mm`) |
| Bottom level (no flap, fail-safe) | `16 × 22.5°` · `≤ 40 mm` (`85 mm` tall, `0.47 L` @ `70 mm`) | `16 × 22.5°` · `≤ 40 mm` (`75–80 mm` tall, `0.47 L` @ `70 mm`) |
| Chute path below top diverter | Straight `50 × 50 mm` | Stepped `70 → 50 mm` |
| Fixed servos | `1` (native `SKR Pico` pin) | `2` (`PCA9685` or 2nd PWM pin) |
| Separate bins for beams & axles | Groups some long axles | All `1×7–1×15` beams & `6L–12L` axles separated |
| Drum inertia (in use / brim-full) | `0.068` / `0.104 kg·m²` | `0.093` / `0.142 kg·m²` |

### Subsystems

| Subsystem | Decision |
|---|---|
| **Drum & bins** | Uniform `Ø380 mm` (`r_in = 42 mm`, `142 mm` usable radial depth), flat `3 mm` birch or plywood shelves (zero `22°` slant, zero hooks). Folded `1.5–3 mm` corrugated cardboard bins (`139 mm` mouth on `45°`, `92 mm` on `30°`, `68 mm` on `22.5°`), laser half-cut scored or knife-scored, hot-glued corners, supported flat on the shelves. |
| **Top diverter & stepped chute** | One smooth, support-free **FDM transition funnel/diverter** directly under `C4` (avoiding plywood tab-slot snags). The wide top diverter (`1` fixed servo) sends `Level 1` pieces (`1×11/13/15` beams and long parts) straight into the `139 × 142 mm` top bins at `~40°` with **zero vertical shaft**. Only smaller pieces drop into the narrow lower vertical shaft (`50 × 50 mm` in `desktop_2lvl`; stepped `70 → 50 mm` with a second short flap/servo in `desktop_3lvl`). The lowest level always has no flap (power-off fail-safe). |
| **Feeder** | Untouched V2 **`C3 + C4`** (`200.5 mm` center distance, `117.1 mm` `C4`-to-drop, `~215°` `C4` travel, laser-cut `C3` stand adjustable from `80` to `100 mm` drop without editing V2 STLs) fed by a **single-piece, support-free 3D-printed mini helical barrel** (`Ø150–160 × 180–190 mm`, `~1.4–1.7 L` usable tumble capacity, `~220–250 g` PLA, `45°` internal helix + integrated outer gear, fits `220 × 220 mm` bed) sitting inside the free front-left quadrant of the `454 × 390 mm` top plate (zero overhang). |
| **Drive & bearings** | Top coaxial **`NEMA 17 PG5`** (`5:1` planetary, `42 × 42 mm`) + **flexible jaw/Oldham coupler** nestled inside the `Ø84 mm` top core / `80 mm` gap beneath `C3` (`0 mm` added height; motor leads exit right beside `C3`/`C4`). Isostatic shaft support on **`2 × 6204-ZZ` (or `6204-2RS`, `20 × 47 × 14 mm`, Motedis EU)**: bottom fixed axial + radial (`~50 mm` base stack: `10 mm` rubber feet + `20 mm` extrusion + `6 mm` board + `14 mm` bearing), top floating axial + fixed radial; flexible coupler transmits torque only. **One slotted optical homing sensor** (no `AS5600`). |
| **Frame** | Straight-cut 90° `2020` aluminum extrusion (`~5–6 m`, zero tapped holes) on `10 mm` rubber feet (`caster` kits dropped for desktop use). |
| **Phase-1 electronics** | **`1 × BTT SKR Pico`** (4 axes: mini-helical, `C3`, `C4`, drum `PG5`; native V2 RP2040 firmware; `1` native servo pin, `PCA9685` or 2nd PWM pin for `desktop_3lvl`), `2` USB cameras (`C3` `720p` OV9732 + `C4` `1080p`/`2K` vs `4K` pending test `B4`), `2` PWM-dimmed `24 V` LED rings, `24 → 6 V` servo buck, certified external **`24 V 120 W` PSU** (non-negotiable, `psu_cuts == 0`), existing laptop on the desk beside the machine. Transparent safety guard + interlock remains mandatory before classroom or minor use. |
| **Deferred to Phase 2** | Laser-cut wood PCB enclosures, bolted laptop shelf, `5` selectable CAD electronics configurations, Neutrik D-type panel USB port, `6 mm` birch PSU cradle, swivel casters, `8` bolted tie saddles, glued birch bin sets. |
| **Cost reporting** | Headline build-cost totals remain omitted from `README.md` until a physical prototype is built and real vendor quotes, shipping, and laser-cutting costs are verified. `bom.py` unit and pack estimates will be re-audited during `v0.18`. |

### Retained non-negotiable engineering rules

1. Zero cables, sensors, or actuators rotate; continuous 360° drum rotation with no hard stop.
2. Untouched V2 C-channel STLs (only `C3` and `C4` used).
3. Certified external `24 V 120 W` PSU stays unmodified (`psu_cuts == 0`).
4. Zero heat-set inserts, zero tapped or drilled aluminum, zero helical threads modeled in CAD, zero laser-cut PVC, `0 mm²` FDM overhang, `mp_context="spawn"`.
5. Power-off fail-safe: falling pieces always reach the lowest level.

## Mandatory bench tests before full build

| Test | Question | Pass threshold |
|---:|---|---|
| **B1** | Do `1×11 / 1×13 / 1×15` beams (`87–119 × 8 × 7 mm`) and `10–12L` axles pass untouched V2 `C3 → C4` cleanly at `80 mm` drop? | `≥ 19/20` traversals without jamming (if tail hangs during drop, raise `C3` stand to `100 mm` and re-test) |
| **B2** | Does the single-piece 3D-printed `Ø155 × 185 mm` mini helical meter mixed robotics parts (incl. `1×15`) smoothly into `C3`? | Steady dribble into `C3` without bridging or stalling |
| **B3** | Do folded cardboard bins (`45°`, `30°`, `22.5°`) + FDM stepped chute (`50 mm` / `70 mm`) catch drops without bouncing out or snagging? | `≥ 19/20` hits in target bin across all levels |
| **B4** | Does a `1080p`/`2K` module on `C4` match `4K` on ~50–150 Technic parts (`≥ 50%` black + Light Bluish Gray)? | `≥ 95%` classification accuracy |
| **B5** | Does coaxial `NEMA 17 PG5` + flexible coupler on `2 × 6204-ZZ` index a weighted `Ø380 mm` drum (`5–7 kg`) cleanly? | `180°` in `2.5–3.0 s`, zero missed steps, `< 0.3 s` settling, `±3 mm` rim alignment |

## Accepted risks

| Risk | Why we accept it | Warning sign and mitigation |
|---|---|---|
| More double feeds with `2` C-channels (`C3 + C4`) vs `3` | Two V2 builders already run `C3 + C4` with metered input; double feeds route to review instead of jamming | High double-feed rate in `B2`: slow the mini-helical rotation or add a lower baffle/lip |
| `1×15` tail catches `C3` rim during `80 mm` drop | `119 mm > 80 mm`, though tangential exit clears the bore | Fails `B1`: raise the laser-cut `C3` stand from `80` to `100 mm` (no V2 STL change) |
| `PG5` planetary backlash (`≤ 1°` ≈ `3.3 mm` at `Ø380`) | Small compared to bin-mouth margins (`50 mm` chute in `68 mm` mouth) | Alignment drift in `B5`: approach bins from one consistent direction on the final step |
| `PG5` gearbox noise or axial shaft binding | Keeps torque margin `> 8×` and removes belt/tensioner hardware | Binding or noise in `B5`: use a true Oldham/jaw coupler and verify only the bottom `6204` is axially captured |
| Corrugated cardboard wear over time | Fast, cheap, flat-cut replacement; proven in V2 | Sagging walls after repeated emptying: thicker `3 mm` double-wall flute or switch worn bays to birch |
| `1080p` camera misses subtle printed tiles or tiny pins | Robotics Technic collections rely on shape + color across ~50–150 refs, not 70k BrickLink tiles | Fails `B4`: upgrade only `C4` to `IMX415 4K` (same lamp mount) |

## v0.24 spacious desktop addendum (2026-12-29)

After reviewing `v0.23` (`500 × 395 mm`, `Ø380 mm` drum, `6 × 60°` Level 1, `0–1.6 mm` edge slack), the project owner explicitly authorized expanding the Phase-1 desktop envelope to **`620 × 480 mm` (cap `<= 640 × 500 mm`)** with a **`Ø430 mm` drum (`R = 215 mm`)**:

1. **Restored `8 × 45°` Level 1 (`36` bins on `desktop_3lvl`, `24` bins on `desktop_2lvl`):** keeps flat `1×15` beams clear across every `0°–90°` angle (`6.05 mm` least room at `65°`, live landings `4.76 / 4.77 mm` without turning), brings `5×7` frames cleanly inside Level 2 (`12 × 30°`, `4.88 mm` least room), and lifts bin payloads to `0.63 / 0.41 / 0.31 L` (`3lvl`) and `0.70 / 0.41 L` (`2lvl`).
2. **Laser-bed strategy:** `feeder_plate` cuts in **2 halves (`323 / 297 × 480 mm`)** on standard `600 × 500 mm` FabLab laser beds, or **4 quadrants (`<= 323 × 240 mm`)** on `400 × 300 mm` hobby beds. `Ø430 mm` shelves cut cleanly in `90°` quadrants (`215 × 215 mm`) aligning directly with `8`, `12`, and `16` bin walls. All printed parts (`chute_halves <= 199.5 mm`, `helical_barrel = 215 mm`) remain strictly `<= 220 × 220 mm`.
3. **Zero-step vertical back chute & pulled-back `C4`:** `0°` flat vertical outer back wall with `0 mm` step (`158 × 150 mm` / `237.6 cm²` mouth, `22.8%` `C4` blockage, `Ø121.3 mm` vertical ball drop, `180° / 180°` yaw spans, `C3 = 290°` / `C4 = 245°` travel, `30.6 mm` plate border, `>= 20.5 mm` channel/helix edge buffers).
4. **Compact `< 220 mm` motor brackets, untouched V2 `stator` + `rotor`:** direct STL slicing of V2's `nema-bracket` (`256 mm`, too large for `220 mm` beds) and `stator` (`224°–266°` skirt cutout at `-46.6°`) showed `C4`'s stock motor lands directly over the chute mouth. `C3_nema17` tucks beneath `C3` (`r = 55 mm`, inside the `80 mm` stand) and `C4_nema17` sits above the plate at `+165°` (`141.4 mm` stock gear radius, `152 mm` from the mouth) using redesigned `< 220 mm` Phase-3 brackets while leaving V2 `stator` and `rotor` STLs untouched.
5. **Drive headroom retained:** `NEMA 17 PG5` (`5.18:1`) stays well within torque budget (`4.15×` running margin on `desktop_3lvl`, `5.01×` on `desktop_2lvl`; `7 / 6 mm` above Level-1 bins).

## v0.25 radial-C4, +Y electronics & raised-front addendum (2026-12-29)

Building on `v0.24`'s `Ø430 mm` drum and `8 × 45°` Level-1 bins, **`v0.25.0`** resolves sideways `1×15` beam entry, moves electronics onto the elongated `+Y` wall, and raises bin fronts to reclaim dead space beneath each upper shelf `[C]`:

1. **Asymmetric `600 × 525 mm` frame & `+Y` electronics bay:** `frame_x = (-245, 355)`, `frame_y = (-240, 285)` (cap **`<= 610 × 525 mm`**), shortening `−X` while placing `keepout_psu`, `keepout_electronics`, and `keepout_wiring` along `+Y` (`75.5 / 25.5 mm` off the drum, `psu_cuts == 0`). `feeder_plate` cuts into `283 / 317 × 525 mm` FabLab halves or four hobby quarters **`<= 317 × 262.5 mm`** (`<= 400 × 300 mm`), with `90°` `215 × 215 mm` shelves unchanged.
2. **Radial `+Y` `C4` (`c4_at = (203, 143.5)`, `c4_exit = -78°`, `chute_angle = -4°`):** CW-rotating `C4` ejects tangential `1×15` beams **nose-first radially** into Bin 1 (`landing_along_exit_tangent = 10.51 mm` vs `4.76 mm`, `beam_to_cheek_mm = 21.94 mm` vs `~1.4 mm`), cuts `C4` mouth blockage to **`20.7%`** (`Ø120.0 mm` vertical ball drop, `180° / 180°` yaw spans), and lengthens `C4` travel to **`258°`** (`C3 = 272°`, `barrel_to_c3_rim = 9.79 mm`, `51.5 mm` plate border). `C4_nema17` moves to **`+131°`** on the stock `141.4 mm` radius (`19.7 mm` from plate edge, `152.0 mm` from mouth).
3. **Raised `front_height` & honest drop-cone payload:** `front_height` increases to **`50 / 50 / 50 mm`** (`desktop_3lvl`) and **`54 / 54 mm`** (`desktop_2lvl`), lifting total height to **`832 / 683 mm`** (loading `706 / 557 mm`) while keeping `chute_halves` at **`185.0 / 215.5 mm <= 220 mm`**. `bins.py:payload()` replaces the wall-hugging wedge with a 3D drop-zone cone (`repose_deg = 25°`), yielding **`0.68 / 0.48 / 0.36 L`** (`3lvl`) and **`0.73 / 0.39 L`** (`2lvl`), alongside flat-fill **`0.62 / 0.39 / 0.28 L`** and **`0.68 / 0.31 L`**.
4. **Drive & stability headroom:** `NEMA 17 PG5` (`5.18:1`) delivers **`3.67× / 4.88×`** running margins (`23 / 21 mm` above Level-1 bins); tipping margins improve to **`245.0 / 241.6 mm`** (`53.7 / 65.4 N`).

## v0.26 aligned-chute, compact `565 × 505 mm` & dead-corner PSU addendum (2026-12-31)

First milestone executed by **Astra 6.3 (`gpt-6.3-astra`)** with open Phase-1 optimization freedom on `Ø430 mm` / `8 × 45°` Level 1 (shapes-only sorting target, `part_ref`):

1. **Aligned `0°` chute & compact `565 × 505 mm` frame (`−9.4%` area):** `frame_x = (-240, 325)`, `frame_y = (-240, 265)` with four full-height `2020` corner posts and `525 / 465 mm` beams (`21.0 mm` plate border, `18.0 mm` chute-to-frame clearance). `feeder_plate` splits into `278 / 287 × 505 mm` halves or four hobby quarters `<= 287 × 252.5 mm` (`<= 400 × 300 mm`), with `90°` `215 × 215 mm` shelves unchanged.
2. **Under-`C3` `C4_nema17` & two-row `(−X, +Y)` dead-corner bay:** moving `C4_nema17` to `+240°` (`141.4 mm` stock radius, `40.0 mm` below `C3_stator`, `16.5 mm` from `c3_column_1`, `73.18 mm` from plate edge) freed `+Y`; PSU (`67 × 35 × 197 mm`, unmodified, `psu_cuts == 0`) and electronics (`120 × 45 × 263 mm`) now pack in two rows inside `(−X, +Y)` clearing the drum by `29.76 / 24.64 mm` (`wiring` `53.49 mm`, `7.0 mm` PSU↔electronics gap).
3. **Asymmetric mouth flare (`277.1 cm²`) & `chute_depth = 80 mm`:** flaring only `−X` / `−Y` at `48.2°` with a `10.0 mm` `mouth_support` plate strip over `+Y` (widening below with zero ledge) pulls `c4_at` to `(189.5, 129.5)` (`c4_exit = −75°`), cutting `C4` blockage to **`19.1%`**, growing straight-down drop to **`Ø132.41 mm`**, radial `1×15` landing to **`12.34 mm`**, `beam_to_cheek_mm` to **`32.72 mm`**, and `flap_1` to `101.35 mm` (`C3/C4` travel `265.8° / 255.0°`, `7.09 mm` barrel↔`C3` rim).
4. **`42 / 48 mm` front elbow & exact `5.18:1` drive math:** `front_height = 42/42/42` (`3lvl`) and `48/48` (`2lvl`) lowers overall height to **`815.4 / 678.4 mm`** (loading `689 / 552 mm`, `chute_halves = 184.0 / 207.5 mm <= 212 mm` guard; drop-cone payloads **`0.56 / 0.41 / 0.32 L`** & **`0.65 / 0.36 L`**, flat **`0.51 / 0.31 / 0.23 L`** & **`0.59 / 0.27 L`**). Updating `reduction = 5.18` gives **`4.18× / 5.39×`** running torque margin (`1.30 mm` / `0.3475°` full step, `22 mm` vertical above L1) and **`232.0 / 229.5 mm`** (`51.2 / 61.4 N`) tipping margin.

## v0.27 wider `84 / 60 mm` lower chute, top-deck electronics, `−X` side PSU & upper homing addendum (2026-12-31)

Executed by **Astra 6.3 (`gpt-6.3-astra`, `reasoningEffort: medium`)** with `+0 mm` footprint or height change (`565 × 505 × 815.4 / 678.4 mm`):

1. **Lower chute widened `+20%` for `Ø430 mm`:** `chute_middle` **`70 → 84 mm`** (`7.37 mm / 1.99°` lip slack, `4.37 mm / 1.25°` `15 mm` inward; `5×7` frames gain `16.5 mm` width margin) and `chute_lower` **`50 → 60 mm`** (`6.22 mm / 1.70°` lip, `4.00 mm / 1.15°` inward; also Level 2 on `desktop_2lvl`). The `L2 → L3` transition drops to `lip(2)[1] - lip_edge - 1.5` so the full `84 mm` lip stays unpinched at `48.2°` (`chute_halves = 184.0 / 207.5 mm` on `3lvl`, `190.0 / 58.5 mm` on `2lvl`).
2. **Top-deck electronics & compact grommet:** `keepout_electronics` moves onto the empty front-left **`(−X, −Y)`** deck (`120 × 210 × 58 mm`, `1.46 L`, `>= 41.1 mm` clear of helix + cradle, below both camera sight cones; closed lid required in Phase 3 against spilled LEGO). `keepout_wiring` shrinks to a **`24 × 16 mm`** low-voltage grommet directly beneath it (`2304 mm³` crossing vs `5280 mm³`, `60.83 mm` off drum).
3. **Upright `−X` rear-left PSU:** unmodified certified `24 V 120 W` PSU (`35 × 67 × 197 mm` incl. plugs, `psu_cuts == 0`) mounts upright on the `−X` frame wall (`z = 30–227 mm`, `5.0 mm` off `post_2`, **`53.24 mm`** off drum vs `29.76 mm`), routing AC out at desk level and only one thin `24 V` DC lead up the `−X` post.
4. **Upper homing sensor & passive lower half:** `index_sensor` hangs downward from `upper_mount` inside `r <= 36 mm` (`8.44 mm` clear of `bin_L1_1`, `53.0 mm` above `shelf`), reading a square-keyed `top_journal` finger (`FLAG_R = 29.5 mm`, **`60°`** index pulse unchanged). `LOWER_MOUNT` shrinks symmetrically to `(−28, 28, 28)` — leaving zero wiring on the lower bearing housing.

## v0.28 optimal `−90°` radial `C4` & throat-centered discharge addendum (2026-12-31)

Executed by **Astra 6.3 (`gpt-6.3-astra`, `reasoningEffort: medium`)** at `+0 mm` height (`815.4 / 678.4 mm`, `under_plate = 511 / 374 mm`):

1. **Throat-centered `−90°` radial `C4`:** `c4_at = (231.0, 129.5)`, `c4_exit = −90.0°` (`0.16 mm` from throat midpoint, `7 mm` past `hinge_1`, **`0°` exit skew** cutting `1×15` lateral footprint `38.6 → 8.0 mm`). Keeping `mouth_support = 10.0 mm` yields `21.4%` blockage, `Ø125.66 mm` vertical drop, **`29.17 mm`** exit-arc margin (`+68%`), **`13.40 mm`** throat margin (`2.5×`), **`14.64 mm`** radial landing, and **`43.51 mm`** cheek clearance.
2. **Minimal frame growth & re-optimized top deck:** `c3_bearing = 178°`, `helical_heading = 102°`, `MOTOR_SPOTS["C4"] = (141.4, 253.0, 253.0)` (`40.0 mm` below `C3_stator`, `16.5 mm` from `c3_column_1`) keep **`C3 / C4` travel at `260.79° / 268.0°`**, `barrel_to_c3_rim = 7.09 mm`, `electronics_to_helix = 60.14 mm`, and `psu_to_drum = 57.81 mm` inside **`606 × 512 mm`** (`+41 × +7 mm`; `566 / 472 mm` beams, `278 / 328 × 512 mm` halves, **`<= 328 × 256 mm`** hobby quarters).
3. **Honest crosswise `−Y` flare drop:** `beam_drop(90)` now follows the real path entering beside `C4`'s rotor at `y = −35.67 mm` (`3.07 mm` tightest clearance), sliding down the `48.2°` `−Y` flare into the throat, and passing full OCCT sweep verification into Bin 1.
4. **Phase-1 baseline frozen (`v0.28.0`):** both the non-cuboid 4-post spike (`−17.25%` post-hull under unchanged `606 × 512 mm` envelope) and the `Ø380 mm` canted-bin / off-center-chute analysis (`586 × 516 mm` with top-deck electronics `[C]`) were evaluated and rejected on real footprint ROI and post-build iteration room; the project owner froze **`v0.28.0` (`Ø430 mm`, `606 × 512 mm`)** as the **Phase-1 concept baseline** for the first physical prototype (footprint reduction deferred until after physical build/testing).

## Conditions to move to `Accepted`

1. CAD `v0.18` generates, checks, and renders both `desktop_2lvl` and `desktop_3lvl` presets cleanly (`bom.py` re-audited with realistic unit/pack pricing).
2. Owner picks one preset (`desktop_2lvl` or `desktop_3lvl`) for the first physical build.
3. Results of bench tests **B1–B5** are recorded in a prototyping report / devlog.
