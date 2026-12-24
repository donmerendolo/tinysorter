# 02 · Design principles and cost impact

Date: 2026-12-23. Built on the data in the [Sorter V2 audit](01-sorter-v2-audit.md).

This document evaluates seven ideas for a machine designed for FIRST LEGO League (FLL) teams. For each one, it states what it saves, what it risks and whether it is worth adopting.

> **Session 1 document, kept as published.** Its figures are historical. Session 2 replaced the one-layer concept with the [inverted drum](03-inverted-drum-architecture-and-cost.md), which lists its [corrections to this document](03-inverted-drum-architecture-and-cost.md#16-corrections-to-session-1). [Document 04](04-part-distributions-and-bin-sizing.md#7-what-changes-in-the-earlier-documents) refines the piece counts with real data. Notes marked **Session 2** point to what changed.

**Evidence tags**

- `[F]`: read directly in a file or on a page.
- `[C]`: calculated by us from that data.
- `[E]`: engineering estimate. Assumptions are stated.

USD amounts exclude tax. EUR amounts include VAT when the source price does.

## 1. Result

| Idea | Verdict | Main reason |
|---|---|---|
| 1. Separate function from structure | **Adopt** | Removes 3.9 kg and 137 h of printing |
| 2. Fewer moving things | **Adopt: 1 layer and 0 servos** | The door, servo, board per layer, ribbon cables and cage disappear |
| 3. Nothing that moves on something that moves | **Adopt as a rule** | Every module can be tested on the bench |
| 4. Leave the C-channel core untouched | **Adopt for C2–C4** | It is the only thing proven with thousands of pieces |
| 5. Trommel with an internal helix | **Prototype before CAD** | Lowers the loading mouth by about 40 cm. It saves neither money nor, on its own, a motor |
| 6. Smaller | **Adopt, with one exception** | The 240 mm stator does not fit on 220 mm beds |
| 7. Simple, cheap parts | **Adopt** | This is where the biggest saving is |

Estimated cost of materials, without printer, tools or shipping. V2 includes its Orange Pi; A, B and C assume the team already has a laptop:

| | V2, 1 layer | A · Lite | B · Core | C · 2 layers |
|---|---:|---:|---:|---:|
| USD | 1,534 | **601** | **732** | **904** |
| EUR | 1,689 | **647** | **782** | **953** |
| Difference | — | −61% | −52% | −41% |

These are estimates with a ±20% margin `[E]`. Details are in [section 7](#7-bills-of-materials-compared).

> **Session 2:** the inverted drum's whole-pack catalog benchmark is about 640–650 USD (for 3+1 levels with a NEMA 23 motor), or roughly 310–350 EUR with smart non-Amazon EU/global sourcing, holding 24–40 modular bins instead of 12. See [document 03](03-inverted-drum-architecture-and-cost.md#12-what-it-costs-and-why).

## 2. Who we are designing for

V2 is designed to sort large volumes, as someone selling loose parts on BrickLink would. It supports up to ten layers, carries its own computer and works in bulk `[F]`. An FLL team needs something else:

| | Selling parts on BrickLink | FLL team or school club |
|---|---|---|
| Goal | Separate thousands of part numbers and colors | Return each piece to its compartment |
| Volume | Tens of thousands of pieces | One or several sets of about 500 pieces |
| Useful bins | 54 with 3 layers, 90 with 5 | 12 per pass; 24 if needed |
| Loading height | 1.45 m with 3 layers; 1.77 m with 5 | Within reach of someone aged 9 to 16 |
| Computer | Dedicated, always on | The team's laptop |
| Who maintains it | An experienced hobbyist | Students, with an adult |
| Space | A workshop | A shared classroom: it must be possible to put it away |

### An important change in FLL

The 2026–2027 season, BIOGLOW, will be **the last FIRST LEGO League season** `[F]`. FIRST has announced new programs for 2027–2028, compatible with SPIKE sets until 2028–2029. LEGO Education will run its own competition. SPIKE products were withdrawn from sale on 30 June 2026.

For `tinysorter` this has two sides:

- Sets are no longer easy to replace, so **keeping them complete is worth more than before**.
- The audience may shrink. It is better defined as "FLL teams, their successors and school robotics with LEGO", not just FLL.

Sources: [FIRST LEGO League](https://www.firstinspires.org/programs/fll/), [FIRST K-8 programs](https://www.firstinspires.org/programs/k-8), [LEGO Education](https://education.lego.com/en-us/first-lego-league/partnership-update/).

### How long one set would take

About 490 pieces of a SPIKE Prime set can go through the machine ([section 3](#3-which-pieces-of-an-fll-set-it-accepts)). At 4 pieces per minute (PPM) that is 2 hours; at 5.5 PPM, an hour and a half; at 7 PPM, 1 hour and 10 minutes `[C]`.

A team sorting by hand may be faster `[E]`. The machine offers something else: it works without constant supervision, it does not get tired and it is an educational project in itself. **We should not sell it as a time saver without having measured it.**

## 3. Which pieces of an FLL set it accepts

V2 accepts pieces up to **80 mm in any direction**. The half-size funnel (12 bins) is designed for pieces 64 mm wide and the third-size one (18 bins) for 48 mm `[F]`. The software uses a limit of 80 mm with 12 bins and 50 mm with 18; above that, it discards the piece `[F]`.

We checked that limit against the [inventory of the SPIKE Prime set 45678](https://brickset.com/inventories/45678-1). It lists 557 pieces of 98 designs; LEGO states 528. One Technic module (M) is 8 mm `[C]`:

| Largest dimension | Pieces | Examples | Does it go through the machine? |
|---|---:|---|---|
| Up to 48 mm | 434 (78%) | Pins, bushings, gears, short axles, bricks | Yes |
| 49 to 80 mm | 64 (11%) | 7M and 9M beams, 7M to 9M axles, angled beams, 5×7 frame | **Yes, with 12 bins.** With 18, V2 discards them. The exception is 8 Ø56 wheels |
| Over 80 mm | 32 (6%) | 11M (88 mm), 13M (104) and 15M (120) beams; 11M axle; 7×11 and 11×15 frames; 11×19 panel; 2×16 plate | **No.** They are put away by hand |
| Never, because of material or type | 27 (5%) | Tires, belts, hoses, shock absorbers, ball, motors, sensors, hub, battery and cable | **No.** They are set aside first |

Conclusions:

- **88% of the set, 490 pieces, can go through the machine** `[C]`. The other 67 are the largest and the easiest to recognize at a glance.
- **Use 12 bins, not 18.** With 18, the medium beams and axles would be lost.
- **There are 16 pieces of 72 mm in a doubtful zone**: 9M beams, 9M axles and double angled beams. V2's software accepts them with 12 bins, but its documentation recommends staying at 64 mm or less in that funnel `[F]`. They need testing.
- **Rubber is the biggest risk.** A tire stalls against the channel's fixed wall and does not drop on its own. V2 describes this as "the most frequently reported way a machine stops" `[F]`.
- The 8 Ø56 wheels seem to have the rubber molded onto the rim. This must be confirmed with the set in hand `[E]`.
- **Joined pieces are not identified.** A pin inside a beam looks like a single object.

We have not audited the EV3 sets or the Challenge mission models. The same 80 mm rule applies to them.

> **Session 2:** [document 04](04-part-distributions-and-bin-sizing.md) repeats this check on 7,200 real pieces from 13 designs and on thousands of public sets.

### Proposed layout with 12 bins

Eleven categories and one review bin cover the 490 pieces that can go through `[C]`:

| Bin | Contents | Pieces |
|---:|---|---:|
| 1 | Pins | 191 |
| 2 | Bricks, plates and tiles | 66 |
| 3 | Cross blocks and connectors | 63 |
| 4 | Short axles | 32 |
| 5 | Angled beams and T-beams | 29 |
| 6 | Bushings, joints and gears | 27 |
| 7 | Long axles and links | 21 |
| 8 | Small frames and panels | 20 |
| 9 | Short beams | 13 |
| 10 | Medium beams | 12 |
| 11 | Rims without rubber | 5 |
| 12 | **Review by hand**: minifigures, miscellaneous and everything unidentified | 11 or more |

Pins are 39% of the pieces. A **second pass with only bin 1** separates them by type in about 48 minutes at 4 PPM. That gives more than 20 categories with a single layer and no servo.

### Preparation before loading

1. Put away the electronics and cables.
2. Remove all the rubber: tires, belts, hoses and shock absorbers.
3. Separate any pieces that are joined.
4. Check doubtful pieces with an **80 mm gauge**. A tray with that inside gap works, and so does a 10L axle, which is exactly 80 mm long.
5. Load 1 kg at a time at most `[E]`.

Sources: [preparing the LEGO][preparing], [bins and limits in the software][binlayout].

## 4. The seven ideas

### Effect of each idea on a 1-layer V2

We remove the items from the parts tree and recalculate the purchase with whole packs `[C]`. The net figure adds what replaces them and the items without a price `[E]`.

| Idea | What is removed from V2 | USD | EUR | kg | Hours | Prints | Screws | Net, with replacements |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Printed frame and legs, casters and connectors | −78 | −32 ¹ | −3.9 | −137 | −90 | −102 | ≈ −190 USD |
| 2 and 3 | Door, servo, layer board, ribbon cables, cage and clamp | −88 | −58 | −0.3 | −14 | −21 | −32 | ≈ −110 USD |
| 4 | Nothing in C2–C4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| 5 | C1 and its bulk cap; the trommel comes in | −11 | −16 | −1.2 | −29 | −11 | −14 | **≈ +45 USD** |
| 6 | Going from 3 layers to 1 | −79 | −98 | −4.6 | −167 | −132 | −226 | — |
| 6 | Printed bins; cups or cardboard come in | 0 | 0 | −2.1 | −61 | −18 | 0 | ≈ −25 USD |
| 7 | Orange Pi, its housing and accessories | −115 | −333 ² | −0.2 | −8 | −12 | −22 | ≈ −245 USD |
| 7 | Control board and its housing | −65 | −95 | −0.2 | −8 | −6 | −16 | ≈ −100 USD |
| 7 | Open power supply and its housing | −63 | −56 | −0.4 | −12 | −5 | −16 | ≈ −10 USD |
| 7 | NEMA 23 and its gears | −43 | −39 | −0.1 | −3 | −5 | −15 | ≈ −20 USD |

¹ The catalog gives no euro price for the casters. ² Includes the 245 EUR for the Orange Pi, which has no dollar price.

**The rows cannot be added up.** Several share screws and packs. The only valid totals are those of the lists in section 7.

### Idea 1. What works is not what holds things up

**Rule.** Loads go through flat, stiff, cheap material. Only what touches, guides, moves or precisely locates pieces is printed. Printed parts are small and can be swapped without taking the structure apart.

In V2, 46% of the printed mass is pure structure and another 22% mixes both things `[C]`.

- **Assembly.** A base and a top plate of 10 mm plywood or MDF, joined by straight side panels. 39 of the 45 extrusion cuts and 54 T-nuts disappear `[C]`.
- **Maintenance.** Changing a channel does not loosen the frame. Parts are held with two or three screws and locating stops.
- **Risks.** V2 started with plywood frames and dropped them: the material varies, is weaker, warps and needed a big CNC machine `[F]`. We avoid this with straight cuts that any shop can make, joints with adjustable clearance, and no critical dimension that depends on the board's thickness. The edges must be sealed against moisture.
- **Exception.** The stator will still hold its motor and its lamp, because idea 4 asks us not to touch it.
- **Verdict.** Adopt. Anyone who has 2020 extrusion can use it: the rule is about separating functions, not about the material.

### Idea 2. Reduce what moves

**With one layer, no door is needed.** V2's door decides whether a piece stays in a layer or keeps falling. If there are no more layers, a chute with a fixed slope that turns toward the right bin does the same job.

The servo, the door and its bearings, the adapter board, `RIB1`, `RIB2`, the cage and the clamp all disappear at once. So does the reason for the hard stop at 350°: there is no cable left to break. In addition:

- The chute motor can go **underneath, fixed to the base**. The top gear train and its vertical adjustment are no longer needed.
- A NEMA 17 should be enough. The `floating-chute-stack` concept estimates 0.24 N·m per layer, and that motor gives 0.42 N·m at standstill `[F]`. It must be checked in motion `[E]`.

**Required software change.** V2 allows the servos to be disabled with `--disable servos` `[F]`. But when it discards a piece it opens every door and considers the order done **without moving the chute**. It does this if the piece is too big, if it has no bin, if it is not identified or if there is another loose piece in the channel. Without doors, that piece would fall into the last bin used `[F]` `[C]`. The four branches of [`positioning.py`][positioning] that discard pieces must first aim at the review bin.

| Option | Bins | Servos | Risk |
|---|---:|---:|---|
| **1 layer, 1 pass** | 12 | 0 | Low |
| **1 layer, 2 passes** | More than 20 categories | 0 | Low. It costs time, not parts |
| 2 layers with a fixed actuator | 24 | **1** | High: little room for the lever |

With two layers, **one** servo is enough, not two: the lower layer always diverts, so only the upper one needs a door `[C]`. The software marks a layer without a servo as unusable, so a small stand-in that answers "closed" would be needed `[F]`.

**Verdict.** Adopt one layer and zero servos. Leave two layers for later.

Sources: [`floating-chute-stack`][floating], [V2 motors][motorsdoc], [startup options][globalcfg], [`positioning.py`][positioning].

> **Session 2:** the drum gives several layers with nothing moving on something that moves. Its servos are fixed, and its base motor is a NEMA 23.

### Idea 3. Nothing that moves on something that moves

**Rule.** No motor, sensor, cable, board or adjustment may be mounted on a part that rotates.

The audit found [six violations in V2](01-sorter-v2-audit.md#9-moving-parts-mounted-on-moving-parts), all of them in the chute stack:

| V2 violation | With 1 layer | With 2 layers and a fixed actuator |
|---|---|---|
| Servo on the chute | Goes away | Moves to the frame |
| Door with bearings | Goes away | One remains, with no electricity |
| Adapter board | Goes away | Goes away |
| `RIB2` between chutes | Goes away | Goes away |
| `RIB1` flexing | Goes away | Goes away |
| Funnel held by brackets that flex | Built into the chute | Built into each chute |

With one layer, the rule is met 100%. With two, one moving part remains on another, the door, but with no cables or electrical adjustments.

In a 2-layer V2, removing the doors and everything electrical that rotates eliminates 111 USD, 33 prints and 56 screws `[C]`. The [`floating-chute-stack`](01-sorter-v2-audit.md#12-the-floating-chute-stack-concept) concept explains how to do it, with the space risk its author describes.

**Verdict.** Adopt as a review rule: any design that breaks it needs a written justification.

### Idea 4. Leave the singulation core untouched

The faceted and finned rotors, the stator, the 80 mm drops and the camera lamp stay. They are 21 designs, 68 parts, 2.1 kg and about 71 hours for C2, C3 and C4 `[C]`. That does not include the legs or layout guides, because those do change: they move to the flat structure of idea 1.

| Configuration | Drops that separate | Evidence | Use |
|---|---:|---|---|
| C1 → C2 → C3 → C4 (V2) | 3 | More than 99% separation, according to V2 `[F]` | Reference |
| Trommel → C2 → C3 → C4 | 3 | Untested; keeps V2's stages | Tier B |
| Trommel → C2 → C4 | 2 | V2 says "2 likely sufficient". A variant with a belt + one channel + C4 reached 2–4 PPM, and a second builder reports about 4 PPM with fewer doubles `[F]` | Tier A |

The belt variant is the best lead we have: it already works with **an elevator that meters, one faceted channel and C4**, the same layout as tier A.

- **Saving from removing C3.** Only 19 USD in purchases, because the packs are already paid for, but 0.9 kg, 30 hours and 29 prints `[C]`. It also frees a motor and a camera.
- **P0 stator fault.** The four Ø2.40 mm holes that hold the motor are wrong. They must be re-drilled to Ø2.80 mm before assembly ([details](01-sorter-v2-audit.md#10-open-faults-and-pending-changes)).
- **Risk.** The program links C2's exit to C3's entrance `[F]`. Removing C3 means modifying it.
- **Verdict.** Adopt C2 and C4 unchanged. Decide on C3 with a test, keeping its place reserved on the plate.

Sources: [singulation][singulation], [belt variant][variants], by Marc and another builder, and [feeder control][flow].

### Idea 5. Trommel with an internal helix

It has its own section: [5. The trommel](#5-the-trommel).

### Idea 6. Make it smaller

**Height is not a problem with a single layer.** A 1-layer V2 is loaded at 1.13 m above the floor `[C]`, a height most students can reach. What improves is the footprint, the weight and being able to put it away.

V2's size is set by its bins. For a 500-piece set, half-liter cups are more than enough `[E]`:

| Cups | Diameter of each | Outer diameter of the ring `[C]` |
|---:|---:|---:|
| 12 | 95 mm | **462 mm** |
| 12 | 110 mm | 535 mm |
| 18 | 95 mm | 642 mm |

V2's feeder occupies 556 × 546 mm `[C]`, so the ring of 12 cups fits underneath without sticking out.

| | V2, 1 layer | `tinysorter`, tier A `[E]` |
|---|---|---|
| Footprint | 784 × 836 mm `[C]` | 560 × 560 mm, plus about 450 mm for the trommel |
| Feeder plate | 630 mm above the floor `[C]` | About 330 mm above the table |
| Loading mouth | 1,132 mm above the floor `[C]` | Between 300 and 400 mm above the table |
| Highest point | 1,132 mm above the floor `[C]` | Between 690 and 740 mm above the table |

On a 75 cm table, the mouth would be between 1.05 and 1.15 m: **almost the same as in V2**. On a 45 to 50 cm bench it would drop to 0.75–0.90 m, more comfortable for the youngest. The assumptions are a 120 mm cup, a chute at 35° and a 500 mm trommel at 25° or 30°.

**That result depends on the trommel.** With C1 in its place, the mouth would rise to about 750 mm above the table, that is, 1.50 m above the floor `[C]` `[E]`. That is about 40 cm more, and it would force the use of a low bench.

**Printers.** Of the 21 core designs, only two do not fit in 220 mm: the stator and the motor bracket `[C]`. The bracket can be redesigned. The stator must be printed by someone with a 256 mm bed, or split and singulation tested again. In 180 mm, the rotors and their gears do not fit either.

**Verdict.** Adopt. Everything new is designed for 220 × 220 mm; the stator is the only declared exception.

### Idea 7. Simple parts and cheap processes

| Change | Saving | Condition or risk |
|---|---|---|
| **Laptop instead of the Orange Pi** | ≈ 245 USD | There is an installer for Debian 12, Ubuntu 24.04 and Raspberry Pi OS. On Windows only manual startup is documented, and some camera controls exist only on Linux `[F]` |
| **SKR Pico instead of V2's own board** | ≈ 100 USD | Four motors instead of five. It needs changes in the program ([section 6](#6-motors-and-the-skr-pico)) |
| **External 24 V, 120 W power supply** | ≈ 10 USD | The reason is **safety**: students do not handle mains voltage. V2 measured a 69.9 W peak and recommends 120 W `[F]` |
| **Two screw diameters** | 219 → 53–59 USD | M3 in 3 lengths and M5 in 2, instead of 18 sizes. V2 also plans to move joints from M4 to M5 `[F]` |
| **Less wiring** | 170 → 70 USD | Lamps and motor straight to the board's terminals |
| **Try a cheap camera at C4** | Up to 89 USD | First, the third OV9732 in the pack, which V2 buys and does not use: zero cost. Then, a webcam the team already has |
| **Cardboard bins or cups** | 2.1 kg and 61 h | V2 already publishes a [template for cutting cardboard][bins] `[F]` |
| **Boards cut in 2D** | Included in idea 1 | Straight cuts and drilling templates |

**Laptop performance.** V2 publishes measurements of its detector on a Mac Mini (60–76 images per second without acceleration) and on an Orange Pi 5 (12–21 without it, 42–46 with it) `[F]`. There are none for an ordinary laptop. We would expect it to beat the Orange Pi without acceleration, but it must be measured `[E]`.

Three details that change what seemed obvious:

- **A branded 1080p webcam is not a cheap alternative.** The Logitech C920 costs about 70–85 USD, almost as much as the 89 USD 4K module. A 720p one such as the C270 costs 20–25 USD `[F]`.
- **The external power supply saves almost nothing.** We choose it for safety and to avoid a housing.
- **Removing some screws saves nothing; removing a size does.** V2 pays 219 USD for fasteners and uses 68 USD `[C]`.

Self-tapping into plastic saves inserts, but it only suits joints that are opened a few times `[E]`. Whatever a team takes apart every week should have an insert or a nut. V2 has an ambiguous case: in one variant the self-tapping screws worked and in another they did not hold `[F]`.

**Verdict.** Adopt everything except the camera, which depends on a test.

Sources: [power measurement][kvdd], [Linux installation][linux], [manual startup][swreadme], [detector performance][detector], [variants][variants], [printed parts][printed].

## 5. The trommel

> **Session 2:** "trommel" is the wrong name, because this tube does not sieve. [Document 03](03-inverted-drum-architecture-and-cost.md#9-the-rotary-tube-with-an-internal-helix) renames it, corrects its cost and tests its geometry. It also adds a second candidate, the tilted open spiral cone.

### What it is and what it replaces

A tilted tube that rotates, with a **helix fixed to its inside wall**. It picks pieces up from a low hopper and lifts them little by little to the first channel. It is the opposite of an Archimedes screw: the whole tube turns, not a central shaft. A single moving part, with no links.

| | C1 with bulk cap (V2) | Belt with catches (variant) | Trommel |
|---|---|---|---|
| Replaces | — | C1 and C2 | C1 |
| Loading mouth on the frame of a 1-layer V2 | 1.13 m | Low | About 0.70 m `[C]` |
| Printing | 1.2 kg and 29 h `[C]` | Links, pins and frame | About 0.5 kg `[E]` |
| Evidence | The standard configuration | 200 h of testing and 2–4 PPM | **None** |
| Known problems | Must be loaded at 1.13 m | The belt slipped and a jam broke the shaft `[F]` | Metering, noise and tangles `[E]` |
| Cost compared with C1 | — | No data | **About 45 USD more** `[E]` |

### Geometry

Starting design: 200 mm PVC drainpipe, about 192 mm inside and 500 mm long.

- **Helix pitch: 100 mm or more.** An 80 mm piece must fit between two flights.
- **Free core: 113 mm or more.** That is the diagonal of an 80 × 80 mm piece. A 200 mm tube allows flights up to 39 mm. A 160 mm one only allows 20 mm flights.
- **Gap between flight and tube: 1 mm at most.** The thinnest LEGO element is 3.2 mm and would slip through a larger gap. The joint should be sealed.
- **Lift.** At 25°, a 500 mm tube lifts 211 mm; at 30°, 250 mm `[C]`.

### Physics

**Speed.** The critical speed is the one at which pieces stick to the wall by centrifugal effect: *n* = 42.3 / √*D*, with *D* in meters. For 192 mm that is 96 rpm `[C]`. At 6 rpm or less we are at 6%: the pieces slide and roll, they are not centrifuged.

**Without flights there is no climb.** On V2's chute, pieces got stuck at 13°; at 25°, a piece that lost speed would not slide again, which is why 30° was chosen `[F]`. A smooth tube tilted more than about 25° starts to send them back down `[E]`. It is the radial flight that forms a pocket and prevents the slide back.

**Maximum angle.** With flights, the limit is not the piece rolling back: in theory the helix holds it up to about 80° `[C]`. The limit is that **the pocket empties over the flight** as the tilt increases. Useful volume per turn, in cm³, with a 192 mm tube and a 100 mm pitch `[C]`:

| Flight height | 15° | 20° | 25° | 30° | 35° | 45° |
|---:|---:|---:|---:|---:|---:|---:|
| 15 mm | 24 | 17 | **14** | 11 | 9 | 6 |
| 25 mm | 84 | 61 | **48** | 39 | 32 | 22 |
| 40 mm | 249 | 195 | **152** | 122 | 100 | 69 |

Between 25° and 35° is a reasonable range. We propose 25° as a starting point and a stand adjustable from 15° to 35°.

**The problem is metering, not capacity.** At about 3 cm³ per piece in bulk `[E]`, a full pocket carries up to 5 pieces with 15 mm flights and up to 16 with 25 mm flights. Since each turn unloads one pocket, between **0.25 and 1.5 rpm** on average is enough to feed 4–7 PPM `[C]`. A trommel that works too well would flood C2. That is why low flights are better, moving the tube in pulses only when the camera sees C2's entrance clear. V2's program already treats C1 this way, and it allows for that motor to move something other than a rotor, such as a belt `[F]`.

**Difficult pieces** `[E]`:

- Flat plates and tiles can stick to a smooth wall. The flight pushes them; a textured wall helps.
- Small pins slip through any gap between the flight and the tube.
- Frames, hooks and axles with gears can tangle. Load a little at a time and remove large pieces first.

**Noise.** V2 dropped vibrating channels because they were loud, even though they separated well `[F]`. Plastic rolling inside a PVC tube can be very loud. Turning slowly, lining the outside of the tube and using flexible flights all help. It must be measured before deciding.

**Torque and motor.** A kilogram of pieces off-center needs about 0.5 N·m. Adding the pull out of the hopper and a margin of three, the tube needs between 2 and 5 N·m `[C]` `[E]`. A 24 V worm gearmotor and a friction roller provide that easily. A NEMA 17 with a 25 mm roller would give about 2 N·m, right at the limit: good enough for testing.

**Safety.** A tube turning next to a hopper can trap fingers. We propose a **friction** drive, which slips if something blocks, a clear guard and an accessible stop button.

### Can it screen out large pieces?

Partly. Holes of 50–54 mm in the upper section would let the good pieces fall and take the rest to a reject tray. But a hole selects by the **second** largest dimension, not by length. A 15M beam measures 120 × 8 × 8 mm and goes through end first.

In the SPIKE set, only **6 of the 32 long pieces (19%)** would be rejected reliably `[C]`. The Ø56 wheels and the large tires would also stay out, but not the small ones. **Screening helps, but it does not replace the 80 mm gauge.**

### Cheap construction

| Element | Proposal |
|---|---|
| Tube | 200 mm PVC drainpipe. A 500 mm offcut is enough |
| Helix | Printed segments screwed in place, or a glued flexible strip of TPU or rubber. The segments fit on any bed |
| Support | Four rollers with 608 bearings. V2 buys 20 and uses 5 |
| Drive | Rubber roller or O-ring on the tube. It avoids printing a large ring gear |
| Cradle | Plywood, with adjustable angle |

### Verdict

**Prototype it before drawing the machine.** The idea lowers the loading mouth by about 40 cm and fits ideas 1 and 3. But it does not save money and has no evidence behind it. A full-scale prototype costs about 80 USD and answers the three doubts: metering, noise and tangles.

If it fails, **we go back to C1 without changing the rest**, although the loading mouth rises by about 40 cm. In V2, C1 only moves forward or stops, so the same gearmotor can drive it.

Sources: [V2 chute angle][sorterdoc], [belt variant][variants], [first feeders][feederexp], [feeder control][flow] and [its configuration][flowcfg].

## 6. Motors and the SKR Pico

> **Session 2:** the control board is an [open decision](03-inverted-drum-architecture-and-cost.md#11-electronics-an-open-decision). This section stays as a reference for the SKR Pico.

The SKR Pico drives **four** stepper motors. V2 needs five. That is why its first machines used two of these boards `[F]`.

### The count

| Configuration | Trommel or C1 | C2 | C3 | C4 | Chute | Total | Does it fit? |
|---|---|:-:|:-:|:-:|:-:|:-:|---|
| V2 | Stepper | ● | ● | ● | ● | **5** | No |
| Stepper trommel, everything else intact | Stepper | ● | ● | ● | ● | **5** | **No** |
| **Option 1:** stepper trommel, no C3 | Stepper | ● | — | ● | ● | **4** | Yes, with no spare |
| **Option 2:** DC trommel, with C3 | DC motor | ● | ● | ● | ● | **4** | Yes, with no spare |
| Tier A with a DC trommel | DC motor | ● | — | ● | ● | **3** | Yes, with one spare |

**Replacing C1 with a trommel does not save a motor on its own.** You have to remove C3 or use a DC motor.

| | Option 1: stepper | Option 2: DC motor |
|---|---|---|
| For | Exact speed, can reverse to clear jams and has a current limit | Frees a driver and is cheap |
| Against | Forces us to give up C3 | Only starts and stops. It cannot reverse without an H-bridge |
| Connection | E0 connector | HE0 power output, with a flyback diode and a fuse |

**Recommendation.** Test the trommel with a stepper, because it lets us explore speeds. Build the machine with option 2: it leaves a free driver in tier A and lets us add C3 later **without changing the board**.

### Changes needed in the program

- Startup requires all five motors by name: `c_channel_1`, `c_channel_2`, `c_channel_3`, `carousel` and `chute`. If one is missing, it stops with the error "Missing required steppers" `[F]`. **Both options need that patch** in [`motors.py`][motorspy].
- The firmware assigns names by profile: feeder or distribution, not both at once. A new profile with both is needed.
- Without C3, C2's control must look at C4's entrance.

### Differences between the boards

We compared [V2's profile for the SKR Pico][skrh], the one for its [own board][v12h] and the [manufacturer's documentation](https://github.com/bigtreetech/SKR-Pico):

| Function | V2's board | SKR Pico | Solution |
|---|---|---|---|
| Motors | 5 | 4 | See the count above |
| Stall detection (StallGuard) | 5 DIAG signals | V2's profile disables it: `STEPPER_DIAG_PINS = {-1, -1, -1, -1}` | Also disable it in C4's configuration, where V2 enables it by default |
| Chute homing | Limit switch | Limit switch. Input 3, GPIO16 (E0-STOP) | Works unchanged |
| LED outputs | 2, dimmable | `LED_OUTPUT_COUNT = 0` | Connect the lamps to **HB (GPIO21)**. Dimming from the interface needs a small firmware change |
| Trommel motor | — | **HE0 (GPIO23)** | External flyback diode and fuse |
| Fan | — | GPIO17 | It stays **always on**. Reserve it for cooling the drivers |
| Servos | PCA9685 on the board | External PCA9685 module on GPIO0 and GPIO1, or the SERVOS connector (GPIO29) with a patch | Tier C only |

Four traps worth knowing:

1. **`FAN0` is no good for the lamps.** The firmware turns it on at every start to cool the board `[F]`.
2. **The names do not match.** The firmware's `FAN0` is labeled **FAN1** on the board `[F]`.
3. **One V2 comment is wrong.** It calls the GPIO21 output "neopixel", but that is the heated bed output (HB). The RGB connector is GPIO24 `[F]`.
4. **The board can detect stalls.** It has DIAG jumpers for each motor, but they share a pin with that axis's limit switch: you use one or the other `[F]`. Since we only need one limit switch, three axes could be enabled in the future with a firmware change `[E]`.

**Power ratings.** The manufacturer gives a maximum of 70 W for HE0 and 240 W for HB at 24 V `[F]`. The three lamps add up to about 27 W `[C]`. It does not publish the limit of the fan outputs, so we do not use them for loads. It also recommends cooling from 0.8 A per motor; the chute uses about 0.94 A at V2's setting `[C]`.

**Buying detail.** The GST120A24-P1M power supply has a 5.5 × **2.5** mm plug. The connectors V2 uses are 5.5 × 2.1 mm and do not mate well.

Sources: [V2 control board][pico], [SKR Pico FAQ](https://support.biqu3d.com/hc/en-us/articles/6339966579865-SKR-PICO-V1-0-FAQs), [firmware][firmware].

## 7. Bills of materials compared

### What each tier is

| | V2, 1 layer | A · Lite | B · Core | C · 2 layers |
|---|---|---|---|---|
| Feeder | C1–C4 | Trommel + C2 + C4 | Trommel (or C1) + C2 + C3 + C4 | Same as B |
| Bins | 12 or 18 | 12 | 12 or 18 | 24 to 36 |
| Servos | 1, on the chute | **0** | **0** | 1, fixed to the frame |
| Stepper motors | 5 | 3 (or 4) | 4 | 4 |
| Board | V2's own | SKR Pico | SKR Pico | SKR Pico |
| Computer | Orange Pi 5 | The team's | The team's | The team's |
| C4 camera | 4K | The spare OV9732 | 4K, if the cheap one is not enough | 4K |
| Structure | 2020 extrusion and printed joints | Flat board | Flat board | Flat board |
| Printing | 10.6 kg · 351 h `[C]` | ≈ 2.9 kg · 100 h `[E]` | ≈ 3.8 kg · 130 h `[E]` | ≈ 4.7 kg · 160 h `[E]` |

Tier B with C1 instead of the trommel also fits on the SKR Pico, but only if C1 uses the DC motor.

### Cost by item, in USD

V2 catalog prices in whole packs `[C]`, prices found in shops `[F]` and estimates `[E]`:

| Item | V2, 1 layer | A | B | C |
|---|---:|---:|---:|---:|
| Motors | 93 | 43 | 54 | 72 |
| Control board and drivers | 147 | 45 | 45 | 53 |
| Computer and accessories | 256 | 21 | 21 | 21 |
| Cameras | 119 | 30 | 119 | 119 |
| Power | 45 | 55 | 55 | 64 |
| Bearings and Lazy Susan | 73 | 41 | 41 | 55 |
| Fasteners | 219 | 53 | 59 | 69 |
| Casters or feet | 60 | 6 | 6 | 6 |
| Chute transmission | 10 | 10 | 10 | 10 |
| Wiring, LEDs and connectors | 170 | 70 | 72 | 72 |
| Structure and guards | 155 | 106 | 106 | 192 |
| Trommel, without motor | 0 | 57 | 57 | 57 |
| Bins | 0 ³ | 10 | 15 | 25 |
| Filament | 187 | 54 | 72 | 90 |
| **Total USD** | **1,534** | **601** | **732** | **904** |
| **Total EUR** | **1,689** | **647** | **782** | **953** |
| Difference from V2 | — | −61% | −52% | −41% |
| Estimated share `[E]` | 26% | 18% | 16% | 17% |
| **Prudent budget**, USD ⁴ | 1,804 | **731** | **881** | **1,079** |
| **Prudent budget**, EUR ⁴ | 1,982 | **784** | **940** | **1,136** |

³ Without the 18 printed bins, which add 2.1 kg. ⁴ Total plus 15% for contingencies and 40 for shipping `[E]`. Totals may be off by one because of rounding. Filament in whole 1 kg spools at 18 USD: 3 spools in A (≈ 2.9 kg), 4 in B (≈ 3.8 kg) and 5 in C (≈ 4.7 kg).

For comparison: V2 states 1,400 to 1,700 USD for 1 layer `[F]`.

If the cheap camera passes its test, tier B drops to about **643 USD**. Printer and tools are never included. **A team without a laptop must add about 245 USD** for the Orange Pi and its accessories.

### New prices used

| Item | Price used | Other prices seen |
|---|---|---|
| SKR Pico | 35.68 USD, [launch price](https://www.cnx-software.com/2022/01/27/btt-skr-pico-a-raspberry-pi-rp2040-based-3d-printer-control-board/); 28.25 EUR at [TinyTronics](https://www.tinytronics.nl/en/development-boards/3d-printing/bigtreetech-skr-pico-v1.0-3d-printer-motherboard) | 26.58 USD on sale and 55.68 regular price at the [manufacturer's shop](https://biqu.equipment/products/btt-skr-pico-v1-0), plus shipping |
| GST120A24-P1M power supply, 24 V and 120 W | 42.90 USD at [Bravo Electro](https://bravoelectro.com/gst120a24-p1m.html) | 47.35 USD at [Future Electronics](https://www.futureelectronics.com/p/electromechanical--power-supplies--ac-dc/gst120a24-p1m-mean-well-3139014) |
| 24 V JGY-370 gearmotor | 17.42 USD on [eBay](https://www.ebay.com/itm/389472735954) | 15.29 USD at [Ozrobotics](https://ozrobotics.com/shop/worm-geared-motor-brush-motor-jgy-370-self-locking-low-speed-worm-gear-24v/) |
| 122 × 250 cm plywood, 10 mm | 61.99 EUR at [Leroy Merlin](https://www.leroymerlin.es/productos/tablero-de-contrachapado-crudo-122x250x1-cm-anchoxaltoxgrosor-18896535.html) | 36 EUR for the 9 mm one at [Obramat](https://www.obramat.es/productos/tablero-contrachapado-de-pino-fenolico-244x122x0-9cm-25150650.html) |
| 200 mm PVC tube, 3 m | 41.90 EUR at [Leroy Merlin](https://www.leroymerlin.pt/produtos/tubo-de-pvc-saneamento-sn02-200mm-3m-19386465.html) | Only 0.5 m is used: an offcut is almost free |
| Webcams, for the test | Not included | [C270](https://www.walmart.com/ip/17616997), 19.98 USD; [C920](https://www.walmart.com/ip/Logitech-C920-HD-Pro-Webcam/19721137), 74 USD |

**How we got them.** The CNX Software, Ozrobotics and Walmart prices were read on their pages. The others, and the SKR Pico's power limits, come from search engine results, because those pages block automated reading. Confirm them before buying.

Estimates `[E]` included in A, B and C: brackets and wood screws, 20 USD; clear guard, 20; USB hub and cable, 21; connectors, 8; chute transmission, 10; trommel rollers and drive, 12; feet, 6; power connector, 5; cups or cardboard, 10 to 25. Tier C has two boards, more brackets and guards (30 USD each) and a PCA9685 module (8 USD).

### The effect of packs

A single machine pays for a lot of leftovers. **If three teams buy together, V2's parts go from 942 to 679 USD per machine and the fasteners, from 219 to 110 USD** `[C]`. Organizing a purchase by club or region saves as much as several design decisions.

### What each tier loses and keeps, and what must be tested

| Tier | Keeps from V2 | Loses | Test before freezing the CAD |
|---|---|---|---|
| **A** | C2, C4, lamps, identification and homing | C3, reject tray, stall detection and 4K camera | Separation with two drops, trommel, cheap camera, chute without a door and review bin |
| **B** | All three drops and all the optics | Reject tray and stall detection | Trommel, chute without a door and review bin |
| **C** | Same as B | Simplicity: a door comes back | Everything in B, and the actuator lever in a 20 mm gap |

## 8. Assembly and maintenance

| Task | V2 | `tinysorter`, design target `[E]` |
|---|---|---|
| Assembly order | The complete frame first and the chutes afterwards, inside the closed tower `[F]` | Independent modules tested on the bench |
| Ribbon cable in the tower | Sockets are hard to reach; J3 and J4 get swapped `[F]` | Does not exist |
| Bending fatigue | `RIB1` bends on every turn `[F]` | No cable crosses a rotating joint |
| Clearing a jam in the chute | Access through the tower | The chute lifts out by hand |
| Changing a channel | Screwed to a 3.1 kg interface | Two or three screws and locating stops |
| Tools | Several wrenches for 18 sizes, and a soldering iron for 115 inserts | Two wrenches and about 40 inserts |
| Mains voltage | The fused inlet is wired by hand `[F]` | You only plug in a certified power supply |
| Jam | StallGuard stops the motor `[F]` | At first, by camera and timeout |

**Proposed requirement:** replace any module in 10 minutes with a single tool and without touching another module.

Losing StallGuard is a real step back. A motor that stalls loses its position without warning. We make up for it by re-homing the chute every so many pieces and watching the times.

## 9. Tests before CAD

The thresholds are proposals `[E]` that the team must confirm. The first five tests decide the architecture.

| # | Question | Minimum setup | Accepted if | Decides |
|---:|---|---|---|---|
| **P1** | Are two drops enough? | V2's C2 and C4, fed by hand and in pulses | At most 2% doubles in 200 pieces | Tier A or B |
| **P2** | Does the trommel meter? | 200 mm tube, 15 and 25 mm flights, 15° to 35°, stepper motor | 1 to 6 pieces per pulse and no jams in 30 minutes | Trommel or C1 |
| **P3** | Is the noise tolerable? | The same tube, with and without lining | 60 dB(A) or less at 1 m | Trommel or C1 |
| **P4** | Does the chute work without a door? | Chute at 30°, 35° and 40° with 12 cups | 196 of 200 pieces in their cup | Height of the machine |
| **P5** | Is a cheap camera enough? | OV9732, the team's webcam and IMX415, with the same 100 pieces | At most 3 fewer hits than the 4K | 89 USD |
| P6 | Can an ordinary laptop handle it? | V2's detectors without acceleration | 10 images per second per camera or more | Computer |
| P7 | Are pieces discarded properly? | Review-bin patch | 50 of 50 discards in their bin | Data reliability |
| P8 | Does it start with 4 motors? | SKR Pico with the motor patch | Homing and rotation of all four, 100 starts | Board |
| P9 | Do the outputs hold up? | Lamps on HB and motor on HE0, 1 hour | Below 60 °C | Wiring |
| P10 | Is a NEMA 17 enough for the chute? | Chute with a simulated load | 1,000 moves without losing steps | Motor |
| P11 | Is the board stiff enough? | 560 mm plate with 10 kg | Less than 0.5 mm of deflection | Thickness |
| P12 | Does the stator hole hold up? | Test cylinders at Ø2.40 and Ø2.80 | 10 assemblies without cracking | P0 fault |
| P13 | Does a real set go through? | Complete SPIKE Prime set, prepared as in section 3 | Fewer than 3 stops per set | Final validation |
| P14 | Is the drive safe? | Block the tube with a wooden dowel | The roller slips without breaking it | Guards |

P1 and P4 need no new electronics. P2 and P3 share a setup. **This first block costs about 80 USD for the trommel, plus two printed channels**, and it can save redesigning the whole machine.

> **Session 2:** the [mechanical tests in document 03](03-inverted-drum-architecture-and-cost.md#15-mechanical-tests) replace P2, P3, P4, P10 and P11.

## 10. Limits of the analysis

- There is no prototype. The performance figures are V2's or its variants'.
- Volume per piece, pocket filling, thresholds and the new machine's heights are estimates.
- The breakdown by size depends on an inventory published by a third party. It is worth counting a real set.
- Sorting needs the internet. Photos of each piece are sent to an external service `[F]`; many schools filter their network.
- Prices change. The catalog's are from September and October 2026.

The decisions that follow from this analysis are proposed in [ADR 0001](../adr/0001-fll-scope-and-design-principles.md).

[preparing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/sorter/preparing-lego.md
[binlayout]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/irl/bin_layout.py
[positioning]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/subsystems/distribution/positioning.py
[motorspy]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/hardware_settings/motors.py
[bins]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/assembly/install-bins.md
[skrh]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/firmware/sorter_interface_firmware/hwcfg_skr_pico.h
[v12h]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/firmware/sorter_interface_firmware/hwcfg_basically_v1_2.h
[firmware]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/firmware/sorter_interface_firmware/sorter_interface_firmware.cpp
[pico]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/pico.md
[floating]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/concepts/floating-chute-stack.md
[motorsdoc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/motors.md
[globalcfg]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/global_config.py
[singulation]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/c-channel-singulation/index.md
[variants]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/variants.md
[flow]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/subsystems/feeder/pulse_perception/flow.py
[flowcfg]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/subsystems/feeder/pulse_perception/config.py
[sorterdoc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/sorter.md
[feederexp]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/feeder-experiments/index.md
[kvdd]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/notes/kvdd.md
[linux]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/sorter/installation/linux-generic.md
[printed]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/printed-parts.md
[swreadme]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/README.md
[detector]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/object-detection/index.md
