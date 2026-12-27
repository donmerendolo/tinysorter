# ADR 0002 · Inverted drum architecture

- **Status:** `Superseded` *(by [ADR 0003](0003-desktop-compact-architecture.md); retained as historical specification for parametric CAD `v0.17`: `2+1` baseline, 2 feeders sharing a unified `C2–C4` layout (`c1_c4` + removable-cap all-birch `stave_helical`), zero-drill ISO **`6807-2RS` + `51107`** bottom bearing stack with `±2 mm` self-alignment (zero Lazy Susan), `32` fastener SKUs (zero `M2`, `90` CSKs, zero in `3 mm` covers/cradle/frame plates), 5 orthogonal modeled electronics choices (`None` + 4 setups on one universal `-X` `6 mm` plate with modeled `KCD1` `24 V` master switch, USB-B panel port, `4 ×` WAGO 221-415, PWM LEDs & `5 V`-powered USB hub), bolted `6 mm` birch laptop shelf (`0 mm` overhang), zero-glue shear-tabbed front-bolted `3 mm` birch PCB enclosures (`≥ 22 mm` terminal clearance) + `24 V` `4010` fan, zero-glue `6 mm` birch `psu_cradle` (`60.5 mm` DC bend space), chute-post `24 → 6 V 5 A` servo buck, spiral `2020` clips + `8` top/bottom tie saddles, `8` identical caster plates through-bolted with flush `M5 × 16` (zero glue, zero tapped aluminum), stub `Ø3 × 40 mm` D-shaft flap pivots, anti-bounce `hood_visor`s, smoothed `152 g` `motor_bracket` with integrated belt guard, `21` unified commercial `MODULES`, `M5 × 50` through-bolts, `calibration_3mm/6mm` coupons, `30` DXFs, `247` checks (`123` core + `124` release); physical tests pending)*
- **Date:** 2026-12-27
- **Decider:** project owner
- **Supersedes:** [ADR 0001](0001-fll-scope-and-design-principles.md) on architecture, control board and audience
- **Evidence:** [original sketch](../concepts/idea-tinysorter.pdf), [inverted drum analysis](../research/03-inverted-drum-architecture-and-cost.md), [real part distributions](../research/04-part-distributions-and-bin-sizing.md), [CAD v0.1–v0.3](../devlog/003-parametric-cad-v01-to-v03.md), [CAD v0.4](../devlog/004-cad-v04-manufacturable-detail.md), [CAD v0.5](../devlog/005-cad-v05-two-plus-one-and-split-chute.md), [CAD v0.6](../devlog/006-cad-v06-hub-dxf-and-belt-tensioner.md), [CAD v0.7](../devlog/007-cad-v07-fasteners-fillets-and-bom.md), [CAD v0.8](../devlog/008-cad-v08-five-feeder-comparison.md), [CAD v0.9](../devlog/009-cad-v09-short-helicals-support-free-and-packs.md), [CAD v0.10](../devlog/010-cad-v10-bom-thumbnails-and-viewer-focus.md), [CAD v0.11](../devlog/011-cad-v11-shingle-staves-6mm-stands-and-modular-plate.md), [CAD v0.12](../devlog/012-cad-v012-nema17-drum-involute-gear-washers-and-mobile-viewer.md), [CAD v0.13](../devlog/013-cad-v013-dfm-overhaul-casters-electronics-bay-and-fast-tests.md), [CAD v0.14](../devlog/014-cad-v014-modeled-electronics-configurations-and-viewer-dedup.md), [CAD v0.15](../devlog/015-cad-v015-laptop-shelf-vented-enclosures-chute-buck-integrated-guard-and-usb-port.md), [CAD v0.16](../devlog/016-cad-v016-zero-glue-enclosures-psu-cradle-top-deck-cables-caster-bolts-and-modules.md) and [CAD v0.17](../devlog/017-cad-v017-iso-bottom-bearing-fastener-pruning-calibration-coupons-and-electronics-hardening.md)

## Summary

We propose inverting Sorter V2's kinematics: **the passive bin drum rotates while the vertical drop chute, diverter flaps, servos, feeder, cameras and all wiring stay fixed**.

This yields multiple levels, continuous 360° rotation with no hard stop, and **zero moving parts mounted on moving parts**. Session 2 estimated a **3+1-level** all-new build at roughly **310–350 EUR** `[E]` (whole-pack catalog benchmark ≈ **640–650 USD**); the exact **CAD-derived `2+1` BOM (`v0.17`, `laptop_5axis` baseline)** totals **531–538 EUR `[E]`** exact count (**557–575 EUR `[E]`** with spare hardware packs) including zero-glue through-bolted total-lock casters, zero-drill ISO `6807-2RS + 51107` bottom bearings, `32` corner brackets, universal `-X` electronics plate with modeled `KCD1` `24 V` master switch + `2 A` fuse and USB-B panel port, bolted laptop shelf, zero-glue front-bolted birch PCB covers + `4010` fan, `6 mm` birch PSU cradle + DIN-4 adapter + `4 ×` WAGO 221-415, dedicated chute-post `6 V` servo buck, `5 V`-powered USB hub, `8 mm` PCB standoffs, `8` top/bottom zip-tie saddles, washers, consumables, ferrules & wire, certified PSU, calibration coupons, and birch blanks (**465–469 EUR `[E]`** using verified EU packs/kits, or **442–446 EUR `[E]`** with optional non-safety cuts such as cardboard bins and a reused powered USB hub).

The baseline architecture adopts the owner's confirmed choices: **2 upper small-part levels + 1 rotating multi-sector bottom level (`2+1`, 28 bins; `3+1` remains parametrically verified)**, a **rotating 2020 aluminum central shaft aligned squarely (`0°/90°`) with the 4 shared divider/rib planes**, a **NEMA 17 base motor** sharing the EU 5-pack across all 5 steppers (`2.36×` margin at `180° / 3 s`, `2.27×` on `3+1`; limit driver current to ~65%), a **24-slot (15°) combinable modular bin grid**, a **wide base** covering at least the drum diameter, and **V2's 80 mm C-channels untouched**. In `2+1`, the 6–8 spare large `1.27 L` bottom bins take bulky small parts (such as 3×5 L-beams, perpendicular connectors, and 2L pins) directly without opening any flap, keeping ~22–24 categories cleanly inside 28 bins.

Nothing has been built yet. Cardboard bench tests D1 to D3 can validate—or break—the core chute and bounce assumptions before committing to full manufacturing.

## Context

- **ADR 0001 cut too deep.** Keeping zero moving parts on moving parts inside V2's rotating-chute paradigm forced a single layer with 12 bins. Total cost dropped, yet cost per bin stayed at 50 USD—higher than a 3-layer V2 with 54 bins (35 USD).
- **The project owner broke the paradigm.** The [one-page sketch](../concepts/idea-tinysorter.pdf) rotates the bins instead of the chute, removing the conflict between multiple levels and stationary electronics.
- **Real part data validated V2's feeder.** Across 7,200 real pieces from 13 private robotics designs ([document 04](../research/04-part-distributions-and-bin-sizing.md)), **93.3% pass V2's 80 mm C-channels** (90.4%–97.6% across official Rebrickable cohorts). Only 4.2% exceed 80 mm by count (278 of 300 are straight 1×11/13/15 beams), though they take up 22% of volume.
- **Right-sizing matters.** Trying to sort all 13 attachments in a single unattended dump oversizes the machine; stepping down from `4+1` to `3+1` lowers loading height by 140 mm, removes one servo, and keeps the footprint compact.
- **V2's catalog carries an Amazon markup.** Auditing V2's vendor links revealed heavy reliance on Amazon US/DE, inflating whole-pack benchmarks far above direct EU/global electronics, motor and extrusion suppliers.
- **Electronics and software should not dictate early mechanics.** The owner kept the control board open and deferred software to a later phase.

## Proposed decision

### Architecture

| Part | Decision |
|---|---|
| Levels | **2 upper small-part levels + 1 rotating multi-sector bottom level (`2+1`, 28 bins)** *(default since CAD v0.5; `3+1` remains parametrically supported & tested)*, vertically scalable in **194 mm** increments |
| Central shaft | **Rotating `572 mm` 2020 aluminum extrusion shaft aligned squarely (`GRID_ORIGIN_DEG = 0°`) with the 4 shared upper/bottom divider and `deck_rib` planes** (`−22.5°` upper / `−15°` bottom index angles); plywood drum rings mount on compact T-slot clamp collars (`28.3 g`/level FDM) with captured M3 nuts and **`hub_step` raised `+14 mm` (`z = 14..17 mm`) on a `11.4 g` `hub_spacer`** (`M3 × 30` bolts, `6.5 mm` overlap during `10.5 mm` bin lift), positioned with laser-cut gauges/shims (`hub_assembly_gauge_3mm.dxf`). Supported axially and radially at the bottom by a **zero-drill ISO `6807-2RS` + `51107` thrust bearing stack** (`51107` bearing directly on `base_board`, `1.2 mm` PETG `bottom_collar`, second `6807-2RS` beside the belt midplane inside `bottom_bearing_housing` on `Ø9.5 mm` `±2 mm` self-alignment holes with `m5_penny` + `M5 × 16` from below; `drive_wheel_188t` integrates the `Ø34.75 mm` journal and optical index flag — **zero Lazy Susan, zero drilled metal**) and radially at the top via a printed collar inside a fixed **`6807-2RS` bearing** (`35 × 47 × 7 mm`, `3.57 mm` min collar wall, `5.5 mm` housing wall, **`2 × M5 × 50` through-bolts** + split 2-pad `3 mm` birch `bearing_shim` to `gantry_beam`, **4 captured M3 nuts — zero heat-set inserts**), plus a solid **`Ø8 × 2.5 mm` magnet cap (`2.47 mm` min wall, brass/nylon M3 grub + captured nut recommended)** under a **2-part self-registering AS5600 holder** (`2 mm` round register, `1.5 mm` fixed gap, **`2 × M3 × 10`** CSK from below with `3.8 mm` wall, zero `M2`, tie ear) and eared slotted optical index sensor |
| Base motor | **NEMA 17** (`0.40 N·m` holding, `0.20 N·m` dynamic, 5th motor from the `5 × NEMA 17` EU pack) on a **support-free PETG `motor_bracket` with smoothed continuous belt guard (`152 g`, `4.2 mm` / `4.19 mm` fine-sampled min wall, `R40/R50` curved skirts blending into ribs, nose at `r = 305.5 mm`, `5.6–7.0 mm` belt clearance over `±9 mm`, `4 × M5 × 50` top-down through-bolts, `3 mm` birch `motor_shim`, tie ear)** with `±9 mm` slots, wide DIN 9021 washers, and a **reinforced pull-type `M5 × 50` screw belt tensioner** (`5.0 mm` min wall, `7 mm` web, `M5` washers under head and nut), driving a standard **`960-2GT-10`** (`+1.63 mm`) or **`950-2GT-10`** (`−3.43 mm`) belt. At `9.4:1` and `180° / 3 s`: **`2.36×`** margin on `2+1` (**`2.27×`** on `3+1`), **`13.3 N`** pull (`3.29×` vs `43.7 N` rated). **Limit TMC2209 current to ~65%** (`31.4 N` limit vs `62.8 N` full holding pull) |
| Bin grid | **24-slot (15°) combinable modular angular grid** (`45°`, `60°` or `90°` on upper `Ø360` levels; **`30°` dropped on upper levels** to keep a straight `90 × 90 mm` chute; **`12 × 30°` bottom ring at `Ø600`**, giving **28 total bins** in `2+1`, 36 in `3+1`) |
| Bottom level | **Rotating `Ø600` multi-sector ring** (`12 × 30°`, no flap) on a **circular `Ø598 mm` `bottom_deck_6mm.dxf`**, sorting `49–80 mm` pieces automatically (verified with `Ø80 mm` sphere) plus bulky high-volume small parts routed directly without opening a flap, with hole-free laser-cut bin floors located by **12 interlocking `3 mm` ring segments** keyed through tabs rising from the 12 `deck_ribs` (`deck_ribs_6mm.dxf`). Spare sectors hold hand-placed `> 80 mm` pieces |
| Base footprint | **Wide base** (`682 × 660 mm` overall, `660 × 660 mm` frame) on **4 × total-lock `Ø40 mm` PU swivel casters** bolted to **`8` identical `6 mm` birch corner plates** (`caster_plates_6mm.dxf`, zero glue, zero tapped aluminum) clamped with `16 ×` flush `M5 × 16` countersunk screws through both plates (`1.7 mm` clear of 2020 slot floor) |
| Drop chute | Vertical, **two-piece laser-cut `3 mm` birch plywood** chute (`398 mm` upper flush under `feeder_plate` + lower cuff, flush `90 × 90 mm` butt joint with external splice plates, `91 × 91 mm` plate opening, **zip-tie ears on chute & brackets**; fits `400 × 300 mm` beds as `chute_upper_3mm.dxf` + `chute_lower_3mm.dxf`), with **modular 5-panel + `hood_visor` laser-cut `3 mm` closed mouths** (`40.0°` lip, **`55.1 mm` throat**, downward-sloped anti-bounce visor reaching `r = 95 mm` `6.2 mm` above bins; remove flap-open bottom-up) |
| Diverter flaps | **2 fixed-servo flaps** (one per upper level in `2+1`), hinged at the bottom (`11.24 mm` clear of `C4`, `2.24 mm` below `feeder_plate`), normally closed; only one opens at a time. **Stub commercial `Ø3 × 40 mm` D-shaft (`+Y` servo side, `20 mm` blind D-socket)** + **`Ø3 × 20 mm` dowel pin (`−Y` free side, `rod_collar`)** in **flanged bushings / `Ø7 mm` seats** (zero hand filing, zero jaws, zero internal flap screws), **`0.5 mm` side gap + `1.7 mm` anti-wedge rebate** (PTFE/UHMW-PE tape spec), downward `3 mm` shingle overlap onto the `40°` lip, and **external `16 mm` RC pushrod linkage** with M3 locknuts (`M3 × 35` servo screws) |
| Frame | Straight-cut 90° 2020 aluminum extrusion (`10.602 m`, **zero tapped bores**) with **`32` corner brackets** (symmetric opposing brackets on `base_cross_beam`, `gantry_beam`, and `chute_post`), flat board panels, **`727 mm` desk-height `feeder_plate`** (plain `±210 mm` frame bolts using `M5 × 16` button heads on `2 ×` washers, rounded rear-right cable slot), bolted **`laptop_shelf_6mm.dxf`** (`790 mm` deep with shelf, `682 mm` without; `laptop_5axis` only), a universal **`396 × 296 × 6 mm` `-X` electronics plate** (`≥ 6.25 mm` ligaments except inherent `1.71 mm` inside Neutrik D-type panel USB-B cutout; zero countersinks; modeled `KCD1` `24 V` master rocker switch + `2 A` inline aux fuse; VESA `75/100`, RPi 5, Orange Pi 5, `102 × 76` 5-axis mainboard, dual vertical SKR Pico, PCA9685, `6 mm` birch `psu_cradle` + `60.5 mm` DC bend space + downward `5 V`-powered `usb_hub` + `4 ×` WAGO 221-415), zero-glue shear-tabbed front-bolted `electronics_box_3mm.dxf` (`191 × 192 × 50 mm`, `≥ 22 mm` clearances, `17 mm` notches, zero countersinks, `4010` `24 V` fan) + optional `opi_box_3mm.dxf`, chute-post `24 → 6 V 5 A` servo buck, `6 ×` spiral **`cable_clip_2020`** (`0 mm²` overhang) + `8 ×` top/under-plate M3 zip-tie saddles |
| Feeder | **Two presets on the shared `727 mm` `feeder_plate` with an identical unified `C2 → C3 → C4` layout** (all strictly inside the plate, zero `C4` overhang, **`189 mm` empty `-X` laptop strip**): **`c1_c4`** (untouched V2 reference, `1.23 m`, `8.5 L`) and **`stave_helical`** (removable-cap all-birch barrel: `280 mm`, 8 flat staves **positively retained inward at both ends** (`cartridge_mouth_ring` + rear lock), dual octagonal `6 mm` hoops + `cartridge_rear_lock` bayonet + removable `3 mm` `cartridge_back_cap`, `13` butt-mitred `17.77°` baffles with `baffle 12` **`0.344 mm` from the mouth**, **`20°` involute `84T/20T` gear (`ε = 1.69`, `1.74 mm` pinion tip) + `12 mm` smooth rolling track**, **`3.45×` NEMA 17 margin**, `19 g` `drive_pinion`, **two symmetric rear `608` axial thrust rollers (`r = 87.9 mm, ±47°`, `1.083×` ratio)** on `thrust_arm`s, single-length `M8 × 40` + washers on all 5 axles, `833 mm` seat, `2.2 L` tumbling / `2.8 L` to lip). Shares **`6 mm` birch C2/C3 stands** (with zip-tie slots), **tabbed removable `6 mm` `feeder_subplate_6mm.dxf`**, loose `79 mm` **`table_sieve_3mm.dxf`**, **`drill_template_3mm.dxf`** (`397 × 294 mm`), and **`calibration_3mm/6mm.dxf`** test coupons |
| Bins | **Laser-cut 3 mm birch plywood** (never MDF on hooks or hub rings), tab-and-slot, `22°` upper slant (`0.52 L` heap / `0.475 L` flat brim-full; **`≥ 14.8 mm`** worst-case front-loaded tipping margin), removable one-handed without tools; optional internal EVA/TPU pad (`eva_thickness = 0.0` default; back wall upper, floor-only bottom) |

Five checkable design rules:

1. No cable, sensor or actuator rotates.
2. The drum rotates continuously in both directions with no hard stop.
3. The drop chute detaches without loosening the structural frame.
4. Without power, every falling piece reaches the bottom level.
5. Every extrusion cut is 90° and every sheet cut is straight.

### Changes to the seven principles

| # | Principle | ADR 0001 | Now |
|---:|---|---|---|
| 1 | Separate function from structure | Flat boards | Same, with a 2020 extrusion frame. The drop chute carries no structural load |
| 2 | Reduce what moves | 1 layer and 0 servos | **2 fixed servos** for `2+1` (`3` for `3+1`) + 1 rotating bottom level |
| 3 | Nothing moving on something moving | One exception in tier C | **No exceptions** |
| 4 | Keep the C-channels | C2, C3 and C4 | **C2–C4 untouched** (80 mm limit validated by document 04; laser-cut C2/C3 birch stands keep V2's 80 mm drops & adapters) |
| 5 | Load from below | "Trommel" | **Short zero-shear rotating helical drum** (flat-pack rolled or polygonal stave barrel) replacing C1 |
| 6 | Make it smaller | 560 × 560 mm tabletop base | Floor-standing with wide base covering the drum; **`2+1`** keeps mouth at `1.16 m` with C1 (`~0.76 m` seat with short lift-off helical cartridge). With laser-cut C2/C3 stands, only V2's three `240 mm` stators exceed `235 × 235 mm` beds |
| 7 | Simple, cheap parts | M3 and M5 only; SKR Pico | M3 and M5 only; **control board open**; smart non-Amazon sourcing |

### Manufacturing processes

Same as V2 and nothing harder: 90° cut 2020 extrusion, FDM printing for functional parts only, straight/laser-cut **3 mm birch plywood** (no MDF for structural hooks, tabs or hub rings), optional cardboard prototype bins, and standard fasteners. Commercial PVC pipe enters with the lift-off helical cartridge. **No CNC, no welding and no heat-set inserts** in any new part.

**CAD modeling rule:** **never model helical threads** on screws, nuts, or heat-set inserts. Represent fasteners with smooth nominal cylinders, cones, and hex prisms only to keep CAD, STEP, GLB and viewer meshes fast and clean (enforced by `test_fasteners_have_no_helical_threads`).

### Electronics and software

- **Control board remains open.** Reserve a 200 × 120 mm bay with pluggable harnesses. Requirements: 5 stepper axes (4 if a bulk loader uses a DC motor), **2 fixed servos** (`3` if scaled to `3+1`), 3 × 24 V LED rings (~27 W total), and 1–2 inputs. Nine options are [compared neutrally](../research/03-inverted-drum-architecture-and-cost.md#11-electronics-an-open-decision).
- **Certified external PSU is non-negotiable.** Always use a certified external 24 V 120 W power supply (e.g. Mean Well): never cut costs on or substitute the PSU.
- **Software is deferred.** Based on `sorter-v2` and kept out of early mechanical decisions. Pending items are [parked here](../research/03-inverted-drum-architecture-and-cost.md#14-parked-for-the-software-phase).

### Audience and licensing stance

- **In scope:** educational robotics (FLL, the upcoming LEGO League starting August 2027, WRO teams building with LEGO, school clubs) and personal/hobby builders.
- **Out of scope:** **commercial BrickLink shops** and paid sorting services using V2-derived designs or software, unless the operator holds a commercial license from **Basically Technologies LLC** (`contact@basically.website`). See [`ATTRIBUTION.md`](../../ATTRIBUTION.md).

### Repository language and private data

- **All repository documentation, ADRs, devlogs and commits are written in English** (preserving verbatim Spanish labels from the original sketch alongside English translations).
- Real team designs stay strictly local in gitignored `/private/` and are **never published**. The owner approved publishing **only k-anonymized aggregate statistics** (`≥ 3 designs AND ≥ 5 pieces`) in [document 04](../research/04-part-distributions-and-bin-sizing.md).

## Options considered

Material estimates carry a ±20% margin and exclude printer, tools and shipping:

| | V2, 3 layers (catalog) | ADR 0001 tier A (catalog) | Drum 4+1, Economy (catalog) | **Drum 3+1, NEMA 23 (smart EU/global)** `[E]` |
|---|---:|---:|---:|---:|
| Bins | 36 or 54 | 12 | 30 | **32 or 40** (modular 24-slot) |
| All new | 1,915 USD · 2,125 EUR | 601 USD · 647 EUR | 647 USD · 705 EUR | **~310–350 EUR** (whole-pack benchmark ≈ 640–650 USD) |
| Reuse / group buy ¹ | 1,272 USD · 1,373 EUR | 345 USD · 378 EUR | 437 USD · 468 EUR | ~240–280 EUR (optimistic stretch target) |
| Moving-on-moving items | 15 | 0 | 0 | **0** |
| Print time | 518 h (no bins) | ~100 h | ~145 h | **~130–145 h** (no printed bins) |
| Evidence | Built & running | None | None | **None** |

¹ Existing laptop, offcuts, bulk generic filament and group purchasing across 2–3 teams. Treat the ~240–280 EUR smart EU figure strictly as an optimistic stretch target, not a baseline promise.

**Recommendation:** build the **`2+1` rotating-shaft drum** (`28` bins) with **5 × NEMA 17** (EU 5-pack covering C2–C4, feeder, and drum) and **`stave_helical`** (removable-cap all-birch barrel, `20°` involute gear + `12 mm` smooth rolling track, two rear `608` thrust rollers), keeping `c1_c4` on the exact same `C2–C4` layout as the proven fallback. Current CAD-derived `2+1` BOM (`v0.17`, `laptop_5axis` baseline): **`531–538 EUR [E]`** exact count, **`557–575 EUR [E]`** with spare hardware packs, **`465–469 EUR [E]`** with verified EU packs/kits, or **`442–446 EUR [E]`** with optional non-safety cuts (certified 24 V 120 W PSU non-negotiable; standalone host deltas: `+191 €` Orange Pi 5, `+217 €` OPi 5 + 2× SKR Pico, `+233 €` Mini-PC). Run `D1–D3` in cardboard and `P5` with ≥50% black/light-gray pieces before ordering the full kit.

## Accepted risks

| Risk | Why we accept it | Warning sign and response |
|---|---|---|
| Pieces bounce out of bins | V2 saw 20/20 hits after adding taller walls and a soft flap | D1 or D2 fails: add more EVA lining, taller lip or softer ramp |
| Pieces slip through the chute–drum gap | Overlapping lip hides the gap (plates are 3.2 mm thick) | D3 fails: flexible skirt or funnel-lipped bin |
| Off-center loading wobbles the shaft | Upper `6807-2RS` bearing limits bending to `0.13 mm` (6 N load) | Over 2 mm wobble in D5: stiffen lower housing / cross-brace under `base_board` |
| Shear point between chute and rotating dividers | Low speed, yet students are nearby | Transparent safety guard + interlock switch before any student test |
| `30°` bins narrower than 90 mm window (93 vs 96 mm) | **Resolved:** dropped on upper levels (`8 × 45°` upper, `12 × 30°` at `Ø600` bottom) | Straight `90 × 90 mm` chute, `20.0 mm` mouth margin |
| Moving-vs-fixed shear gaps inside bulk feeders | Eliminated in `v0.8`: `step_feeder`, `paddle_wheel`, and `cleated_belt` expose moving edges beside fixed walls to mixed LEGO | Owner selected the **rigid zero-shear rotating helical drum** (pieces either climb or fall back) |
| Light Bluish Gray blends with V2 ash gray (ΔE 2.4) | Neural detectors use shape and edges too, not only color | P5 misses gray pieces: print C4 rotor/stator in Nardo gray (`#757575`) |
| Helical tube passes long beams; vertical cone won't lift | Physics already flags both | Add flexible wiper or 80 mm gauge; tilt cone 30–40°; revert to C1 if metering fails |
| Unverified prices / non-Amazon sourcing | Several prices are search snippets or EU spot quotes | Re-quote before purchasing |
| `51107` thrust bearing presses `~114 N` on `~10 cm²` of `6 mm` birch `base_board` (`120 mm` span) | Hand-calculated sag `< 0.5 mm` (`~0.12 mm` analytic), inside the `0.5–3.0 mm` AS5600 gap; avoids drilling metal | Over `0.5 mm` sag or encoder gap shift in D5: add a steel washer/shim plate or third rib under `base_board` |

## Open questions

The first five questions are the remaining items that block final CAD (defaults in brackets):

| # | Question | Status / default | What it changes |
|---:|---|---|---|
| 1 | Upper bin mouth clearance: narrow upper chute windows to 64 mm, enlarge drum to Ø450, or use `8 × 45°`? | **Resolved in CAD v0.2–v0.3:** `8 × 45°` upper levels (`30°` dropped on `Ø360`) with a straight `90 × 90 mm` chute and `50.4 mm` closed-mouth throats | Straight chute, zero extra complexity, `Ø48 mm` sphere passes |
| 2 | Bottom ring diameter: `Ø600` or `Ø360`? | **Resolved in CAD v0.2–v0.5:** `Ø600` with `12 × 30°` bins (**28 total bins** on `2+1`, `36` on `3+1`) | Direct vertical drop (`Ø80 mm` sphere), no foot ramp, space for hand-placed `> 80 mm` parts |
| 3 | Bin construction: cardboard, hybrid, or fully printed? | **Resolved in CAD v0.1–v0.3:** laser-cut **3 mm birch plywood** (no MDF; poplar/cardboard optional cost-saver), tab-and-slot, hole-free bottom floors | Shared sketch drives both solid CAD and laser DXFs |
| 4 | Bulk loader: C1–C4 first, or helical tube / tilted cone? | **Resolved in CAD v0.12–v0.13:** removable-cap **`stave_helical`** selected alongside **`c1_c4`** fallback on a unified `C2–C4` layout | `1.23 m` (`c1_c4`) vs `0.83 m` seat (`stave_helical`) |
| 5 | Loading height & placement: on the 2020 frame or desk beside drum? | **Resolved in CAD v0.1–v0.13:** mounted on the `727 mm` desk-height `feeder_plate` on total-lock casters | Compact footprint (`682 × 660 mm`) |
| 6 | Control board and firmware owner | Open — deferred until mechanical tests pass | Wiring harness and RP2040 vs alternative firmware |
| 7 | License for `tinysorter`'s original content | **Resolved:** [`LICENSE`](../../LICENSE) — CC BY-NC-SA 4.0 for hardware/CAD/docs + MIT for original non-derived code | Clarifies reuse and keeps ShareAlike parity with Sorter V2 |
| 8 | Printer bed size, board-cutting setup, laptop OS/network, max budget and safety supervision (carried over from [ADR 0001](0001-fll-scope-and-design-principles.md#open-questions)) | Open — default `220–235 mm` bed (only 3 V2 `240 mm` stators outsourced with laser stands), cut-to-size panels, Ubuntu-capable laptop / Orange Pi 5 / VESA mini-PC, `465–469 EUR` EU pack target (`442–446 EUR` optional cuts; `531–538 EUR` exact / `557–575 EUR` with spares), adult-supervised ages 9–16 | Outsourcing 240 mm stators, final BOM |

## Consequences

If accepted:

- Parametric CAD (`v0.17`) implements the drop chute (`398 mm` flush, `11.24 mm` `C4` gap, stub `Ø3 × 40 mm` D-shaft pivots, anti-bounce `hood_visor`s, zip-tie ears), modular bin columns (`hub_step` raised `+14 mm` on `hub_spacer`), circular `Ø598 mm` `bottom_deck`, **zero-drill ISO `6807-2RS + 51107` bottom bearing stack** (`±2 mm` self-alignment slots, `bottom_collar`, integrated-journal `drive_wheel_188t`, `572 mm` shaft — zero Lazy Susan), hardened `M3 × 10` `as5600_holder` (zero `M2`, split 2-pad `bearing_shim`), `M5 × 50` through-bolts on `motor_bracket`/`bearing_housing`/tensioner, **smoothed integrated `motor_bracket` belt guard (`152 g`, `4.19 mm` min wall)**, `32` corner brackets, total-lock `Ø40 mm` casters on **`8` identical through-bolted flush `M5 × 16` birch plates (zero glue, zero tapped aluminum)**, `±210 mm` plain `feeder_plate` frame bolts (`m5_button_16` on `2` washers), universal `-X` `electronics_plate` (zero countersinks) with **modeled `KCD1` `24 V` master rocker switch + `2 A` inline fuse** + **Neutrik D-type USB-B panel port** + **bolted `laptop_shelf_6mm`** (`0 mm` overhang) + **zero-glue shear-tabbed front-bolted `3 mm` birch PCB enclosures (zero countersinks, `≥ 22 mm` clearance, `17 mm` notches, `4010` `24 V` fan + optional `opi_box_3mm`)** + **zero-glue `6 mm` birch `psu_cradle` (`60.5 mm` DC bend space, downward `5 V`-powered `usb_hub`, DIN-4 adapter + `4 ×` WAGO 221-415, PWM LEDs, ferrules & wire)** + **chute-post `24 → 6 V 5 A` servo buck** + cable slot + **4 modeled electronics configurations (`laptop_5axis`, `opi_5axis`, `minipc_5axis`, `opi_dual_pico`) and `None`**, `6` spiral `cable_clip_2020` + **`8` top/under-plate tie saddles**, **`21` unified commercial `MODULES`**, **`32` fastener SKUs** (`90` CSKs, single-length `M8 × 40`), unified `C2–C4` layout (zero `C4` overhang), inward-retained `stave_helical` with `12 mm` track & dual rear `608` thrust rollers (`1.083×`), `M8` washers, `8 mm` nylon standoffs, consumables, `calibration_3mm/6mm.dxf` coupons, offline 3D BOM thumbnails, and `viewer.html` search bar + canonical mesh deduplication.
- V2's rotating chute, layer modules and tower are not used. Neither is ADR 0001's doorless chute.
- V2's C2–C4 channels stay unchanged (C1 remains an optional fallback), keeping their 80 mm limit and CC BY-NC-SA 4.0 non-commercial terms.
- Moving up from **`2+1` to `3+1`** later requires **`+194 mm`** extrusion/shaft, one floor disc, one flap + fixed servo, and 8 new bins (**`+32.74 EUR [E]`**)—no motor or frame redesign (`2.27×` NEMA 17 margin at `180° / 3 s`).

If rejected, ADR 0001 tier A remains viable as a single-layer tabletop fallback.

## Conditions to move to `Accepted`

1. Answers to open questions 1 to 5, or explicit acceptance of their defaults.
2. Results of [mechanical tests D1 to D5](../research/03-inverted-drum-architecture-and-cost.md#15-mechanical-tests) and the hardened P5 camera test recorded in a devlog.
3. Approval by the project owner.
