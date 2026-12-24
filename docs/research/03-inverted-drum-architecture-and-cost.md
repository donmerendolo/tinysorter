# 03 · Inverted drum: architecture, physics and cost

Date: 2026-12-24. Analyzes the [concept sketch `idea-tinysorter`](../concepts/idea-tinysorter.pdf). Built on the [Sorter V2 audit](01-sorter-v2-audit.md) and the [seven-principle analysis](02-design-principles-and-cost-impact.md). Where it contradicts the latter, what is written here applies: changes are listed in [section 16](#16-corrections-to-session-1). For real LEGO part counts, color contrast and bin sizing, see [document 04](04-part-distributions-and-bin-sizing.md).

**Evidence tags**

- `[F]`: read directly in a file or on a page.
- `[C]`: calculated by us from that data.
- `[E]`: engineering estimate. Assumptions are stated.

USD amounts exclude tax; EUR amounts include 21% VAT. Exchange rate from Session 1: 1 EUR = 1.0678 USD.

## 1. Result

The core idea survives the math. In V2, the chute rotates—loaded with servos, PCBs and ribbon cables. Here **the passive bin drum rotates and everything else stays fixed**. That achieves two goals Session 1 treated as incompatible: multiple levels and zero moving parts mounted on moving parts.

| Question | Short answer | Detail |
|---|---|---|
| Does the kinematics work? | Yes on paper: 32 or 40 bins on `3+1` levels (30–48 on `4+1`), zero rotating cables and continuous 360° rotation | [Section 3](#3-the-architecture) |
| Which motor is needed? | A NEMA 17 suffices for 3–4 levels, yet the baseline picks a **NEMA 23** (~+15 USD / +15 EUR) for vertical-scaling headroom (≥2.4× margin up to 8 full levels) | [Section 4](#4-the-drum-mass-inertia-and-motor) |
| Will pieces bounce out? | Yes without damping. On `3+1`, pieces reach 2.7 m/s at level 3 and 3.3 m/s at the bottom (3.2 and 3.7 m/s on `4+1`). Soft liners and a lip are mandatory | [Section 5](#5-the-drop-chute-fall-flaps-and-bounce) |
| Does the helical tube reject oversize parts? | **Only wide ones.** A long beam lies flat across the groove and rides up | [Section 9](#9-the-rotary-tube-with-an-internal-helix) |
| What does it cost? | Whole-pack catalog benchmark (4+1): **647 USD** all new / **437 USD** reuse (`3+1` + NEMA 23 ≈ **640–650 USD**). Smart non-Amazon EU/global sourcing (`3+1`, NEMA 23, all new): **~310–350 EUR** `[E]` | [Section 12](#12-what-it-costs-and-why) |
| And per bin? | Whole-pack `4+1`: **21.6 and 14.6 USD** (vs 87+ for 1-layer V2, 35+ for 3-layer V2, 50 for Session 1). Smart EU `3+1`: **~8–11 EUR/bin** `[E]` | [Section 12](#cost-per-bin) |

What the sketch does not eliminate: V2's feeder still sits on top, making loading height 1.17 m on `3+1` (1.31 m on `4+1`) if C1 is kept, and a realistic floor around 310–350 EUR all new with non-Amazon suppliers (no credible path below ~240–280 EUR even with reuse and group buys).

Nothing has been built. Cost estimates carry a ±20% margin `[E]`.

## 2. The sketch

![Hand-drawn sketch: top shows Sorter V2's hex tower with an arrow pointing to tinysort, a round bin drum beside an aluminum frame. Bottom shows a cross-section with the central shaft, bins, vertical drop chute with four flaps, and bottom level for larger parts](../concepts/idea-tinysorter.png)

[Original PDF](../concepts/idea-tinysorter.pdf). Verbatim handwritten Spanish labels `[F]` with English translations:

- *"estructura de aluminio extruido"* (**extruded aluminum frame**): a rectangular portal whose left leg forms the drum's axis.
- *"piezas funcionales no son estructurales"* (**functional parts are not structural**): points to the vertical drop chute, which hangs from the portal without supporting it.
- *"compartimentos que se pueden quitar y diseño ergonómico"* (**removable compartments with ergonomic design**).
- *"nivel para piezas más grandes"* (**level for larger parts**), at the very bottom.

The feeder is intentionally omitted: V2's C-channels remain fixed above the drop chute entrance.

**What the sketch leaves open and the owner's confirmed choices:**

| Open item in sketch | Initial Session 2 assumption | Confirmed owner choice |
|---|---|---|
| How many columns? (five radial divisions drawn) | 6 (also compared 8) | **24-slot (15°) combinable modular grid** (`30°`, `45°`, `60°` or `90°` bins mixed per level) |
| Fixed mast or rotating shaft? | Fixed mast | **Rotating 2020 aluminum central shaft** (floors bolt to its T-slots; bottom axial+radial bearing + top 6806 collar) |
| How many small-part levels? (four flaps, five slots drawn) | 4 upper levels | **3 upper levels + 1 bottom level (`3+1`)**; vertically scalable in 140 mm steps |
| Does the bottom level rotate? | Rotating ring (also compared fixed tray) | **Rotating multi-sector ring** (fixed tray kept only as a simplified test fallback) |
| Base footprint | Sized to drum | **Wide base covering at least the full drum diameter** |

Because the initial physics tables below were modeled for `4+1` (4 upper levels + 1 bottom ring, 6 or 8 columns), we keep those exact audited numbers and note the `3+1` deltas wherever they apply.

## 3. The architecture

### What rotates and what stays fixed

```text
                                                piece, from C4
        upper beam, 2020 extrusion                    |
 +----------------------------------------------------|-------------+
 |                        ||                          v             |
 |                        ||                    |          |        |
 |        +-----------+   ||   +-----------+    |          |        |
 |        |  level 1  |   ||   |  level 1  |    #          |        |  flap 1, closed
 |        +-----------+   ||   +-----------+    |          |        |
 |        |  level 2  |   ||   |  level 2  |    #          |        |  flap 2, closed
 |        +-----------+   ||   +-----------+    |        / |        |
 |        |  level 3  |   ||   |  level 3  |          /    |        |  flap 3, open:
 |        |           |   ||   |           | <--    /      |        |  piece enters bin
 |        +-----------+   ||   +-----------+    | /        |        |
 |                        ||                                        |
 |   +----------------+   ||   +----------------------------+       |
 |   |  bottom ring   |   ||   |        bottom ring         |       |  no flap
 |   +----------------+   ||   +----------------------------+       |
 |                        ||                                        |
 +------------------------++----------------------------------------+
        wide base 2020   rotating 2020 shaft

     <-------- drum: rotates ------->           <- chute: fixed ->
```

*(Shown for the confirmed `3+1` baseline; adding a 4th upper level inserts one more 140 mm pitch band and fixed servo flap.)*

Each flap hinges along the bottom edge of its window. Closed, it seals the window so the piece keeps dropping. Open, it rests against the outer chute wall, forming a ramp into the bin.

In the sketch, the shaft doubles as the portal's left leg. We add an outer four-support gantry frame for the reason explained in [What it costs mechanically](#what-it-costs-mechanically).

```mermaid
flowchart LR
  subgraph FIXED["Fixed to frame: everything wired"]
    FD["V2 feeder<br/>C1–C4"] --> CH["Vertical drop chute"]
    CH --> F1["Flaps 1 to 3 (or 4)<br/>fixed servos"]
    CH --> BO["Bottom exit<br/>no flap"]
    MO["NEMA 23 & belt"]
    SE["Homing sensor"]
  end
  subgraph ROTATES["Rotates: zero electronics"]
    SB["Upper bins<br/>levels 1 to 3 (or 4)"]
    BB["Bottom ring bins<br/>49–80 mm parts"]
  end
  F1 --> SB
  BO --> BB
  MO -. turns shaft .-> ROTATES
  SE -. reads flag .-> ROTATES
```

### Comparison

| | V2, 1 layer | V2, 3 layers | Session 1, tier A | **Inverted drum (`4+1` modeled / `3+1` baseline)** |
|---|---|---|---|---|
| What rotates | Chute with door, servo, PCB and cable | Three of them | Doorless chute | **Passive bin drum + rotating 2020 shaft** |
| Levels | 1 | 3 | 1 | **3 + 1** *(baseline)* / 4 + 1 *(modeled)* |
| Bins | 12 or 18 | 36 or 54 | 12 | **32 or 40** (`3+1` 24-slot) / 30 or 40 (`4+1`) |
| Servos | 1, rotating | 3, rotating | 0 | **3** (`3+1`) / 4 (`4+1`), **fixed** |
| Moving-on-moving items `[C]` | 5 | 15 | 0 | **0** |
| Flexing ribbon cables | 1 | 3 | 0 | **0** |
| Max rotation | 350°, hard stop `[F]` | 350° `[F]` | Continuous | **Continuous 360°, shortest path** |
| Avg / max travel `[C]` | 119° / 330–340° | 119° / 330–340° | 90° / 180° | **90° / 180°** |
| Stepper motors | 5 (incl. NEMA 23) | 5 | 3 + 1 DC | 4 NEMA 17 + **1 NEMA 23** (or 3 + 1 DC + 1 NEMA 23) |
| Footprint | 784 × 836 mm `[C]` | 784 × 836 mm | 560 × 560 mm + 450 tube | ≈ 680 × 680 mm (Ø600 ring) or ≈ 560 × 600 mm (Ø360) `[E]` |
| Loading mouth height | 1.13 m `[C]` | 1.45 m `[C]` | 1.05–1.15 m on desk | **1.17 m** with C1 on `3+1` (1.31 m on `4+1`); ≈ **0.74 m** with cone/tube `[C]` `[E]` |
| 2020 extrusion | 10.9 m `[C]` | 18.5 m `[C]` | None | 6–7 m (`3+1`) / 7–10 m (`4+1`) `[E]` |
| Assembly order | Closed tower first, chutes inside `[F]` | Same | Modules | Drum and chute bench-tested separately; joined last |
| Bench servicing | Open the tower | Open the tower | Single level | Swap a flap or bin without touching the frame |
| Adding a level | +12–18 bins, 100–150 USD `[F]`, rotating servo & PCB | Same | Impossible without flap | +8–12 bins, ≈ 20 USD, +140 mm height, 1 fixed servo `[E]` |
| Evidence | Built & running | Built & running | None | **None** |

In V2 we count servo, door, adapter PCB and funnel per layer plus ribbon cables (one to the base and one between each pair of chutes). Average travel is between two random bins.

### What it costs mechanically

The inversion is not free. Five drawbacks do not exist in V2:

1. **The load rotates.** V2's chute weighs the same empty or full; the drum grows heavier as bins fill and can become unbalanced.
2. **The chute sits off-center.** Roughly 230 mm from the shaft, so the feeder must be offset or C4's exit guided sideways.
3. **Every extra level raises the feeder** by 140 mm.
4. **A flat single-plane portal cannot support the feeder.** With ~6 kg on top, four vertical supports are required `[E]`. That is why we budget 6–10 m of 2020 extrusion instead of ~2.8 m.
5. **Shear point** between each fixed window edge and the passing bin dividers. At the outer ring, speed reaches 0.6 m/s with 11–22 N pushing force `[C]`. Around minors, it requires a transparent guard with an interlock stop `[E]`.

V2's [`floating-chute-stack`][floating] concept aims for the same goal (removing electronics from the rotating stack) while keeping the chute rotating, which its author marks high-risk because lever space is tight `[F]`. Here that problem disappears because each servo sits beside its own stationary flap.

Sources: [how the sorter is put together][sorterdoc], [floating chute stack][floating], [getting started][getting].

## 4. The drum: mass, inertia and motor

### 6 vs 8 columns and the 24-slot modular grid

Starting dimensions `[E]`: Ø360 mm upper drum (180 mm radius, 45 mm core), 140 mm pitch between upper levels, and a bottom ring from 190 to 300 mm radius (Ø600). Inner drop chute: 90 × 90 mm (96 mm outside). Results `[C]`:

| | 6 columns (60°) | 8 columns (45°) |
|---|---:|---:|
| Bin mouth width | 180 mm | 138 mm |
| Clearance per side of 90 mm chute | 42 mm | 21 mm |
| Small bin (60 mm fill) | 0.95 L | 0.72 L |
| Large bottom bin (100 mm fill) | 2.8 L | 2.1 L |
| Total bins (`4+1` / `3+1`) | 30 / 24 | 40 / 32 |
| Small bin printed in one piece | 220 mm bed (tight on 180) | 180 mm bed |
| Large bin printed in one piece | Exceeds 256 mm | Fits 256 mm only |

**24-slot modular update.** Rather than hard-coding 6 or 8 columns, the confirmed design uses a **24-slot (15°) angular grid** (`LCM(4, 6, 8, 12) = 24`) so bins of `30°` (2 slots), `45°` (3 slots), `60°` (4 slots) or `90°` (6 slots) can be mixed and matched on each level and mapped in software.

**Geometry catch from [document 04](04-part-distributions-and-bin-sizing.md#which-bins-clear-the-chute-window):** on a Ø360 drum, a `30°` bin mouth is **93 mm**, narrower than the **96 mm** outer chute width (−1 mm per side). Using `30°` bins requires either narrowing upper chute windows to **64 mm** (safe because upper levels take ≤48 mm parts) or enlarging the drum to **Ø450**; otherwise **`8 × 45°`** (`32` total bins on `3+1`) is the safe fallback.

### Mass and inertia

Hollow cylinder formula: *I* = ½·*M*·(*R*² + *r*²). Initial Session 2 assumptions (`4+1`, `[E]`): discs and core 1.7 kg; cardboard bins 35 g / 90 g; printed bins 80–100 g / 200–250 g; bulk LEGO 0.40 kg/L ("in use" = 5 kg LEGO, 1.8 kg in bottom ring). *[Document 04](04-part-distributions-and-bin-sizing.md#mass-inertia-and-motor) later lowered realistic loose LEGO density to **0.25–0.27 kg/L**, reducing full `4+1` mass from ≈ 22 kg to **≈ 16 kg** and full `3+1` mass to **≈ 14 kg**.]*

| Case (`4+1`, 0.40 kg/L conservative) | Rotating mass | Inertia (kg·m²) | Torque for 180° in 3 s | Torque for 180° in 2 s |
|---|---:|---:|---:|---:|
| 6 columns, cardboard, empty | 3.1 kg | 0.10 | 0.14 N·m | 0.32 N·m |
| 6 columns, cardboard, in use | 8.1 kg | 0.27 | 0.38 N·m | 0.85 N·m |
| 6 columns, printed, in use | 10.6 kg | 0.36 | 0.50 N·m | 1.12 N·m |
| 8 columns, cardboard, empty | 3.5 kg | 0.12 | 0.16 N·m | 0.37 N·m |
| 8 columns, cardboard, in use | 8.5 kg | 0.29 | 0.40 N·m | 0.90 N·m |
| 8 columns, printed, in use | 10.9 kg | 0.37 | 0.51 N·m | 1.15 N·m |
| All bins full, printed (at 0.40 kg/L) | ≈ 22 kg | 0.78 | 1.09 N·m | 2.46 N·m |

Torque assumes symmetric acceleration and braking: α = 4θ/*t*². Two conclusions:

- **Column count barely affects inertia**; payload dominates.
- **The Ø600 bottom ring contributes two-thirds of the inertia.** Per kilogram, rotating the outer ring costs 3.7× as much as the upper drum. Without it (or on a Ø360 bottom ring), working inertia drops to 0.09–0.17 kg·m².

### Motor and transmission

V2's NEMA 17 holds 0.42 N·m `[F]`; assuming half while moving `[E]` with a 20T pulley driving a 188T printed wheel (Ø120 mm, 9.4:1 reduction) delivers **1.97 N·m** at the drum `[C]`. Adding 0.2 N·m friction `[E]`:

| Condition (conservative 0.40 kg/L) | NEMA 17 · 180° in 3 s | NEMA 17 · 180° in 2 s |
|---|---|---|
| In use (5 kg LEGO) | 2.8–3.4× margin | 1.5–1.9× margin |
| All bins full (≈ 22 kg) | 1.5× margin | **Insufficient** |

**Owner decision: fit a NEMA 23 (~1.8–2.0 A, ~1.2–1.5 N·m, TMC2209-compatible).** While a NEMA 17 is enough for 3–4 levels (especially at the realistic 0.25–0.27 kg/L density from document 04), a NEMA 23 adds only **~+15 USD / +15 EUR** and gives **5.6–7.1 N·m** dynamic at the drum (assuming half holding torque × 9.4:1). [Document 04](04-part-distributions-and-bin-sizing.md#mass-inertia-and-motor) validates that margin: **≥2.4× even with 8 full levels turning 180° in 2 s**, and ≥2.1× even if LEGO compacted to 0.40 kg/L on 4 full levels.

- **Resolution.** One full motor step is 0.19°, or 0.6 mm at the rim `[C]`.
- **Settling.** Motor and drum form an ~11 Hz spring `[C]`. Settling time must be measured.
- **Homing.** Continuous rotation allows passing the homing sensor on any full turn to clear drift.

### Bearings, imbalance and rotating 2020 central shaft

- **Bottom:** a 200 mm Lazy Susan (like V2's, rated ≥22.7 kg `[F]`) supports the axial weight and handles 3+1 (~14 kg full) and 4+1 (~16 kg full) comfortably. Scaling past 5–6 levels reaches that limit (24 kg at 8 levels), requiring a 300 mm Lazy Susan (~20 USD).
- **Central shaft (confirmed):** a **rotating 2020 aluminum extrusion** lets floor discs bolt straight into its T-slots with no concentric sleeve needed. The bottom couples to the Lazy Susan / thrust+radial bearing and drive pulley; the top carries a printed cylindrical collar riding inside a fixed **6806 radial bearing** in the gantry beam (free to slide vertically). V2 buys 6806 bearings in packs of 10 and uses 4; its Ø30 mm bore clears 2020's 28.3 mm diagonal `[C]`.
- **Worst-case imbalance:** one full column against empty opposites creates 4.4 N·m overturning torque, putting **5.9 N** on the upper bearing `[C]`.
- **The upper gantry beam is structural, not decorative.** Under 5.9 N, a cantilevered 2020 shaft bends **2.1 mm**; braced at both ends it bends **0.13 mm** `[C]`.
- **It also suppresses wobble.** In V2 the stack rises and falls ~1 mm per turn `[F]`; on a 200 mm turntable with no top guide that produces 3.5 mm of sway at 0.7 m height `[C]`.

*(Alternative retained for reference: a fixed 2020 mast with bearings inside each drum hub gives slightly lower shaft mass, at the cost of extra internal hubs and harder floor attachment.)*

Sources: [V2 motors][motorsdoc], [Lazy Susan][lazy], [how the sorter is put together][sorterdoc].

## 5. The drop chute: fall, flaps and bounce

### Impact speed

*v* = √(2·*g*·*h*) measured from the chute entrance `[C]`. Level 1 sits 100 mm down.

| Level | Drop (140 mm pitch) | Time | Speed, 120 pitch | **140 pitch** | 160 pitch |
|---|---:|---:|---:|---:|---:|
| 1 | 0.10 m | 0.14 s | 1.4 m/s | **1.4 m/s** | 1.4 m/s |
| 2 | 0.24 m | 0.22 s | 2.1 m/s | **2.2 m/s** | 2.3 m/s |
| 3 *(last upper, `3+1`)* | 0.38 m | 0.28 s | 2.6 m/s | **2.7 m/s** | 2.9 m/s |
| 4 *(if scaled to `4+1`)* | 0.52 m | 0.33 s | 3.0 m/s | **3.2 m/s** | 3.4 m/s |
| Bottom (`3+1` / `4+1`) | 0.56 / 0.70 m | 0.34 / 0.38 s | 3.2 / 3.5 m/s | **3.3 / 3.7 m/s** | 3.5 / 3.9 m/s |

Air drag trims 2% (a brick) to 12% (a flat 6×6 plate) `[C]`; wall rubbing trims a bit more. Neither should be relied on.

### The flap sets the level pitch

Each flap must bridge the 90 mm chute and fold flat inside its level, allowing 8 mm for the hinge `[C]`:

| Pitch | Flap length | Open slope | Drum height (`3+1` / `4+1`) |
|---:|---:|---:|---:|
| 120 mm | 112 mm | 37° | 610 / 730 mm |
| **140 mm** | **132 mm** | **47°** | **670 / 810 mm** |
| 160 mm | 152 mm | 54° | 730 / 890 mm |

V2 chose 30° ramps because pieces stalled at 25° `[F]`. All three pitches beat that. **We propose 140 mm.** V2 uses 160 mm because its bins sit tilted `[F]`; here the bottoms are flat.

### Rules for the flaps

1. **The flap stops against the wall—the servo never absorbs the impact.** A 15 g part stopping in 5 ms at level 4 exerts roughly 1 N·m `[C]`, 5× a micro-servo's torque. Transfer that blow to the outer chute wall.
2. **Two stable states.** Bottom-hinged, gravity holds the flap either closed against the frame or open against the outer wall. The servo only flips it over (~0.2 kgf·cm for 45 g `[C]`, one-tenth of an MG90S). It can rest unpowered.
3. **Closed by default.** On power loss, pieces drop straight to the bottom level.
4. **Only one open at a time.**
5. **Chute wider than the largest piece.** At 90 mm inside, an 80 mm piece cannot bridge across. (Upper-level windows may narrow to 64 mm for `30°` bins since upper levels only take ≤48 mm parts.)

V2 initially tried 9 g servos that stalled under door weight `[F]`. Here the flaps are lighter and self-balanced, yet we budget MG995s: four cost 17.49 USD (~3 USD over four MG90S), and V2 already buys that four-pack to use one.

### Bounce

| | Hard plastic (*e* = 0.6) | Soft liner (*e* = 0.3) |
|---|---:|---:|
| Vertical bounce after 0.38 m (`3+1` level 3) | 137 mm | 34 mm |
| Vertical bounce after 0.52 m (`4+1` level 4) | 187 mm | 47 mm |
| Vertical bounce after 0.56 m (`3+1` bottom) | 202 mm | 50 mm |
| Rebound speed off bin bottom (`4+1` level 4) | 1.0 m/s | 0.5 m/s |

Calculated `[C]` with assumed restitution coefficients `[E]` (no published measurements found for LEGO).

These numbers explain V2's experience: early drops landed 78% of the time, climbing to **20 out of 20** after raising walls and adding a soft flap `[F]`. V2 publishes no data for its current geometry. Therefore:

- Line the flap **and the back inner wall** of every bin with EVA foam or TPU. Pieces exit at ~2.3 m/s and cross the bin in under 0.1 s.
- Front retaining lip at least 45 mm high.
- Fixed curved baffle shield across adjacent columns to stop cross-bin bounce.
- Flexible strip curtain at the bottom exit.

### The gap

A LEGO plate is 3.2 mm thick. A 5 mm clearance with ±2 mm runout opens to 7 mm—wide enough to swallow a 1×1 plate. **You cannot close the gap; you must hide it.** Each chute window lip overlaps the bin rim like a roof shingle by 10–15 mm. Runout shifts the overlap, never creating a gap. Column dividers step back 20 mm at lip height so nothing collides.

Angular error is forgiving: 1° equals 3 mm at the rim, versus 21–42 mm clearance on 45°/60° bins (12 mm on 30° bins with a 64 mm window).

**Timing rule:** do not move the drum until the piece has landed. Move (≤3 s) + fall (≤0.38 s) + settle (0.5 s) takes ~4 s. At 4–7 PPM there are 8.6–15 s per piece `[C]`, so **the drum is not the bottleneck**.

Sources: [V2 drops and angles][sorterdoc], [servos][servos].

## 6. The bottom level for larger parts

Pieces arrive without a flap: whenever no upper flap opens, they fall straight down.

| | **Rotating multi-sector ring (baseline)** | Fixed single tray (test fallback) |
|---|---|---|
| Bottom categories (`49–80 mm`) | **8 sectors** (45°, per [doc 04](04-part-distributions-and-bin-sizing.md#the-bottom-level)) | 1 |
| Total bins (`3+1` / `4+1`) | **32 or 40** / 30 or 40 | 25 or 33 (`4+1`) |
| Working inertia (Ø600 ring) | 0.31 kg·m² (0.17 kg·m² at Ø360) | **0.09–0.12 kg·m²** |
| Diameter | Ø600 mm (or Ø360 uniform drum + foot ramp) | Ø360 mm + tray |
| Unidentified piece | Rotate first to review sector | **Drops with zero movement** |
| Power cut / fault | Falls into whichever sector is underneath | Falls into tray |

**Confirmed choice:** the owner chose a **rotating multi-sector bottom level** so larger Technic pieces (`49–80 mm`, such as 5×7 frames, bent beams, 7L/9L beams and axles) are sorted into separate bins rather than dumped together. A fixed single tray remains an easy prototyping fallback (it matches V2's zero-move discard logic `[F]`).

**Limit that does not change:** larger bins do not accept pieces longer than 80 mm automatically. V2's C-channels set that limit `[F]`. Hand-placed `> 80 mm` parts (15L beams, 7×11 frames) fit only in the two spare sectors of a Ø600 ring (see [document 04](04-part-distributions-and-bin-sizing.md#the-bottom-level)).

Sources: [`positioning.py`][positioning], [preparing LEGO][preparing].

## 7. The bins

V2 spends 2.1 kg and 55–60 h printing one layer's bins, and also offers cut cardboard (laser or knife) `[F]`. For 30 bins (`4+1`, 24 small + 6 large):

| | Printed | Folded cardboard | Commercial | **Hybrid** |
|---|---|---|---|---|
| Material | 3.9 kg · 70 USD `[E]` | ≤ 20 USD `[E]` | 65 EUR per 25 small | 0.9 kg + cardboard · ≈ 36 USD `[E]` |
| Print hours | ≈ 105 | 0 | 0 | ≈ 25 |
| Manual work | Low | 10–15 min/bin `[E]` | None | 10–15 min/bin |
| Drum fit | Perfect | Good | **Poor** | Good |
| Ergonomics | Full custom | Basic | Adequate | Full custom front |
| Durability | High | Corners wear | High | High where gripped |

With 40 bins, printed rises to 4.2 kg and ~115 h.

- **Commercial tote bins fit poorly** because they are rectangular. A 60° sector fits a 100 × 86 mm box (barely half the space). 100 × 150 mm boxes force drum radius out to 242 mm (6 columns) or 275 mm (8) instead of 180 mm `[C]`. They cost 2.60 EUR each in 25-packs.
- **Hybrid bins** pair a folded cardboard body with a ~30 g printed front: handle, retaining lip, label slot and curved mating rim. Plastic goes only where hands touch.
- **Ergonomic criteria:** pull out one-handed, sit flat on a desk, rounded front floor for scooping small pins with a finger, and a label slot.

**Recommendation:** start with cardboard, print one or two ergonomic fronts to hold in hand, then decide. Line every rear interior wall with EVA/TPU either way.

Source: [V2 bins][bins].

## 8. The feeder and loading height

V2's C1–C4 channels stay untouched and sit fixed above the chute. C4 drops pieces into a ~130 mm fixed funnel feeding the vertical drop chute `[E]`, with no rotating seal between them.

| Levels | Height to feeder plate | Loading mouth with C1 | Mouth with helical tube / cone |
|---|---:|---:|---:|
| 2 + 1 | 0.53 m | 1.03 m | ≈ 0.60 m |
| **3 + 1 *(baseline)*** | **0.67 m** | **1.17 m** | **≈ 0.74 m** |
| 4 + 1 *(modeled)* | 0.81 m | 1.31 m | ≈ 0.88 m |
| *V2, 1 layer* | *0.63 m* | *1.13 m* | — |
| *V2, 3 layers* | *0.95 m* | *1.45 m* | — |

140 mm upper pitch, 190 mm bottom level, 60 mm entrance. C1 adds 0.50 m `[C]`; the tube or cone adds ~0.07 m `[E]`.

At `3+1`, loading height is **1.17 m**—almost identical to a 1-layer V2 (1.13 m). With the cone or helical tube it drops to **~0.74 m**, comfortable for younger students. If 1.17 m still feels tall:

- Lower upper pitch to 120 mm: −60 mm (`3+1`), still giving 37° open flaps.
- Place the feeder on a standard 72–75 cm desk with the drum standing beside it on the floor—saving ~4 m of extrusion, provided both units lock rigidly together `[E]`.

## 9. The rotary tube with an internal helix

### Why it is not a trommel

Session 1 called this a "trommel," which was inaccurate. A trommel is a perforated drum that sieves. This tube has no holes: a helix runs along its inside wall and lifts pieces as it turns. We call it an **internal-helix rotary tube** (or **inverse Archimedes screw**). It replaces C1 only.

### Why it looked +45 USD over C1, and what it really costs

| Item | Session 1 | What happened | Now |
|---|---:|---|---:|
| 200 mm PVC pipe | +44.7 | Full 3 m length at 41.90 EUR for 0.5 m used, plus VAT counted in USD | +13.9: same size at 15.70 EUR |
| Rollers and drive | +12.0 | Correct | +12.0 |
| Gearmotor | +17.4 | Correct | +17.4 |
| Replaced C1 motor | −11.0 | **Only C1 item actually omitted** (rest comes from open packs) | −11.0 |
| Filament | −18.0 | One spool | −18.0 |
| **Delta vs C1 (USD)** | **+45** | | **+14** |

Across sourcing options `[C]`:

| How the pipe is sourced | Delta vs C1 |
|---|---:|
| New 3 m pipe + gearmotor | +14 USD |
| New 3 m pipe driven by C1's NEMA 17 | +8 USD |
| Offcut + gearmotor (group buy) | +12 USD |
| Offcut + C1's NEMA 17 (group buy) | +6 USD |
| Printed modular segments w/ built-in helix (1.3 kg, 35–40 h `[E]`) | +18 USD |

**Cost is no longer the deciding factor**—physics is.

### Geometry of a beam inside a tube

A beam of length *L* lying crosswise touches the wall at both ends; its midpoint stands clear by the sagitta: *s* = *R* − √(*R*² − (*L*/2)²), in mm `[C]`:

| Beam | *L* | Ø125 tube (*R* = 60) | Ø160 tube (*R* = 77) | Ø200 tube (*R* = 96) |
|---|---:|---:|---:|---:|
| 9-module, valid | 72 | 12.0 | 9.0 | 7.0 |
| V2 limit | 80 | 15.3 | 11.2 | 8.7 |
| **11-module** | **88** | 19.2 | 13.9 | **10.7** |
| **13-module** | **104** | 30.1 | 20.3 | **15.3** |
| **15-module** | **120** | Won't fit crosswise | 28.9 | **21.1** |

The hypothesis says small parts ride inside the groove while oversize parts fail to fit and slide down. With a 9 mm flight, the center sagitta of an 88 mm beam exceeds the flight—**yet the flight pushes the ends, not the middle, and both ends sit inside the groove.**

- **Crosswise, it climbs.** In a Ø200 tube with 9 mm flights, 61% of an 88 mm beam's length sits below the crest (26% for a 120 mm beam) `[C]`—plenty to drag it upward. Clearing the flight requires lifting 10.3–11.9 mm, **more than a pin (9 mm)**.
- **Lengthwise, it slides unless snagged.** Longer than the pitch, a beam rides across two crests and slides down past the friction angle (17°–22° plastic-on-plastic `[E]`; V2 stalled up to 25° `[F]`, so we pick 30°). Pitch must stay **≤ *L*/2** (44, 52, 60 mm) so neither end drops into a groove.
- **Tumbling switches orientations** between passes.

**The groove selects by a piece's second dimension, not its length.** A 15-module beam is 120 mm long yet only 8 mm wide—the same flaw Session 1 found with [sieve holes](02-design-principles-and-cost-impact.md#can-it-screen-out-large-pieces) (only 6 of 32 long SPIKE pieces rejected).

Session 1's ≥100 mm pitch made it worse: an 88 mm beam rides straight along the groove, and 104–120 mm beams fit diagonally. No single pitch fixes everything: 44 mm expels crosswise beams yet rejects valid 5×7 frames and 6-wide plates; 55 mm lets those climb while 88–104 mm beams snag tip-first.

### Case by case

Tuned geometry: Ø200, 55 mm pitch (50 mm clear), 9 mm flight, 30° `[C]` unless noted:

| Part | Size (mm) | Session 1 helix | Tuned helix | Tuned + wiper at 16 mm |
|---|---|---|---|---|
| Pins, short axles, bricks | < 72 | Climb | Climb | Climb |
| 5×7 frame (valid) | 40 × 56 | Climbs | Climbs | Climbs |
| 11, 13, 15 beams crosswise | 88–120 × 8 | **Climb** | **Climb** | Stopped |
| Same beams lengthwise | 88–120 × 8 | **Climb** | Slide; sometimes snag | Stopped (1 mm margin) |
| 7×11 frame | 56 × 88 | **Climbs** | Rejected | Rejected |
| 11×15 frame | 88 × 120 | **Climbs** | Rejected | Rejected |
| 6×12 plate | 48 × 96 | **Climbs** | **Climbs** | Borderline (16.1 mm) |
| 8×8 plate (valid) | 64 × 64 | Climbs | Wrongly rejected | Rejected |
| Tire on wheel | Ø56 × 14 | **Climbs** | **May roll up on edge** `[E]` | Stopped; rubber can jam |
| Loose tire | Various | Climbs | **Unpredictable** `[E]` | Jam risk |

**Rubber behaves backwards.** Search-snippet friction coefficients of 0.6–1.16 correspond to 31°–49° `[C]`: at 30° a tire does not slide—it climbs. V2 warns rubber grips and stalls the machine `[F]`. Remove it by hand regardless of loader.

**Retries defeat probabilistic rejection.** Anything rejected falls back to the hopper and tries again. A 5% climb chance per pass becomes **64% after 20 tries and 92% after 50** `[C]`.

### Possible improvements

- **Flexible wiper** near the exit exploits sagitta: on Ø200, a 72 mm beam clears 15.0 mm while an 88 mm beam needs 16.9 mm (1.9 mm window; 3.6 mm on **Ø125**, which discriminates better `[C]`). *Trade-off:* it also stops valid tall parts such as a 3-module connector (24 mm).
- **Low rounded flights** (~9 mm high, ≥6 mm crest width so they cannot enter 4.8 mm beam holes).
- **Unexpected bonus:** 9 mm flights carry ~3 cm³ per turn—about one piece `[C]` `[E]`. At 5–7 rpm it may self-meter, easing Session 1's biggest worry.

### Alternative candidate: tilted open spiral cone

A second bulk-loader concept proposed by the owner replaces the closed cylinder with an **open cone tilted ~30–40° carrying internal spiral ribs** (mini concrete-mixer geometry):

- **Advantages:** far easier to pour parts into and empty by hand than shaking out a closed tube; easier to 3D print in modular radial wedges on 220 mm beds; adjustable tilt angle.
- **Physics caveat:** a **vertical-axis** rigid rotating cone will **not** lift parts up against gravity without vibration—gravity pulls pieces down the slope and centrifugal force at low speed is negligible. Tilting the axis ~30–40° is required so rising ribs scoop parts from the lower pocket and drop them at the top lip.
- **Test status:** untested, same sagitta limitation on long 1D beams as the tube. Worth bench-prototyping alongside T1–T6 before locking C1's replacement.

### Verdict and tests

The rejection hypothesis is **true for frames, wide plates and bulky bodies, false for beams and dangerous for rubber**. Both the helical tube and the tilted open spiral cone stay worth prototyping for the ~43 cm lower loading height, but **neither replaces an 80 mm pre-sort gauge**.

Test rig: adjustable plywood cradle, Ø200 and Ø125 pipes (plus optional printed spiral cone), interchangeable printed helices, and a stepper motor (40–60 USD `[E]`).

| # | Test | Method | Pass threshold |
|---:|---|---|---|
| T1 | Long beams | 10×88, 10×104, 10×120 mm mixed with 200 valid parts; 30 min per helix (100/15, 55/9, 44/9) | Zero beams climb |
| T2 | T1 + wiper | Rigid and brush wiper at 16 mm (Ø200) and 21 mm (Ø125) | Zero climbs, zero jams |
| T3 | Valid parts | 200 parts ≤72 mm incl. 5×7 frames and 8×8 plates | 95% climb in < 3 min |
| T4 | Rubber | Ø56/Ø88 wheels w/ tires + loose tires | Zero jams in 30 min; log climbs |
| T5 | Metering | Count pieces/turn at 3–8 rpm and 25°/30°/35° | 0–2 per turn, 90% of turns |
| T6 | Noise | At 1 m, lined and unlined | ≤ 60 dB(A) |

**Decision rule.** If T1 fails and T2 passes, keep the wiper. If T2 fails too, treat the tube/cone strictly as a low-height loader and pre-sort beams by hand. If T3 or T5 fails, revert to C1.

Sources: [V2 angles][sorterdoc], [problematic parts][preparing], [rubber friction](https://us.misumi-ec.com/blog/coefficient-of-friction/).

## 10. Manufacturing processes

**Same as V2, nothing harder.** Commercial pipe enters only if the helical tube passes its tests.

| Process | V2 | Inverted drum | Rule |
|---|---|---|---|
| 2020 extrusion | 45 cuts, 10.9 m (1 layer) `[C]` | ~20 cuts, 6–10 m `[E]` | 90° straight cuts only, ordered pre-cut |
| 3D printing (FDM) | 263 parts, 10.6 kg, 351 h (no bins); 256 mm bed `[C]` `[F]` | ~4.4–4.6 kg, ~130–145 h (3.7 feeder + ~0.9 new) `[C]` `[E]` | Only parts that guide, spin or locate |
| Sheet goods | Top plate ~672 × 770 mm `[F]` | 9 mm feeder plate; 3 mm discs & chute | Straight cuts only (an octagon is a cornerless square) |
| Cardboard | Laser or knife bins `[F]` | Same | Laser optional |
| Laser / CNC | Optional: cable cage, plate, bins `[F]` | Optional | **Never mandatory** |
| Commercial pipe | No | Ø125 or Ø200 PVC if T1–T6 pass | One straight cut |
| Fasteners | 18 sizes, 115 inserts `[C]` | M3 (3 lengths), M5 (1 length) + nuts | No heat-set inserts or soldering iron for mechanics |
| Lathe, welding, molds | No | No | — |

**What fits on each print bed `[C]`:**

| Bed | New parts | V2 feeder |
|---|---|---|
| 180 mm | All, w/ 8 columns & cardboard bottom bins | **No**: stator, rotors & gears don't fit |
| 220 mm | All except printed large bottom bins | All except 4 stators (Ø240) & motor bracket (redesignable) |
| 256 mm | All except 6-column printed large bins | All |

Keeping V2's C-channels inherits the 240 mm stator constraint: 220 mm bed owners must outsource those 4 parts.

Sources: [printing parts][printing], [why parts are designed that way][printed].

## 11. Electronics: an open decision

**No board is selected yet.** Mechanics stay board-agnostic: reserve a 200 × 120 mm bay and terminate every harness with a connector.

| Requirement | Count |
|---|---|
| Stepper motors | **5**: C1, C2, C3, C4 and drum (4 if bulk loader uses DC) |
| Fixed servos | **3** on `3+1` (4 if scaled to `4+1`) |
| 24 V LED rings | 3 (~27 W total) |
| Inputs | 1 homing sensor + 1 spare |
| Nice to have | Stall detection (StallGuard) |

| Family | Axes | Onboard servos | Power outputs | Stall detection | Board | w/ drivers | Notes |
|---|---:|---|---|---|---:|---:|---|
| **SKR Pico** (RP2040) | 4 | 1 | Bed, heater, fans | Yes (shared w/ endstops) | 35 EUR | Incl. 4 | One axis short for C1–C4 + drum |
| **Two SKR Picos** | 8 | 2 | 2× | Same | 71 EUR | Incl. 8 | Early V2 used this; firmware profile exists `[F]` |
| **MKS TinyBee** (ESP32) | 5 | 1 | 3 heaters, 2 fans | No (STEP/DIR only) | 17.50 EUR | 52 EUR | Built-in WiFi; used in Economy benchmark |
| **BTT Manta M5P** (STM32G0) | 5 | 1 | 3 heaters, 3 PWM fans | Yes (jumpers) | 71 EUR | 106 EUR | Built to host a small SBC module |
| **BTT SKR 3** (STM32H7) | 5 | 1 | 3 heaters, 3 PWM fans | With TMC drivers | ≈ 76 EUR | ≈ 111 EUR | No longer sold at [3DJake](https://www.3djake.com/bigtreetech/skr-3) `[F]` |
| **BTT Octopus V1.1** (STM32F4) | 8 | 1 | Bed, 4 heaters, 6 PWM fans | Yes | 67 EUR | 101 EUR | Three spare axes; physically largest |
| **Arduino Mega + RAMPS 1.4** | 5 | Several | 3 | Not w/ kit drivers | — | ≈ 30 EUR | Built for 12 V; needs mods for 24 V |
| **V2 custom board** (RP2040) | 5 | 16 onboard | 2 LED outputs | Yes, all 5 axes | Unlisted | — | Current default in V2 firmware |
| **MCU + discrete modules** | Any | Any | MOSFET boards | Optional | — | ≈ 50 USD `[E]` | Most educational; highest wiring error risk |

"w/ drivers" adds five TMC2209s at 6.99 EUR each. Across every non-V2 option, a **PCA9685** 16-channel module (the same chip V2 uses `[F]`) handles the servos for ~9 USD (~3–4 EUR direct).

Specs read from product pages or repos `[F]`; prices marked "≈" and TinyBee came from search snippets, excluding shipping.

**How to decide later:** (1) finalize axis count (C1 vs DC loader); (2) match who writes/maintains the firmware (V2's firmware targets RP2040); (3) decide if StallGuard is mandatory; (4) compare price last (~60 EUR gap across drivers—small relative to the build).

**Solenoids** are ruled out for now: V2 considered them without building them, as they need return springs and cost more `[F]`.

Sources: [SKR Pico](https://www.3djake.com/bigtreetech/skr-pico), [Manta M5P](https://www.3djake.com/bigtreetech/manta-m5p), [Octopus](https://www.3djake.com/bigtreetech/octopus), [SKR 3](https://github.com/bigtreetech/SKR-3), [MKS TinyBee](https://github.com/makerbase-mks/MKS-TinyBee), [RAMPS 1.4](https://reprap.org/wiki/RAMPS_1.4), [V2 board][pico], [V2 servos][servos].

## 12. What it costs and why

### Why Session 1 gave 601 USD

Breaking down tier A item by item `[C]` (wire/fastener split `[E]`):

| Inside Session 1's 601 USD tier A | USD |
|---|---:|
| Parts actually mounted on the machine | 422 |
| Full plywood sheet (one-third used) | 43 |
| Leftover wire, LEDs and connectors | 39 |
| 3 m PVC pipe (0.5 m used) | 37 |
| Leftover fasteners | 34 |
| Leftover bearings, fans and filament | 25 |
| **Total** | **601** |

**30% sat in a leftovers box.** Tier B added 131 USD (89 USD for the 4K camera). Prudent budget added 130 USD in contingency and shipping. Session 1 also converted plywood and pipe into USD **with VAT included** (+19 USD error in A and B).

Still, a sorter needs five motors with drivers, a certified PSU, three cameras, a frame and ~4–5 kg of plastic. The 43 USD certified external PSU is intentionally not cheap: it keeps mains voltage away from students.

### Two benchmark configurations (`4+1`, whole-pack catalog basis)

| | **Economy (`4+1`)** | **Ergonomic (`4+1`)** |
|---|---|---|
| Bins | 30: 6 cols × (4+1), cardboard | 40: 8 cols × (4+1), printed |
| Feeder | V2 C1–C4 | Helical tube + C2–C4 |
| Cameras | 3 × OV9732 | 3 × OV9732 + 1 × IMX415 4K |
| Board | 5-axis, entry tier | 5-axis, mid tier |
| Filament `[C]` `[E]` | 4.6 kg · ~145 h | 8.1 kg · ~245 h |

*(Moving from `4+1` Economy to the confirmed **`3+1` baseline with NEMA 23** adds ~+15 USD for the NEMA 23 and removes one level of extrusion/cardboard/filament ≈ −15 to −25 USD, keeping the whole-pack catalog benchmark virtually flat at **≈ 640–650 USD**.)*

### Two buying styles (whole-pack benchmark)

- **(a) All new, whole packs** — same basis as V2's 1,400–1,700 USD claim.
- **(b) Reuse + group buy** — 3 teams split packs; existing USB hub, wire, sheet/pipe offcuts and cardboard; generic filament counted only for kilograms used. Motors, drivers, cameras, PSU, extrusion and servos are still paid.

| Category | Economy (a) USD | EUR | Economy (b) USD | EUR | Ergonomic (a) USD | EUR | Ergonomic (b) USD | EUR |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Motors & servos | 72 | 47 | 72 | 42 | 61 | 47 | 61 | 37 |
| Board, drivers & fan | 60 | 73 | 54 | 73 | 90 | 119 | 84 | 119 |
| USB hub & cables | 21 | 24 | 0 | 0 | 21 | 24 | 0 | 0 |
| Cameras | 30 | 32 | 30 | 32 | 119 | 121 | 119 | 121 |
| 24 V PSU & buck | 64 | 78 | 57 | 66 | 64 | 78 | 57 | 66 |
| Bearings & Lazy Susan | 41 | 52 | 31 | 43 | 41 | 63 | 33 | 50 |
| Fasteners | 55 | 48 | 34 | 33 | 55 | 48 | 34 | 33 |
| Extrusion, boards & guard | 117 | 132 | 71 | 81 | 117 | 132 | 71 | 81 |
| Drum, chute & belt | 30 | 34 | 16 | 18 | 30 | 34 | 16 | 18 |
| Wiring & LEDs | 47 | 61 | 22 | 25 | 72 | 102 | 37 | 42 |
| Helical tube | — | — | — | — | 43 | 49 | 29 | 33 |
| Cardboard bins | 20 | 23 | 0 | 0 | — | — | — | — |
| Filament | 90 | 102 | 49 | 56 | 162 | 184 | 86 | 97 |
| **Total** | **647** | **705** | **437** | **468** | **876** | **999** | **629** | **697** |
| w/ 15% contingency + 40 shipping | 784 | 856 | 543 | 584 | 1,047 | 1,195 | 763 | 847 |

12%–18% of (a) totals are `[E]`; the rest are catalog or shop prices. Excludes printer and tools; shipping across 6–7 vendors can exceed 40 USD.

### Cost per bin

| Configuration | Bins | (a) USD | EUR | **USD/bin** | EUR/bin | (b) USD | EUR | **USD/bin** | EUR/bin |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V2, 1 layer | 12 or 18 | 1,568 | 1,728 | **131 or 87** | 144 or 96 | 983 | 1,051 | **82 or 55** | 88 or 58 |
| V2, 3 layers | 36 or 54 | 1,915 | 2,125 | **53 or 35** | 59 or 39 | 1,272 | 1,373 | **35 or 24** | 38 or 25 |
| Session 1, tier A | 12 | 601 | 647 | **50** | 54 | 345 | 378 | **29** | 31 |
| **Economy (`4+1`, catalog)** | 30 | 647 | 705 | **21.6** | 23.5 | 437 | 468 | **14.6** | 15.6 |
| **Ergonomic, 8 cols (`4+1`)** | 40 | 876 | 999 | **21.9** | 25.0 | 629 | 697 | **15.7** | 17.4 |
| Ergonomic, 6 cols (`4+1`) | 30 | 858 | 979 | 28.6 | 32.6 | 626 | 694 | 20.9 | 23.1 |

- V2 includes printed bins here (omitted in Session 1) and drops the Orange Pi in column (b) for parity (V2 documents generic Linux install `[F]`).
- Session 1 cut machine cost, not cost per bin (50 USD vs 35 USD on 54-bin V2). Without the 19 USD VAT slip, tier A would be 582 USD (48.5 USD/bin).

### Where each dollar goes (whole-pack benchmark)

```mermaid
pie showData
    title Economy (4+1), all new whole packs: 647 USD
    "Feeder C1–C4" : 203
    "Electronics, PSU & wiring" : 169
    "Frame & safety guard" : 145
    "Drum, chute & bins" : 130
```

**The new inverted mechanism is the cheapest part: 130 USD for 30 bins.** Nearly one-third sits in the untouched feeder. No single line item dominates.

<details>
<summary>Economy (4+1) line-by-line BOM, whole packs</summary>

| Item | Used | Bought | USD | EUR | Tag |
|---|---:|---|---:|---:|---|
| NEMA 17 stepper | 5 | Singles; EU packs of 3 | 54.95 | 28.70 | `[C]` |
| MG995 servo | 4 | 4-pack | 17.49 | 17.99 | `[C]` |
| 5-axis board, entry tier | 1 | 1 | 15.44 | 17.50 | `[F]` |
| TMC2209 driver | 5 | 5-pack | 26.99 | 34.95 | `[C]` |
| PCA9685 module | 1 | 1 | 8.89 | 10.07 | `[F]` |
| 24 V fan | 1 | 5-pack | 8.99 | 9.98 | `[C]` |
| USB hub & cables | 1 | 1 | 21.00 | 23.80 | `[E]` |
| OV9732 camera | 3 | 3-pack | 29.99 | 32.00 | `[C]` |
| Mean Well GST120A24 24 V 120 W PSU | 1 | 1 | 42.90 | 48.61 | `[F]` |
| Mains lead | 1 | 1 | 6.94 | 11.90 | `[C]` |
| Power connector | 1 | 1 | 5.00 | 5.67 | `[E]` |
| 24→5 V buck converter | 1 | 1 | 8.99 | 11.79 | `[C]` |
| 6806 bearing | 6 | 10-pack | 16.19 | 16.78 | `[C]` |
| 608 bearing | 4 | 20-pack; EU 10-pack | 6.99 | 10.30 | `[C]` |
| 200 mm Lazy Susan | 1 | 1 | 17.99 | 25.38 | `[C]` |
| M3 screws (3 lengths) | 98 | 3 boxes | 19.47 | 16.52 | `[C]` |
| M3 nuts | 40 | 100 | 8.14 | 4.19 | `[C]` |
| M5×12 screws | 60 | 2×50; EU 100 | 17.58 | 11.99 | `[C]` |
| M5 T-nuts | 60 | 100; EU 120 | 9.99 | 14.99 | `[C]` |
| 2020 extrusion, cut | 9 m | 9 m @ 4.92 EUR/m | 39.11 | 44.28 | `[F]` |
| 2020 corner brackets | 20 | 20-pack | 12.00 | 13.60 | `[E]` |
| 9 mm plywood | ¼ sheet | 122 × 244 cm sheet | 31.77 | 36.00 | `[F]` |
| 3 mm MDF | 0.4 sheet | 122 × 244 cm sheet | 7.67 | 8.69 | `[F]` |
| Clear safety guard | 1 | 1 | 20.00 | 22.66 | `[E]` |
| Feet | 1 set | 1 | 6.00 | 6.80 | `[E]` |
| Drum core | 1 | 1 | 8.00 | 9.07 | `[E]` |
| Foam liner & flap axles | 1 | 1 | 7.00 | 7.93 | `[E]` |
| 20T GT2 pulley | 1 | 5-pack | 10.00 | 11.33 | `[E]` |
| Closed GT2 belt (~560 mm) | 1 | 1 | 5.20 | 5.89 | `[F]` |
| 24 V LED strip | 3 rings | Roll | 9.99 | 19.63 | `[C]` |
| Strip connectors | 3 | 3 | 4.77 | 5.97 | `[C]` |
| Limit switch | 1 | 6-pack | 7.99 | 9.99 | `[C]` |
| 6-color hookup wire | 1 set | 1 | 15.79 | 15.85 | `[C]` |
| Misc connectors | 1 | 1 | 8.00 | 9.07 | `[E]` |
| Cardboard & glue | 30 bins | 1 | 20.00 | 22.66 | `[E]` |
| Filament | 4.6 kg | 5 spools @ 18 USD | 90.00 | 101.99 | `[C]` `[E]` |
| **Total** | | | **647** | **705** | |

</details>

### Amazon markup and realistic EU/global sourcing

Auditing the **226 non-Basically vendor links** in V2's [`catalog.generated.json`][catalog] `[F]` `[C]` explains why whole-pack catalog totals look so steep:

- **150 links (66.4%) point to Amazon** (73 `amazon.com`, 68 `amazon.de`, 7 `amzn.to`, 1 `amazon.fr`, 1 `amazon.com.au`).
- Only **7** go to AliExpress (4 `.com`, 2 `.us`, 1 `fr.`), **4** to StepperOnline, **5** to LCSC and **4** to TME.

Swapping Amazon markups for direct global/EU suppliers drops an **all-new `3+1` build with NEMA 23 and a certified Mean Well 24 V 120 W PSU** far below the catalog benchmark (`[E]`, VAT included, excluding shipping/printer/tools):

| Category | Direct supplier example | Estimate (EUR) `[E]` |
|---|---|---:|
| Motors (4× NEMA 17 + 1× NEMA 23, 1.8–2.0 A) | StepperOnline | ~68 |
| 5-axis board + 5× TMC2209 + PCA9685 + 3–4 servos + 24 V LEDs + wiring | Official AliExpress / LCSC | ~45–60 |
| Certified Mean Well GST120A24 (24 V, 120 W) + 24→5 V buck + mains lead | TME / Reichelt | ~38 |
| 3× OV9732 USB cameras | AliExpress | ~25 |
| 6–7 m 2020 extrusion + brackets + cut plywood/MDF + clear guard | Motedis + Obramat / hardware store | ~55–65 |
| Bearings + Lazy Susan + M3/M5 fasteners + GT2 + EVA liner + cardboard | 123rodamiento / hardware / AliExpress | ~35–45 |
| Generic bulk PLA (~4 kg Sunlu/Jayo/Elegoo @ ~11 EUR/kg) | Direct / bulk promo | ~45 |
| **Realistic all-new smart EU/global total** | | **~310–350 EUR** |

- **Regional parity:** because motors, boards, cameras, drivers and filament sell through global channels, total cost across EU countries and the US stays within roughly **±10–20%** (differences come mostly from local 2020 extrusion, sheet goods and VAT/sales tax).
- **Optimistic stretch scenario (`~240–280 EUR` `[E]`):** achievable *only* if reusing existing filament/offcuts and splitting bulk orders across 2–3 teams. Treat that strictly as a **stretch target, not a baseline promise**.
- **Do not cut PSU safety:** keep a certified external Mean Well unit rather than unbranded open-frame supplies.

### What else moves the bill

- Adding the **helical tube** instead of C1 adds ~+14 USD on the catalog benchmark (+6 to +18 USD depending on pipe source).
- Moving from an entry 5-axis board to a mid-tier board (Manta M5P) adds ~30 USD (~25–30 EUR).
- Upgrading to the **4K IMX415 camera** adds 89 USD (~60–85 EUR direct), pending test P5.
- Without an existing laptop, add ~245 USD for an Orange Pi 5 and accessories (or use a spare PC).

### Where prices came from

`[C]` lines come from [V2's catalog][catalog]. Non-catalog references:

| Item | Price | How read |
|---|---|---|
| 2020 extrusion, slot 6 | 4.07 EUR/m ex-VAT, [Motedis](https://www.motedis.es/en/Profile-20x20-B-type-slot-6) | On page |
| 560 mm GT2 belt | 5.20 USD, [Phidgets](https://www.phidgets.com/?prodid=822) | On page |
| Manta M5P | 45.50 USD, [TinyMachines](https://www.tinymachines3d.com/products/bigtreetech-manta-m5p); 70.57 EUR, [3DJake](https://www.3djake.com/bigtreetech/manta-m5p) | Snippet / on page |
| MKS TinyBee | 17.50 EUR, [TinyTronics](https://www.tinytronics.nl/en/development-boards/microcontroller-boards/with-wi-fi/makerbase-tinybee-3d-printer-motherboard-esp32) | Snippet |
| PCA9685 | 8.89 USD, [Walmart](https://www.walmart.com/ip/17526473022); 14.95 USD, [Adafruit](https://www.adafruit.com/product/815) | Snippet |
| 200 mm × 3 m PVC pipe | 15.70 EUR, [Obramat](https://www.obramat.es/productos/tubo-200mm-3m-pvc-25073181.html) | Snippet |
| 9 mm plywood & 3 mm MDF | 36 EUR & 8.69 EUR, Obramat ([1](https://www.obramat.es/productos/tablero-contrachapado-de-pino-fenolico-244x122x0-9cm-25150650.html), [2](https://www.obramat.es/productos/tablero-mdf-244x122x0-3cm-10001481.html)) | Snippet |
| 100×75×150 mm tote bins | 65.09 EUR per 25, [RS](https://es.rs-online.com/web/p/gavetas/6173176) | Snippet |
| 300 mm Lazy Susan | 19.99 USD, [VXB](https://smallbearings.com/products/300mm-lazy-susan-aluminum-hardware) | Snippet |
| 4× MG90S micro-servos | ≈ 14 USD, [eBay](https://ebay.com/itm/144065065892) | Snippet |
| Arduino Mega + RAMPS 1.4 + 5 drivers | 30.36 EUR, [eBay](https://www.ebay.de/itm/162198352704) | Snippet |
| SKR 3 | 66.68 USD sale, [BIQU](https://biqu.equipment/products/bigtreetech-btt-skr-3-control-board-for-3d-printer) | Snippet |
| Generic PLA filament | 11.99 EUR/kg, [Geizhals](https://geizhals.de/sunlu-pla-a3682828.html) | Snippet |
| PSU & gearmotor | Same as [Session 1](02-design-principles-and-cost-impact.md#new-prices-used) | Snippet |

"Snippet" means search-result data only; confirm live prices before ordering.

## 13. Who it is for

| Audience | Fit? | Notes |
|---|---|---|
| FLL teams | Yes | 2026–2027 is the final season in its current format `[F]` |
| **LEGO League** | Yes | Announced by LEGO Education, starting August 2027 (ages 5–16). Computer Science & AI kits required from 2028–2029, **any LEGO elements allowed in builds** `[F]` |
| WRO (LEGO teams) | Yes | Since 2025, international RoboMission allows robots from any material `[F]` |
| School clubs & hobbyists | Yes | With child-safe height and interlocked guard |
| **Commercial BrickLink shops** | **Out of scope** | V2's license forbids earning money with V2-derived designs or software without a commercial license from Basically Technologies LLC (`contact@basically.website`). Even ignoring licensing, 4–7 PPM takes 24–42 h for 10,000 pieces `[C]`, enough only for coarse first-pass sorting. See [`ATTRIBUTION.md`](../../ATTRIBUTION.md) |

**Real team data.** Two seasons of real competition attachment designs sit locally in gitignored `/private/` and **are never published**. Anonymized k-aggregate statistics (`≥ 3 designs AND ≥ 5 pieces`) are now published in [document 04](04-part-distributions-and-bin-sizing.md).

Sources: [LEGO League](https://education.lego.com/en-us/lego-league/program-update/), [WRO RoboMission 2026 rules](https://wro-association.org/wp-content/uploads/WRO-2026-RoboMission-General-Rules.pdf), [V2 `CONTRIBUTING.md`][contributing].

## 14. Parked for the software phase

We start from `sorter-v2` and do not let software dictate early mechanics. Items to remember:

- Continuous 360° shortest-path rotation with no 350° stop.
- Move drum and open flap simultaneously; drop only after both finish.
- Wait for fall time *t* = √(2*h*/*g*), up to 0.34 s (`3+1`) / 0.38 s (`4+1`), plus settling.
- Discards: rotate to a review sector (on a rotating bottom ring) or drop directly (on a fixed tray fallback).
- Acceleration ramp scaled to estimated drum load.
- Re-home opportunistically on every full turn.
- Map the flexible 24-slot modular grid (`30°`/`45°`/`60°`/`90°` bins per level) in software config, grouping frequent categories on adjacent columns, with a "bring bin to front" button.
- Firmware adaptation if the chosen board is not RP2040, and feeder adaptation if the cone or helical tube replaces C1.

## 15. Mechanical tests

Thresholds are proposed `[E]`. These replace [P4, P10 and P11 from Session 1](02-design-principles-and-cost-impact.md#9-tests-before-cad); T1–T6 replace P2 and P3. P1 is unnecessary if keeping three separation drops. P8 and P9 wait for board selection.

| # | Question | Minimal setup | Pass threshold |
|---:|---|---|---|
| **D1** | Do pieces enter and stay in? | 0.7 m cardboard chute, 1 flap, 1 bin at each height (incl. 64 mm window + 30° bin check) | 196 of 200 inside their bin per level |
| **D2** | How much does EVA lining help? | D1 with and without EVA, filmed at 240 fps | Zero bounce-outs |
| **D3** | Does anything slip through the gap? | Overlapping lip + 100 1×1 plates, tiles and pins | Zero pass-throughs |
| D4 | Does the NEMA 23 hold torque and settle? | Weighted drum at 5, 10, 16 and 24 kg | 1,000 turns, zero missed steps; settled in ≤ 0.5 s |
| D5 | Does imbalance behave? | 2.7 kg in a single column | ≤ 2 mm wobble at chute lip |
| D6 | Is the frame stiff? | 10 N sideways on chute with 6 kg on top | ≤ 1 mm deflection |
| D7 | Micro-servo vs MG995? | 10,000 cycles each | Zero stalls |
| D8 | Which bin style wins? | Cardboard, hybrid and printed handled by students | Team preference |

**D1 through D3 can be run tomorrow with cardboard, tape and a phone.** They are the quickest kill-tests for the concept.

## 16. Corrections to Session 1

| Session 1 stated | Now |
|---|---|
| Avoiding moving-on-moving requires a single layer | Rotate the bins instead of the chute |
| Called the loader a "trommel" | It does not sieve: internal-helix rotary tube (inverse Archimedes screw) |
| Tube costs +45 USD over C1 | +6 to +18 USD depending on pipe source |
| Helix pitch must be ≥100 mm | That carries 88–120 mm beams up; rejecting them needs 44–55 mm (still fails crosswise) |
| USD column excludes tax | Plywood and pipe included VAT (+19 USD in tiers A and B) |
| Compared totals only | Per-bin cost flips the comparison: tier A is 50 USD vs 35 USD on 54-bin V2 |
| Reject tray is lost and needs a patch | A fixed bottom tray restores it (though the rotating multi-sector ring is now baseline) |
| Lock in SKR Pico | Control board stays open |

Document 02 is kept as originally published (with Session 2 callout notes).

## 17. Limits of the analysis

- **No prototype yet.** Restitution, friction, bulk density and bin masses are estimates.
- Dimensions originate from an undimensioned sketch and will shift in CAD.
- The beam-in-tube analysis is static; it does not simulate 200 tumbling parts (that is why T1 exists).
- Frame joint stiffness—often dominant over extrusion stiffness—has not been modeled.
- Several vendor prices come from search snippets rather than live checkout pages.

Decisions arising from this document are recorded in [ADR 0002](../adr/0002-inverted-drum-architecture.md).

[sorterdoc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/sorter.md
[floating]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/concepts/floating-chute-stack.md
[getting]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/getting-started.md
[motorsdoc]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/motors.md
[servos]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/servos.md
[lazy]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/parts/lazy-susan.md
[positioning]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/subsystems/distribution/positioning.py
[preparing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/sorter/preparing-lego.md
[bins]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/assembly/install-bins.md
[printing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/printing.md
[printed]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/printed-parts.md
[pico]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/pico.md
[catalog]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/parts-calculator/src/lib/data/catalog.generated.json
[contributing]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/CONTRIBUTING.md
