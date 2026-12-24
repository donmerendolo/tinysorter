# 01 · Technical and cost audit of Sorter V2

Date: 2026-12-23. Audited version: [`sorter-v2` at commit `767e94b`][v2] (21 December 2026).

This document describes what Sorter V2 is, what it costs, what its CAD contains, and which parts of its design are worth keeping or avoiding in `tinysorter`. Our own ideas are analyzed in [document 02](02-design-principles-and-cost-impact.md).

> **Session 2 note.** The facts about V2 below still stand. The remarks about `tinysorter` describe the Session 1 concept: one layer and a moving chute. Session 2 replaced it with an [inverted drum](03-inverted-drum-architecture-and-cost.md) that keeps all four C-channels, uses fixed servos and turns the drum with a NEMA 23.

**Evidence tags**

- `[F]`: read directly in a file or on a page.
- `[C]`: calculated by us from that data.
- `[E]`: engineering estimate. Assumptions are stated.

## 1. Key points

- **The fixed part is the expensive one.** Going from 3 layers to 1 saves only about 79 USD in purchases `[C]`. In V2's words: "The tower is the cheap part. The machine around it is the work." `[F]`
- **Almost half the plastic only holds things up.** In a 1-layer machine, 46% of the printed mass is pure structure, 22% mixes structure and function, and only 19% touches, guides or moves pieces `[C]`.
- **The core that sorts well is small.** Channels C2, C3 and C4 with their lamps are 21 designs, 68 parts and 2.1 kg `[C]`.
- **All the electricity that rotates exists to open doors.** With a single layer, no door is needed.
- **The P0 stator fault is still in the CAD.** The four Ø2.40 mm holes appear in the STEP file exported on 23 December 2026 `[C]`.
- **The published CAD and the catalog do not fully match.** The catalog is more reliable for buying; the CAD, for understanding the assembly.

## 2. What we reviewed

| Input | Contents | Use |
|---|---|---|
| 6 `basicallysource` repositories | 2,638 files | Catalog, documentation, firmware and software |
| 10 `.step` files from Onshape | 175.5 MB | Assembly tree, bodies, dimensions and hidden parts |
| 107 STL files | Every part of the standard machine | Envelopes and print beds |
| 3 DXF and 5 STEP files for bins | Flat plates and bins | Dimensions |

The 107 STL files match, one by one, the ZIP that V2 publishes. The catalog has 13 more current STL files, all optional variants: 11 for the Orange Pi 5 Pro housing and 2 for a printed cable cage `[C]`.

Third-party files are not included in this repository. The [README](../../README.md#recreating-the-reference-material) explains how to recreate them.

## 3. How V2 works

```mermaid
flowchart LR
  A["Bulk bucket"] --> C1["C1"] --> C2["C2"] --> C3["C3"] --> C4["C4: photo and identification"] --> T["Rotating chute, with one door per layer"] --> B["12 or 18 bins per layer"]
```

A **C-channel** is a tilted rotor inside a fixed wall, the stator. As it turns, it carries pieces to an exit. What separates them one by one (**singulation**) is neither the rotation nor any vibration, but the 80 mm drop from one channel to the next `[F]`.

At C4 a camera photographs the piece. An online service, Brickognize, identifies it. A motor turns the **chute**, a rotating ramp, toward the right bin, and a servo opens or closes that layer's door `[F]`.

| Fact | Value | Tag |
|---|---|---|
| Sustained throughput | 5.5 pieces per minute (PPM) for 42 minutes; about 7 PPM has been quoted | `[F]` |
| Separation stages | 3. V2 says "2 likely sufficient; 3 is safety margin" | `[F]` |
| Singulation confidence with 3 stages | Above 99%, according to V2 | `[F]` |
| Power measured at the wall | 62.9 W average and 69.9 W peak, with the servos unloaded | `[F]` |
| Internet | Required for sorting | `[F]` |

Sources: [how the sorter is put together][sorter], [singulation][singulation], [variants][variants], [power measurement][kvdd], [Orange Pi][orangepi].

## 4. Size and cost

### Scale

Catalog counts with third-size bins (18 per layer). The bins are not included in the prints `[C]`:

| Layers | Prints | Filament and hours | Screws | Inserts | T-nuts | 2020 extrusion | Total parts | Top plate and bucket, above the floor |
|---:|---:|---|---:|---:|---:|---|---:|---|
| 1 | 263 | 10.6 kg · 351 h | 449 | 115 | 92 | 45 cuts, 10.9 m | 1,155 | 0.63 m and 1.13 m |
| 2 | 329 | 12.9 kg · 434 h | 562 | 156 | 116 | 63 cuts, 14.7 m | 1,423 | 0.79 m and 1.29 m |
| 3 | 395 | 15.2 kg · 518 h | 675 | 197 | 140 | 81 cuts, 18.5 m | 1,691 | 0.95 m and 1.45 m |
| 5 | 527 | 19.8 kg · 686 h | 901 | 279 | 188 | 117 cuts, 26.0 m | 2,227 | 1.27 m and 1.77 m |

- The 18 third-size bins add 2.1 kg and 61 h per layer. The 12 half-size bins add 2.1 kg and 55 h `[C]`.
- The hours are a minimum. V2 warns that a real build takes about twice as long to print `[F]`.
- A 1-layer machine uses 101 different printed designs and 18 screw sizes `[C]`.

### Cost of a 1-layer machine

V2 states **1,400 to 1,700 USD** for parts and filament, at US prices from September 2026 and without a printer. Each extra layer costs 100 to 150 USD `[F]`.

We rebuilt that figure from the catalog, buying whole packs from the cheapest US vendor. Four groups have no catalog price, so we estimated them:

| Item | USD | Tag |
|---|---:|---|
| Fasteners: 26 references of screws, inserts, nuts and washers | 219 | `[C]` |
| Wiring, LEDs and connectors | 170 | `[C]` |
| Cameras: 1 IMX415 4K and 2 OV9732 (pack of 3) | 119 | `[C]` |
| Computer accessories: USB hub, WiFi, microSD and fan | 106 | `[C]` |
| Motors | 93 | `[C]` |
| Bearings, with 2 Lazy Susans | 73 | `[C]` |
| Casters and their connectors | 60 | `[C]` |
| Pico, drivers and fan | 47 | `[C]` |
| Power supply, fused inlet and mains lead | 45 | `[C]` |
| Pulley | 10 | `[C]` |
| *Subtotal with a catalog price* | *942* | `[C]` |
| Filament: 11 spools at 16.99 USD | 187 | `[C]` |
| Orange Pi 5 | 150 | `[E]` |
| Cut 2020 extrusion and top plate | 155 | `[E]` |
| V2's own boards (control board and layer adapter) | 100 | `[E]` |
| **Rebuilt total** | **1,534** | `[C]` 74%, `[E]` 26% |

The total falls within V2's range, so we use it as the baseline for comparison. The catalog's European prices give **1,689 EUR** `[C]` + `[E]`. Where a euro price is missing, we convert the dollar price at the [ECB exchange rate](https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml) of 23 December 2026 (1 EUR = 1.0678 USD) and add 21% VAT.

The Orange Pi 5 was not available on Amazon US on 26 September 2026 and cost 245 EUR in Europe `[F]`. The 150 USD is the figure quoted in V2's documentation.

### The hidden cost of packs

For items sold in packs, you buy 932 USD and use 614 USD. Fasteners show the widest gap: you buy 219 USD and use 68 USD `[C]`.

- Removing a few screws saves nothing. **Removing whole sizes** does.
- If three teams buy together, the 942 USD drops to 679 USD per machine `[C]`.

Sources: [getting started][getting-started], [project size][hw-index], [generated catalog][catalog].

## 5. Inventory of the STEP files

The ten files were exported by hand on 23 December 2026, between 20:54 and 21:03 UTC. All of them use the AP242 schema `[F]`.

An "instance" is a part placed inside an assembly. A "body" is a solid or a surface. Some bodies hang directly from a subassembly with no instance of their own, so **counting only instances gives an incomplete inventory**.

| File | Normal | With hidden | Products | Instances | Placed bodies |
|---|---:|---:|---|---|---|
| `0001_Main` | 49.8 MB | 50.4 MB | 209 → 210 | 1,881 → 1,891 | 2,553 → 2,566 |
| `000_distribution_system_reference_assembly` | 12.7 MB | 12.6 MB | 102 → 103 | 547 → 551 | 1,273 → 1,276 |
| `000_interface_layer_assembly` | 13.9 MB | 13.9 MB | 27 = 27 | 252 = 252 | 452 = 452 |
| `01_c_channel` | 0.13 MB | 21.0 MB | 2 → 281 | Not an assembly | 1 → 280 solids |
| `Orange Pi 5 Pro housing` | 1.0 MB | — | Housing and inserts | — | 20 |
| `Chute stepper support block` | 0.02 MB | — | 1 | — | 1 |

### What was hidden in each pair `[C]`

| File | Hidden content |
|---|---|
| `0001_Main` | 10 repeats of parts already visible: 2 funnels, 3 half-size bins, 4 inner corner brackets and 1 extrusion mount. Also 3 loose bodies: the lower Lazy Susan base, the ribbon cable clamp and its housing |
| `000_distribution_system…` | Two 90° brackets and the body of a second servo. The file with hidden parts is *smaller*: file size does not tell you how much content there is |
| `000_interface_layer_assembly` | Nothing. The two files differ by 2 bytes |
| `01_c_channel` | Almost everything, as explained below |

### Why `01_c_channel.step` is only 133 KB

The file comes from a *Part Studio*, the Onshape workspace where parts are modeled. In the normal view, only a bulk cap (`Bulk Cap B`) and a curve are visible. **The stator, rotors and gears are hidden, so the normal file does not contain the singulation core** `[C]`.

The version with hidden parts has 281 products:

- 209 are named `B0468` and are the imported CAD of an off-the-shelf camera.
- The rest includes the current parts: stator, faceted and finned rotors, gears, motor bracket and output guides.
- There is also discarded material: a tilted stator, old legs and feet, light posts, ArUco tags and several test cameras.

Anyone working on the C-channel should always use the export with hidden parts and check the catalog to see which ones are still current.

The distribution assembly belongs to an **earlier generation**: it has two layers, each with both servo variants, and wheels with bearings that V2 has since abandoned `[C]`.

## 6. Differences between the CAD and the catalog

The main CAD assembly has 4 layers: 2 with third-size bins and 2 with half-size bins. It matches the catalog on the essentials: 4 stators, 4 chute cores, 60 brackets at 90°, 80.0 mm drops between channels and 160.0 mm per layer `[C]`. These are the differences that matter:

| Item | CAD of 2026-12-23 | Catalog | Consequence |
|---|---|---|---|
| Bulk cap | 251.2 mm tall | 244.2 mm (v2, since August) | The CAD keeps the earlier version. The rim sits 512 mm above the plate, not 502 |
| C4 finned rotor | Solid center | v1, with a separate center cap | The CAD is ahead |
| Top plate | 672 × 764 × 9 mm | 672 × 770 × 10 mm | Measure before cutting |
| Height from floor to plate, 4 layers | 1,087 mm | 1,110 mm | The casters in the CAD are only for reference |
| M5 washers | 102 | 6 | The catalog asks for far fewer |
| M3 nuts | 16, four per chute | 1 | Leftovers from another version |
| Cable cage plates | Printed | Laser cut, 325 × 375 × 3 mm | They are different variants |
| Screws in several joints | M4×15, M3×14, M5×35 socket head | M4×16, M3×16, M5×35 countersunk | Buy from the catalog |

The CAD does not model every fastener. It has 213 M5×16 screws where the catalog counts 377, so a lower number in the CAD is not an error in itself `[C]`. The repository says so itself: "The CAD is not finished." `[F]`

## 7. What fits on each printer

We measured the envelope of the 107 STL files, rotating each part on the bed. V2 models each part in its printing orientation. We assume a usable height of 180, 250 and 256 mm `[C]`.

| Bed | 1-layer machine: 101 designs, 263 parts | Third-size bins | Half-size bins |
|---|---|---|---|
| 180 × 180 mm | **17 designs do not fit**: 41 parts, 5.2 kg, 130 h. One more fits only in another orientation | Only standing up | Do not fit |
| 220 × 220 mm | **9 designs do not fit** in their orientation: 17 parts, 2.8 kg, 67 h | Fit | Only reoriented |
| 256 × 256 mm | Everything fits | Fit | Fit |

At 220 mm, eight of the nine designs would fit on edge or diagonally. That is not practical: they are large discs that would need a lot of support material. The bulk cap does not fit in any position.

| Part that does not fit in 220 mm | Size (mm) | Quantity | Still in `tinysorter`? |
|---|---|---:|---|
| **Stator** | Ø240 × 69 | 4 | **Yes, 2 or 3** |
| **NEMA 17 motor bracket** | 211 × 256 × 35 (228 when rotated) | 4 | Yes, but it can be redesigned without affecting singulation |
| Bulk cap | 247 × 247 × 244 | 1 | Only if C1 stays |
| Layout guide | 249 × 233 × 28 | 3 | No, wooden templates replace it |
| Lower Lazy Susan base | Ø250 × 25 | 1 | No |
| Split gear 1 | Ø244 × 10 | 1 | No |
| Split gear 3 | Ø225 × 95 | 1 | No |
| Upper fixed section | Ø230 × 35 | 1 | No |
| Rear power supply housing | 225 × 162 × 55 | 1 | No |

At 180 mm, the rotors (Ø205), the output gears (Ø198) and the chute core (218 mm) do not fit either. In other words, **a 180 mm printer cannot make the singulation core**.

There is a real conflict between two of our ideas: leaving the C-channel untouched and designing for 220 mm beds. The stator measures 240 mm. Either someone with a 256 mm bed prints it, or it is split in two, which changes a proven geometry.

## 8. Where structure and function are mixed

A **coupled** part holds the machine up and also makes it work. It is expensive to change: adjusting the function means redoing the structure.

Breakdown of the printed mass, 1 layer `[C]`:

| Role | Designs | Parts | Mass | Hours |
|---|---:|---:|---:|---:|
| Structure only | 22 | 128 | 4.9 kg (46%) | 178 |
| Structure and function together | 21 | 29 | 2.3 kg (22%) | 60 |
| Function only | 24 | 36 | 2.0 kg (19%) | 53 |
| Electronics housings | 22 | 23 | 0.8 kg (7%) | 28 |
| Optics: camera and lamp | 12 | 47 | 0.7 kg (6%) | 32 |

In a 5-layer machine, pure structure rises to 57%.

| Coupled part | Mass | What it holds | What it does |
|---|---:|---|---|
| Stator (×4) | 176 g | Motor, legs, lamp and bulk cap | Wall the piece slides along, and bearing seat. This is where the P0 fault is |
| Bulk cap | 620 g | The weight of all the LEGO, which rests on the stator's dovetail | Input hopper |
| Camera lamp (×3) | 210 g | Hangs from the stator | Sets the framing and the light: if the stator moves, calibration is lost |
| Chute core | 235 g | Door, servo, funnel, board and every chute below, with 21 inserts | Guides the piece |
| Split gear 3 | 213 g | The whole chute stack | Drive ring and bearing centering |
| Complete top interface | 3.1 kg | The top plate and the whole feeder, on six plastic brackets with inserts | Chute drive, limit switch and cable cage |
| Hexagonal frame joints | 1.1 kg per frame | The tower | They are the shelf the bins sit on |
| Lower Lazy Susan mounts | 441 g | Axial load of the stack | Centering and rotation |
| Power supply housing | 207 g | The power supply | Mains insulation |

V2 has already separated some things, with good results: the top plate is plywood, the bin retainers are optional, and C1 stands on aluminum extrusion because "printed legs wobbled under that load". Later, two builders tried longer printed legs and reported them stable `[F]`.

**One counterargument to keep in mind:** V2's first frames were plywood. They were dropped because plywood varies, is hard to source consistently, is weaker, needs a big CNC machine and can warp `[F]`. Going back to wood only makes sense with straight cuts and with no critical dimension that depends on its thickness.

Sources: [printed parts][printed-parts], [variants][variants], [generated catalog][catalog].

## 9. Moving parts mounted on moving parts

The feeder is clean: each rotor turns on a fixed stator. The lamps and cameras do not move either. **Every violation is in the tower**, on the rotating chute stack:

| # | What travels on the chute | Consequence documented by V2 | Tag |
|---:|---|---|---|
| 1 | One MG995 servo per layer, with its arm and a 4-piece bracket | The first servos, 9 g ones, stalled under the weight of the door | `[F]` |
| 2 | The door, with two 6704 bearings | A module of 12 prints per layer, with manual angle adjustment | `[F]` `[C]` |
| 3 | One adapter board per layer | A board fed on J4 instead of J3 gets no signal, "and every layer below it moves the wrong door" | `[F]` |
| 4 | A ribbon cable between chutes (`RIB2`) | The sockets are "hard to reach" inside the tower | `[F]` |
| 5 | A 1.2 to 1.5 m ribbon cable to the control board (`RIB1`) | It flexes on every turn. It needs a cage and a clamp | `[F]` |
| 6 | The funnel, held by brackets that flex | It is fitted once the tower is standing | `[F]` |

And this has knock-on effects:

- **The chute cannot turn all the way round.** There is a hard stop at 350° because continuous rotation would break the cable `[F]`.
- **The chute rises and falls about 1 mm per turn.** That is the height of a gear tooth, so an idler gear had to be added to keep contact `[F]`.
- **There is no module-by-module testing.** The chutes are fitted inside the closed tower, and "Nothing here is adjustable once the tower is stacked." `[F]`
- **The motor grows.** The NEMA 23 was chosen with ten layers and one turn in under 3 seconds in mind `[F]`.

Sources: [servos and boards][servos], [motors][motors], [how the sorter is put together][sorter], [stacking the layers][stacking].

## 10. Open faults and pending changes

`parts.json` records 19 changes, 9 of them finished `[F]`. The open ones are:

| Priority | Identifier | Problem | What it means for us |
|---|---|---|---|
| **P0** | `open-stator-bracket-holes` ([#405](https://github.com/basicallysource/sorter-v2/issues/405)) | The 4 holes that fix the motor to the stator measure Ø2.40 mm. The core of an M3 thread is 2.459 mm, so the screw slips or cracks the plastic. The other M3 holes in the assembly are Ø2.80 | It affects us. The fix is to re-drill the 4 holes with a 2.8 mm bit before assembly `[E]` |
| **P1** | `orange-pi-base-corner-insert-access` ([#1162](https://github.com/basicallysource/sorter-v2/issues/1162)) | One insert sits 3.4 mm from two 31 mm walls, and the soldering iron cannot go in straight | It does not affect us if the computer is a laptop |
| P2 | `snap-on-bin-retainers` | Each retainer takes 2 screws, 2 nuts and 2 washers; a clip would remove about 200 parts | Goes away with cups or cardboard bins |
| P2 | `top-plate-for-layout-guides` ([#1072](https://github.com/basicallysource/sorter-v2/issues/1072)) | The top plate has no holes for positioning the channels | Our plate must have them from the start |
| P2 | `retain-nema23-motor-mounting-screws` ([#411](https://github.com/basicallysource/sorter-v2/issues/411)) | The chute motor screws work loose. Seen on a machine with more than 280,000 pieces sorted | Design joints that do not rely on friction alone |
| P3 | `improve-interface-bracket-design` | Bulky bracket that is hard to screw in | Goes away |
| P3 | `upgrade-interface-lazy-susan-fasteners` | V2 wants to move those joints from M4 to M5 | Supports using only M3 and M5 |
| P3 | `split-top-plate-puzzle` | Split the top plate into smaller pieces | Interesting for transporting the machine |
| P3 | `count-bins-and-funnels-in-the-tree` | The catalog tree does not count bins or funnels | Only affects the counts |
| P4 | `retain-interface-spacer` | A spacer falls out of the extrusion | Goes away |

The `install-bins.md` guide (September 2026) still warns about issue [#1137](https://github.com/basicallysource/sorter-v2/issues/1137), the right-back third-size cardboard bin with no front wall, although `foldable-bin-generator` re-exported `bin_third_right.step` on 28 October 2026 (`6b52c71`) to fix it. Check it before cutting `[F]`.

One fault already solved that is worth remembering: **the output guide is not fitted on C4**, because it clashes with the rotor fins `[F]`.

Source: [`parts.json`][partsjson].

## 11. Ideas V2 has already dropped

They save us from repeating experiments. The reasons come from the [abandoned ideas section][abandoned] `[F]`; the last column is ours.

| Idea | Why it was dropped | What we learn |
|---|---|---|
| Carousel with a closed camera chamber | It jammed and the lower camera saw poorly; a fourth C-channel did the same job with fewer parts | Reusing a proven module beats a specialized one |
| Photographing the piece in several channels | Pictures taken mid-fall were blurred, and handing over between cameras mixed pieces up | One identification camera is enough |
| Recognizing pieces by comparing image embeddings | One bad photo could poison a whole class | Do not train our own models at first |
| Color by machine learning | It changed with the lighting of each room | Keep the color card |
| Linear layout with a conveyor and tipping bins | More expandable, but with belts to tune | One motor aiming a chute is simpler |
| Idler wheels at the foot of the stack | They wore the races and came unscrewed | Watch the trommel's rollers: their wear must be tested |
| Boards on plates screwed to the extrusion, and a three-plate power supply box | Closed housings replaced them; the supply's cap was not secure | Use a certified external power supply |
| Firmata | Unreliable encoding and a dead project | Keep V2's own protocol |
| ArUco tags | Light washed them out and detection jittered | Zones drawn by hand on the image |
| Spiral turntable and flat rotating table | Clumps stayed clumped. **Small prototypes were misleading** | The trommel must be tested at full scale |
| Vibrating V-channel | It separated well, but it was loud | Noise can rule out an idea that works |
| Stair-step feeder | It did not suit the full range of pieces | Fine for bulk loading, not for singulating |
| Round rotor | It touched long pieces at only one point | Keep the facets |
| Five channels | The improvement levelled off at about the third | Do not add stages |
| Light posts and overhead camera mount | Soldering and adjustments; the camera lamp unified them | Keep the lamp |
| Stacked printed feet and legs | Unstable | Take the loads to the flat structure |
| Previous door, on the opposite side | Pieces fell into the wrong layers and the servo worked harder | With a single layer there is no door |

In the first drop tests, 78% of pieces landed in the right place: 54 of 69 drops. With taller walls and a soft flap, 20 of 20 `[F]`. **V2 has no data for the current geometry**, so we will have to measure ours.

## 12. The `floating-chute-stack` concept

This is a proposal published in V2's documentation (version 0.1, 10 October 2026) and signed by soran82. **Nobody has built it** `[F]`. It pursues the same goal as we do: nothing electrical should rotate.

| Proposal | Advantage | Risk according to its author | Useful to us? |
|---|---|---|---|
| Each layer is a module that is built and tested on the bench | A layer can be swapped without taking the tower apart | Low | Yes, from the first design |
| Two-point support: one axial at the bottom and one radial at the top | No need to line up one bearing per layer | Low | Only with several layers |
| Tapered hex coupling between chutes, with the motor at the bottom | Weight removes the backlash | Low to medium | The motor at the bottom, yes; the coupling, only with several layers |
| **Actuator fixed to the frame**, pushing a lever on the door | No cable rotates | **High**: space is tight | Only for 2 layers |

The weak point is well described: the lever travels 18 to 21 mm, and the free band between funnels is about 20 mm `[F]`. It must be checked in CAD before promising two layers.

**A simplification the concept does not mention** `[C]`: in V2, a closed door diverts the piece into its layer and an open one lets it through. The lowest layer can always divert. So *N* layers need *N* − 1 doors: **one layer, none; two layers, one**. The price is losing the reject tray at the bottom, so a bin has to take over its role.

Source: [`floating-chute-stack`][floating].

## 13. What to keep and what to drop

| Keep | Replace | Drop |
|---|---|---|
| Rotors, stators and 80 mm drops | Frame of extrusion and printed joints, with flat board | Door, servo, board per layer and ribbon cables, with 1 layer |
| Camera lamp | Orange Pi, with an existing computer | Cable cage and clamp |
| Chute at 30° or more | V2's own control board, with an SKR Pico | The 3.1 kg top interface |
| Homing with a limit switch | Open 350 W power supply, with an external 120 W one | NEMA 23 and its gear train |
| V2's firmware, protocol and detection | Printed bins, with cardboard or cups | Casters |

## 14. Limits of this audit

- **Nothing has been built or tested.** Everything comes from files, documentation and calculation.
- The split between structure and function is our own judgment, part by part. Someone else could classify some of the 101 differently.
- Masses and hours are the catalog's: PLA, 15% infill and a Bambu Lab A1. They change with PETG or ASA.
- Prices are from September and October 2026 and do not include shipping.
- The CAD hierarchy reflects the state on 23 December 2026. The documents keep changing.

[v2]: https://github.com/basicallysource/sorter-v2/tree/767e94b1789fe7e40f5cbba011f35b667406f727
[sorter]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/sorter.md
[singulation]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/c-channel-singulation/index.md
[variants]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/variants.md
[kvdd]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/notes/kvdd.md
[orangepi]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/orange-pi.md
[getting-started]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/getting-started.md
[hw-index]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/index.md
[catalog]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/parts-calculator/src/lib/data/catalog.generated.json
[partsjson]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/parts-calculator/catalog/parts.json
[printed-parts]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/printed-parts.md
[servos]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/servos.md
[motors]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/motors.md
[stacking]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/assembly/distribution/stacking-the-layers.md
[abandoned]: https://github.com/basicallysource/sorter-v2/tree/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/abandoned-ideas
[floating]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/concepts/floating-chute-stack.md
