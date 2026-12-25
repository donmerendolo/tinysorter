# ADR 0002 · Inverted drum architecture

- **Status:** `Proposed` *(parametric CAD `v0.12` complete: `2+1` baseline, 2 presets (`c1_c4` + removable-cap all-birch `stave_helical`), NEMA 17 drum drive (5-pack covers all 5 steppers), `20°` involute gear (`ε = 1.69`) + smooth `Ø210` rolling track, butt-mitred `17.77°` stepped baffles (zero risers), rear `608` axial thrust roller, flat M3/M5 washers + `Used`/`Order` spare-pack BOM, `22` DXFs, `200` passing checks; physical tests pending)*
- **Date:** 2026-12-25
- **Decider:** project owner
- **Supersedes:** [ADR 0001](0001-fll-scope-and-design-principles.md) on architecture, control board and audience
- **Evidence:** [original sketch](../concepts/idea-tinysorter.pdf), [inverted drum analysis](../research/03-inverted-drum-architecture-and-cost.md), [real part distributions](../research/04-part-distributions-and-bin-sizing.md), [CAD v0.1–v0.3](../devlog/003-parametric-cad-v01-to-v03.md), [CAD v0.4](../devlog/004-cad-v04-manufacturable-detail.md), [CAD v0.5](../devlog/005-cad-v05-two-plus-one-and-split-chute.md), [CAD v0.6](../devlog/006-cad-v06-hub-dxf-and-belt-tensioner.md), [CAD v0.7](../devlog/007-cad-v07-fasteners-fillets-and-bom.md), [CAD v0.8](../devlog/008-cad-v08-five-feeder-comparison.md), [CAD v0.9](../devlog/009-cad-v09-short-helicals-support-free-and-packs.md), [CAD v0.10](../devlog/010-cad-v10-bom-thumbnails-and-viewer-focus.md), [CAD v0.11](../devlog/011-cad-v11-shingle-staves-6mm-stands-and-modular-plate.md) and [CAD v0.12](../devlog/012-cad-v012-nema17-drum-involute-gear-washers-and-mobile-viewer.md)

## Summary

We propose inverting Sorter V2's kinematics: **the passive bin drum rotates while the vertical drop chute, diverter flaps, servos, feeder, cameras and all wiring stay fixed**.

This yields multiple levels, continuous 360° rotation with no hard stop, and **zero moving parts mounted on moving parts**. Session 2 estimated a **3+1-level** all-new build at roughly **310–350 EUR** `[E]` (whole-pack catalog benchmark ≈ **640–650 USD**); the exact **CAD-derived `2+1` BOM (`v0.12`)** totals **463–466 EUR `[E]`** exact count (**490–498 EUR `[E]`** with spare hardware packs) including washers, guard, cables, certified PSU, and birch blanks (**396–399 EUR `[E]`** using verified EU packs/kits, or **373–376 EUR `[E]`** with optional non-safety cuts such as cardboard bins, no corner brackets, and a reused USB hub).

The baseline architecture adopts the owner's confirmed choices: **2 upper small-part levels + 1 rotating multi-sector bottom level (`2+1`, 28 bins; `3+1` remains parametrically verified)**, a **rotating 2020 aluminum central shaft aligned squarely (`0°/90°`) with the 4 shared divider/rib planes**, a **NEMA 17 base motor** sharing the EU 5-pack across all 5 steppers (`2.37×` margin at `180° / 3 s`, `2.27×` on `3+1`; limit driver current to ~65%), a **24-slot (15°) combinable modular bin grid**, a **wide base** covering at least the drum diameter, and **V2's 80 mm C-channels untouched**. In `2+1`, the 6–8 spare large `1.27 L` bottom bins take bulky small parts (such as 3×5 L-beams, perpendicular connectors, and 2L pins) directly without opening any flap, keeping ~22–24 categories cleanly inside 28 bins.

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
| Central shaft | **Rotating 2020 aluminum extrusion shaft aligned squarely (`GRID_ORIGIN_DEG = 0°`) with the 4 shared upper/bottom divider and `deck_rib` planes** (`−22.5°` upper / `−15°` bottom index angles); plywood drum rings mount on compact T-slot clamp collars (`11.5 g`/level FDM, −86% vs spool) with captured M3 nuts, positioned with a reusable laser-cut assembly gauge (`hub_assembly_gauge_3mm.dxf`). Supported axially and radially at the bottom (Lazy Susan bolted to drive wheel with integrated optical index flag) and radially at the top via a printed collar inside a fixed **`6807` bearing** (`35 × 47 × 7 mm`, `3.82 mm` min collar wall / `3.79 mm` at shaft corners, `5.0 mm` housing wall, **4 captured M3 nuts — zero heat-set inserts**), plus a solid **`Ø8 × 2.5 mm` magnet cap (`4.05 mm` min wall, M3 grub + captured nut)** under a **2-part self-registering AS5600 holder** (`2 mm` round register, `1.5 mm` fixed gap) and eared slotted optical index sensor |
| Base motor | **NEMA 17** (`0.40 N·m` holding, `0.20 N·m` dynamic, 5th motor from the `5 × NEMA 17` EU pack saving `22 €`) on a **support-free PETG `motor_bracket` (`132 g`, `4.17 mm` min wall, flat plate under a `3 mm` birch `motor_shim`)** with `±9 mm` slots, wide DIN 9021 washers, and an **outside-accessible M5 × 40 pull-type screw belt tensioner** (`tensioner_slide`, `3.84 mm` min wall), driving a standard **`960-2GT-10`** (`+1.63 mm`) or **`950-2GT-10`** (`−3.43 mm`) belt raised `+1.5 mm` (`2.5 mm` above wheel base, `3.5 mm` below ribs; `drive_wheel_188t` rim `1.7 mm`). At `9.4:1` and `180° / 3 s`: **`2.37×`** margin on `2+1` (**`2.27×`** on `3+1`), **`13.2 N`** pull (`3.3×` vs `43.7 N` rated). **Limit TMC2209 current to ~65%** (`31.4 N` limit vs `62.8 N` full holding pull) |
| Bin grid | **24-slot (15°) combinable modular angular grid** (`45°`, `60°` or `90°` on upper `Ø360` levels; **`30°` dropped on upper levels** to keep a straight `90 × 90 mm` chute; **`12 × 30°` bottom ring at `Ø600`**, giving **28 total bins** in `2+1`, 36 in `3+1`) |
| Bottom level | **Rotating `Ø600` multi-sector ring** (`12 × 30°`, no flap) sorting `49–80 mm` pieces automatically (verified with `Ø80 mm` sphere) plus bulky high-volume small parts routed directly without opening a flap, with hole-free laser-cut bin floors located by **12 interlocking `3 mm` ring segments** keyed through tabs rising from the 12 `deck_ribs` (`deck_ribs_6mm.dxf`) in `bottom_deck_6mm` (`580 × 580 mm`). Spare sectors hold hand-placed `> 80 mm` pieces |
| Base footprint | **Wide base** (`660 × 660 mm` frame, `686 × 668 mm` `c1_c4` / `693 × 692 mm` `helical`) covering at least the full bin-drum diameter for tipping stability |
| Drop chute | Vertical, **two-piece laser-cut `3 mm` birch plywood** chute (`396 mm` upper + `75 mm` modular lower cuff, flush `90 × 90 mm` butt joint at `262 mm` with external splice plates; bolted to `feeder_plate` and rear `chute_post`, fits `400 × 300 mm` beds), with **modular 5-panel laser-cut `3 mm` closed mouths** (`40.0°` lip, **`55.2 mm` throat** — `7.2 mm` spare around `Ø48 mm` sphere; remove flap-open bottom-up) |
| Diverter flaps | **2 fixed-servo flaps** (one per upper level in `2+1`), hinged at the bottom, normally closed; only one opens at a time. **`Ø3 mm` through steel rod** in **flanged bushings / `Ø7 mm` seats** (also fits `683ZZ`), clamped by **two PETG slit jaws (M3 × 5 + captured M3 nuts onto hand-filed `0.5 mm` flats, nothing cross-drilled)**, **`0.5 mm` side gap + `1.7 mm` anti-wedge rebate** (PTFE/UHMW-PE tape spec), downward `3 mm` shingle overlap onto the `40°` lip, and **external `16 mm` RC pushrod linkage** with M3 locknuts (`M3 × 35` servo screws) |
| Frame | Straight-cut 90° 2020 aluminum extrusion and flat board panels; upper gantry beam braces the top of the rotating shaft; four supports carry the feeder (**`658 mm` plate height**, `> 2.0×` stiffer laterally than `3+1`) |
| Feeder | **Two presets on the shared `658 mm` `feeder_plate`** (both feeding V2's `C2 → C3 → C4`; zero acrylic in the stave barrel): **`c1_c4`** (untouched V2 reference, `1.16 m`, `8.5 L`) and **`stave_helical`** (removable-cap all-birch barrel: `280 mm`, `283 mm` w/ cap, 8 flat butt-fitted `3 mm` staves, dual octagonal `6 mm` hoops + `cartridge_rear_lock` bayonet + removable `3 mm` `cartridge_back_cap`, `13` butt-mitred `17.77°` baffles stepped down `1.5 mm` at the wall with zero loose risers and `1.05–1.31 mm` slits, **`20°` involute `84T/20T` gear (`ε = 1.69`, `1.74 mm` pinion tip) + smooth `Ø210` rolling track**, **`3.6×` NEMA 17 margin**, `18 g` `drive_pinion` as the only feeder print, **rear `608` axial thrust roller** taking `5.3 N` while keeping vertical lift-off clear, `764 mm` seat, `2.2 L` tumbling / `2.8 L` to lip). Shares **`6 mm` birch C2/C3 stands (`feeder_stands_6mm.dxf`)**, removable **`6 mm` `feeder_subplate_6mm.dxf`** (`180 × 130 mm` 4× M5 bolts, verified clear for V2 C1 at `200.5 mm` from C2), loose `79 mm` **`table_sieve_3mm.dxf`**, and 2-half + 3-key **`drill_template_3mm.dxf`** registering all 10 `feeder_plate` holes on the `97 × 97 mm` chute cutout |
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

**Recommendation:** build the **`2+1` rotating-shaft drum** (`28` bins) with **5 × NEMA 17** (EU 5-pack covering C2–C4, feeder, and drum) and **`stave_helical`** (removable-cap all-birch barrel, `20°` involute gear + smooth `Ø210` rolling track, rear `608` thrust roller), keeping `c1_c4` as the proven fallback. Current CAD-derived `2+1` BOM (`v0.12`): **`463–466 EUR [E]`** exact count, **`490–498 EUR [E]`** with spare hardware packs, **`396–399 EUR [E]`** with verified EU packs/kits, or **`373–376 EUR [E]`** with optional non-safety cuts (certified 24 V 120 W PSU non-negotiable). Run `D1–D3` in cardboard and `P5` with ≥50% black/light-gray pieces before ordering the full kit.

## Accepted risks

| Risk | Why we accept it | Warning sign and response |
|---|---|---|
| Pieces bounce out of bins | V2 saw 20/20 hits after adding taller walls and a soft flap | D1 or D2 fails: add more EVA lining, taller lip or softer ramp |
| Pieces slip through the chute–drum gap | Overlapping lip hides the gap (plates are 3.2 mm thick) | D3 fails: flexible skirt or funnel-lipped bin |
| Off-center loading wobbles the shaft | Upper `6807` bearing limits bending to `0.13 mm` (6 N load) | Over 2 mm wobble in D5: upgrade to 300 mm Lazy Susan or stiffer bearing collar |
| Shear point between chute and rotating dividers | Low speed, yet students are nearby | Transparent safety guard + interlock switch before any student test |
| `30°` bins narrower than 90 mm window (93 vs 96 mm) | **Resolved:** dropped on upper levels (`8 × 45°` upper, `12 × 30°` at `Ø600` bottom) | Straight `90 × 90 mm` chute, `20.0 mm` mouth margin |
| Moving-vs-fixed shear gaps inside bulk feeders | Eliminated in `v0.8`: `step_feeder`, `paddle_wheel`, and `cleated_belt` expose moving edges beside fixed walls to mixed LEGO | Owner selected the **rigid zero-shear rotating helical drum** (pieces either climb or fall back) |
| Light Bluish Gray blends with V2 ash gray (ΔE 2.4) | Neural detectors use shape and edges too, not only color | P5 misses gray pieces: print C4 rotor/stator in Nardo gray (`#757575`) |
| Helical tube passes long beams; vertical cone won't lift | Physics already flags both | Add flexible wiper or 80 mm gauge; tilt cone 30–40°; revert to C1 if metering fails |
| Unverified prices / non-Amazon sourcing | Several prices are search snippets or EU spot quotes | Re-quote before purchasing |
| Lazy Susan hits 22.7 kg limit if scaled to 8 levels | Only affects future 8-level builds (3+1 full ≈ 14 kg) | Swap to 300 mm Lazy Susan when scaling past 5–6 levels |

## Open questions

The first five questions are the remaining items that block final CAD (defaults in brackets):

| # | Question | Status / default | What it changes |
|---:|---|---|---|
| 1 | Upper bin mouth clearance: narrow upper chute windows to 64 mm, enlarge drum to Ø450, or use `8 × 45°`? | **Resolved in CAD v0.2–v0.3:** `8 × 45°` upper levels (`30°` dropped on `Ø360`) with a straight `90 × 90 mm` chute and `50.4 mm` closed-mouth throats | Straight chute, zero extra complexity, `Ø48 mm` sphere passes |
| 2 | Bottom ring diameter: `Ø600` or `Ø360`? | **Resolved in CAD v0.2–v0.5:** `Ø600` with `12 × 30°` bins (**28 total bins** on `2+1`, `36` on `3+1`) | Direct vertical drop (`Ø80 mm` sphere), no foot ramp, space for hand-placed `> 80 mm` parts |
| 3 | Bin construction: cardboard, hybrid, or fully printed? | **Resolved in CAD v0.1–v0.3:** laser-cut **3 mm birch plywood** (no MDF; poplar/cardboard optional cost-saver), tab-and-slot, hole-free bottom floors | Shared sketch drives both solid CAD and laser DXFs |
| 4 | Bulk loader: C1–C4 first, or helical tube / tilted cone? | **Resolved in CAD v0.12:** removable-cap **`stave_helical`** selected alongside **`c1_c4`** fallback; `short_stave_fixed` and `short_rolled_helical` retired | `1.16 m` (`c1_c4`) vs `0.76 m` seat (`stave_helical`) |
| 5 | Loading height & placement: on the 2020 frame or desk beside drum? | **Resolved in CAD v0.1–v0.5:** mounted on the `658 mm` `feeder_plate` on the 2020 frame | Compact footprint (`686 × 668 mm`) |
| 6 | Control board and firmware owner | Open — deferred until mechanical tests pass | Wiring harness and RP2040 vs alternative firmware |
| 7 | License for `tinysorter`'s original content | **Resolved:** [`LICENSE`](../../LICENSE) — CC BY-NC-SA 4.0 for hardware/CAD/docs + MIT for original non-derived code | Clarifies reuse and keeps ShareAlike parity with Sorter V2 |
| 8 | Printer bed size, board-cutting setup, laptop OS/network, max budget and safety supervision (carried over from [ADR 0001](0001-fll-scope-and-design-principles.md#open-questions)) | Open — default `220–235 mm` bed (only 3 V2 `240 mm` stators outsourced with laser stands), cut-to-size panels, Ubuntu-capable laptop, `396–399 EUR` EU pack target (`373–376 EUR` optional cuts; `463–466 EUR` exact / `490–498 EUR` with spares), adult-supervised ages 9–16 | Outsourcing 240 mm stators, final BOM |

## Consequences

If accepted:

- Parametric CAD (`v0.12`) already implements the drop chute, bottom-hinged flaps, modular bin columns, rotating 2020 shaft bearing/pulley stack (closed-roof `as5600_holder`, NEMA 17 drum drive, raised GT2 belt), wide base, removable-cap **`stave_helical`** (`20°` involute gear + smooth `Ø210` rolling track, butt-mitred `17.77°` stepped baffles without risers, rear `608` thrust roller), `6 mm` C2/C3 stands, removable `6 mm` swap sub-plate, 3-key `3 mm` drill template, support-free FDM prints, flat M3/M5 washers, and CAD-derived `Used`/`Order` + pack/kit BOM with offline part & locator thumbnails and 3D viewer `?focus=` / `Helical angle` deep-links.
- V2's rotating chute, layer modules and tower are not used. Neither is ADR 0001's doorless chute.
- V2's C2–C4 channels stay unchanged (C1 remains an optional fallback), keeping their 80 mm limit and CC BY-NC-SA 4.0 non-commercial terms.
- Moving up from **`2+1` to `3+1`** later requires **`+194 mm`** extrusion/shaft, one floor disc, one flap + fixed servo, and 8 new bins (**`+32.62 EUR [E]`**)—no motor or frame redesign (`2.27×` NEMA 17 margin at `180° / 3 s`).

If rejected, ADR 0001 tier A remains viable as a single-layer tabletop fallback.

## Conditions to move to `Accepted`

1. Answers to open questions 1 to 5, or explicit acceptance of their defaults.
2. Results of [mechanical tests D1 to D5](../research/03-inverted-drum-architecture-and-cost.md#15-mechanical-tests) and the hardened P5 camera test recorded in a devlog.
3. Approval by the project owner.
