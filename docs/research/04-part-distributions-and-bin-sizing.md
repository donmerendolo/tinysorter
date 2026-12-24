# 04 · Real part distributions and bin sizing

Date: 2026-12-24. Answers two questions with data: whether V2's feeder, which accepts pieces up to 80 mm, leaves anything important out, and how to allocate the drum's bins. Built on the [Sorter V2 audit](01-sorter-v2-audit.md), the [seven-principle analysis](02-design-principles-and-cost-impact.md) and the [inverted drum analysis](03-inverted-drum-architecture-and-cost.md). Where it contradicts them, what is stated here applies: the changes are listed in [section 7](#7-what-changes-in-the-earlier-documents).

**Evidence tags**

- `[F]`: read directly in a file or on a page.
- `[C]`: calculated by us from that data.
- `[E]`: engineering estimate. Assumptions are stated. **All volumes and masses in this document are `[E]`.**

**What we publish from the private designs.** Our own dataset is an *"Aggregated private sample: 13 competitive LEGO robotics attachment designs from 2 seasons"*. An attachment is the modular tool a robot mounts to solve a challenge task. We publish only sums across all 13 designs together—never names, images, positions or per-design part lists. A part type is shown separately only if it appears in at least three designs and totals at least five pieces; the rest are grouped together.

## 1. Result

We suspected that the pieces V2's feeder cannot move are few and unrepresentative of the whole set. **That is true by piece count and false by volume.** Out of every 100 pieces in the private sample, 93 pass, 4 are too long and the rest are made of a material V2 rejects `[C]`. However, those 4 long pieces take up 22% of the volume `[E]`.

| Cohort | Pieces | Pass | > 80 mm: pieces | > 80 mm: part refs | > 80 mm: volume | Unsuitable material: pieces | Unsuitable material: part refs | Unsuitable material: volume |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Private sample** | 7,200 | **93.3%** | **4.2%** | 7.3% | 22% | 2.5% | 7.3% | 0.8% |
| SPIKE Prime | 1,131 | **90.4%** | **6.1%** | 10.6% | 33% | 3.5% | 12.1% | 21% |
| FLL Challenge | 7,508 | **95.0%** | **4.7%** | 6.1% | 32% | 0.3% | 1.7% | 0.9% |
| Technic | 54,605 | **94.6%** | **2.9%** | 7.0% | 20% | 2.4% | 12.3% | 18% |
| System | 223,438 | **97.6%** | **1.1%** | 3.5% | 15% | 0.9% | 3.0% | 2.1% |

"Pass" means pieces of 80 mm or less made of a suitable material. Unsuitable material includes rubber, flexible tubing, cloth, string, chain and electronics. Piece and part-reference columns are `[C]`; volume columns are `[E]`.

**We recommend leaving V2's C-channels untouched.** There are three reasons:

1. **What does not pass is quick to pull out by hand.** It is one piece in 15 `[C]`. Of the long pieces, 93% are straight 11-, 13- and 15-module beams `[C]`, which are easy to spot at a glance.
2. **This is not a quirk of our sample.** Across the four public cohorts, between 90% and 98% of pieces pass `[C]`.
3. **Raising the limit costs a lot and recovers little.** Allowing 120 mm would recover 4 pieces in 100 `[C]`. In return, the stator would grow from 240 to about 360 mm `[E]`, whereas V2 is designed for 256 mm beds `[F]`.

You do need space for the long pieces: about 4.5 L per 13 attachments if thrown in loosely `[E]`.

| Question | Short answer | Detail |
|---|---|---|
| Which bin fills up first? | 3×5 L-beams. They are 4% of pieces and 12% of volume | [Section 4](#4-concentration-how-many-bins-are-needed) |
| Which color can trouble the camera? | Light Bluish Gray more than black: it is 20% of pieces and nearly the same color as V2's channels | [Section 5](#5-colors-and-camera) |
| How many categories are worth separating? | On 4 upper levels: 24 in robotics and 32 in a high-variety collection; 6 more at the bottom. That gives 94% and 90% of passing pieces their own bin | [Section 6](#6-which-bins-to-put-on-the-24-slot-grid) |
| With which bins? | Robotics (4 upper levels analyzed below): two levels of 12 × 30° and two of 8 × 45°. High-variety benchmark: three of 30° and one of 45°. Bottom: 8 × 45° in both | [Section 6](#6-which-bins-to-put-on-the-24-slot-grid) |
| How much does the rotating mass weigh? | About 10 kg with 13 attachments and 16 kg with every bin full on 4+1, not 22 kg | [Section 6](#mass-inertia-and-motor) |
| Which motor? | A NEMA 17 suffices for four levels. A NEMA 23 buys scaling headroom and delivers it: plenty of torque even with eight full levels | [Section 6](#mass-inertia-and-motor) |

> **3+1 baseline note.** The bin-overflow tables in [section 6](#6-which-bins-to-put-on-the-24-slot-grid) were computed for 4 upper levels + 1 bottom level (`4+1`). Afterward, the project owner downsized the `tinysorter` baseline to **3 upper levels + 1 rotating bottom level (`3+1`)** in [ADR 0002](../adr/0002-inverted-drum-architecture.md) so the machine is not oversized to ingest all 13 attachments in a single unattended dump. Emptying a single full bin mid-run is trivial at 4–7 pieces per minute.

Nothing here has been tested on a machine. These are counts, geometry and estimates.

## 2. How it was measured

### The private sample

A Studio file is a ZIP archive holding the model in LDraw format `[F]`. We start from the main model and expand each submodel as many times as it appears. If a part has no color of its own (LDraw color 16), it inherits the color of the enclosing submodel.

| Check | Result `[C]` |
|---|---|
| Designs read | 13 of 13: 10 with submodels (167 total) and 3 already flat |
| Pieces declared by Studio (`NumOfBricks`) | 7,200 |
| Pieces obtained after expansion | 7,216 (+0.22%) |
| Source of the difference | 8 universal joints: Studio stores three sub-pieces and counts one part |
| Difference after merging them | 0 in total and 0 in every design |
| Pieces matched in Rebrickable | 7,199 of 7,200 (99.99%) |
| Part references matched | 149 of 150 (99.3%) |
| Duplicate designs | None: no two share more than 80% of their parts |

The single unmatched piece is rubber, so the feeder would reject it anyway.

### The public data

Rebrickable publishes its catalog as [CSV downloads][rbdl]. We used the copies from 22 and 23 December 2026: 65,289 parts, 28,989 sets, 48,448 inventories and 1,578,870 inventory lines `[C]`.

- **They do not include MOCs** (fan-built designs). No set or inventory carries the `MOC-` prefix `[C]`. They cannot be requested programmatically either: the API [dropped them in 2020][rbapi] because other sites copied the data `[F]`. Only individual web pages remain.
- **They carry no dimensions or weights.** `parts.csv` gives part number, name, category and material `[F]`. The measurements are ours.
- **One part reference equals one shape.** Equivalent molds and printed variants of the same part are grouped using `part_relationships.csv` `[C]`.

We compare the private sample against four cohorts of official sets. Piece and part-reference counts are `[C]`:

| Cohort | Contents | Sets | Pieces | Part refs | Volume | Mass |
|---|---|---:|---:|---:|---:|---:|
| **Private sample** | Attachments from 2 seasons | 13 designs | 7,200 | 150 | 20.5 L | 5.2 kg |
| SPIKE Prime | 45678 and its 45681 expansion | 2 | 1,131 | 141 | 8.0 L | 1.7 kg |
| FLL Challenge | Mission models from 2023 to 2026: 45823, 45826, 45829 and 45832 | 4 | 7,508 | 643 | 29.8 L | 7.0 kg |
| Technic | All 2022–2026 sets with 100 to 1,500 pieces | 80 | 54,605 | 775 | 187 L | 42.2 kg |
| System | City, Creator, Classic and Friends from 2022 to 2026, 50+ pieces. Acts as a high-variety assortment benchmark | 498 | 223,438 | 3,157 | 833 L | 219 kg |

Each set is counted once, without spare parts and including minifigure parts. 388 stickers, cards, trays and mats are excluded.

### Size and material

- **Size is the longest side of the part's bounding box** `[C]`, measured from its 3D model in the [LDraw Parts Library][ldraw]. This matches V2's rule, which [diverts everything over 80.0 mm to the bottom][oversize] `[F]`. One module (L) is 8 mm: a 10L axle passes and an 11-module beam does not.
- **Material comes from the name and category** `[C]`. V2 asks builders to remove [rubber, flexible tubing, cloth, string and chain][prep] `[F]`. We add electronics and shock absorbers `[E]`.

We aimed to measure at least 98% of pieces and exceeded 99.6% in every cohort `[C]`:

| Cohort | From 3D geometry | From name only | Unmeasured |
|---|---:|---:|---:|
| **Private sample** | 100.00% | 0% | 0% |
| SPIKE Prime | 99.82% | 0% | 0.18% |
| FLL Challenge | 99.89% | 0.05% | 0.05% |
| Technic | 99.77% | 0.20% | < 0.1% |
| System | 99.56% | 0.09% | 0.35% |

As a cross-check, many parts encode their length in their name. Both methods agree on the size bracket in over 94% of cases `[C]`.

### Volume and mass

- **Bulk volume `[E]`.** The space a part occupies in a bin filled with loose identical parts. We start from its convex hull and assume a 58% packing fraction, reduced for elongated parts using the [Philipse equation][philipse] for rods. Without that correction, the long pieces in the private sample would drop from 22% to 16% of volume.
- **Mass `[E]`.** Plastic volume from the 3D model multiplied by a density calibrated against 16 published BrickLink weights. Overall it reads 2% low; on the worst single part of the 16, 27% low.
- **Cross-check with third-party measurements.** A large Pick a Brick cup, hand-packed at LEGO stores, [holds 1 L][packing] measured with water `[F]`. For that cup, the model predicts 348 g of 1×4 bricks and 473 g of 1×1 tiles. A hobbyist [weighed 322 g and over 477 g][cups] net of the cup `[C]`. In the same thread, ten tightly packed cups of small parts ranged from 384 to 524 g: careful stacking changes the result a lot.

We carry a **±25% margin** on volumes `[E]`. The ranking across categories is more reliable than the absolute liters.

## 3. Distribution by size

### By piece count `[C]`

| % | ≤ 48 mm | 49–64 | 65–80 | **> 80** | Rubber | Electronics | Flex & cloth | Chain | Unmeasured |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Private sample** | 87.0 | 3.8 | 2.5 | **4.2** | 0.6 | 0 | 0 | 1.9 | 0 |
| SPIKE Prime | 82.2 | 5.0 | 3.2 | **6.1** | 2.4 | 1.0 | 0.2 | 0 | 0 |
| FLL Challenge | 88.7 | 4.1 | 2.1 | **4.7** | 0.1 | 0 | 0.1 | 0 | 0.1 |
| Technic | 90.2 | 3.0 | 1.4 | **2.9** | 1.0 | 0.1 | 0.3 | 1.1 | < 0.1 |
| System | 92.9 | 3.8 | 0.9 | **1.1** | 0.7 | < 0.1 | 0.1 | 0.2 | 0.3 |

### By distinct part reference `[C]`

| % | ≤ 48 mm | 49–64 | 65–80 | **> 80** | Rubber | Electronics | Flex & cloth | Chain | Unmeasured |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Private sample** | 73.3 | 7.3 | 4.7 | **7.3** | 6.7 | 0 | 0 | 0.7 | 0 |
| SPIKE Prime | 64.5 | 9.9 | 2.8 | **10.6** | 5.7 | 5.7 | 0.7 | 0 | 0 |
| FLL Challenge | 83.8 | 5.3 | 2.5 | **6.1** | 0.5 | 0 | 1.2 | 0 | 0.6 |
| Technic | 70.7 | 5.7 | 3.6 | **7.0** | 7.1 | 1.2 | 3.6 | 0.4 | 0.8 |
| System | 76.3 | 6.1 | 2.6 | **3.5** | 1.3 | 0.2 | 1.4 | 0.1 | 8.5 |

### By bulk volume `[E]`

| % | ≤ 48 mm | 49–64 | 65–80 | **> 80** | Rubber | Electronics | Flex & cloth | Chain | Unmeasured |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Private sample** | 58.0 | 11.9 | 7.1 | **22.1** | 0.5 | 0 | 0 | 0.3 | 0 |
| SPIKE Prime | 29.8 | 10.8 | 4.8 | **33.1** | 10.4 | 10.8 | 0.4 | 0 | 0 |
| FLL Challenge | 45.3 | 12.5 | 9.1 | **32.1** | 0.4 | 0 | 0.5 | 0 | < 0.1 |
| Technic | 47.4 | 9.4 | 5.5 | **19.7** | 14.6 | 2.3 | 0.5 | 0.7 | < 0.1 |
| System | 62.5 | 15.2 | 4.5 | **15.4** | 1.7 | 0.2 | 0.2 | 0.1 | 0.3 |

### Liters and kilograms of the private sample

Pieces `[C]`, volume and mass `[E]`:

| Bracket | Pieces | Volume | Mass | Where it goes |
|---|---:|---:|---:|---|
| Up to 48 mm | 6,267 | 11.9 L | 3.2 kg | Upper levels |
| 49 to 64 mm | 270 | 2.5 L | 0.6 kg | Bottom level |
| 65 to 80 mm | 180 | 1.5 L | 0.4 kg | Bottom level |
| Over 80 mm | 300 | 4.5 L | 1.0 kg | Set aside by hand |
| Unsuitable material | 183 | 0.2 L | < 0.1 kg | Set aside by hand |
| **Total** | **7,200** | **20.5 L** | **5.2 kg** |  |

### What the tables say

- **Almost everything is small.** In the private sample, half of rigid pieces are 17 mm or shorter, and 95% are 71 mm or shorter `[C]`.
- **Long pieces are few everywhere, yet bulky.** They range from 1% to 6% by count `[C]` and 15% to 33% by volume `[E]`. The private sample sits in the middle, where they also make up 19% of the mass `[E]`.
- **The result does not depend on one or two designs.** All 13 contain some long pieces. Bootstrapping 5,000 resamples of 13 designs with replacement puts the 4.2% count between 3.4% and 4.9%, and the 22% volume between 19% and 25% (95% confidence intervals) `[C]`.
- **In SPIKE Prime, rubber-tired wheels and electronics also stay out**: another 21% of volume `[E]`.
- **Chain is excluded conservatively.** V2 removes chain because assembled links tangle `[F]`, though individual links are small rigid pieces. If a test shows loose links pass cleanly, the private sample rises from 93.3% to 95.2% `[C]`.

### Which pieces exceed 80 mm `[C]`

| % of long pieces | Private sample | SPIKE Prime | FLL Challenge | Technic | System |
|---|---:|---:|---:|---:|---:|
| 1×11 beam | 33 | 16 | 28 | 31 | 1 |
| 1×13 beam | 23 | 14 | 8 | 14 | 1 |
| 1×15 beam | 37 | 17 | 15 | 18 | 1 |
| Axles 11L and up | 5 | 10 | 4 | 4 | 1 |
| Frames over 80 mm | 0 | 19 | 10 | 6 | < 0.1 |
| Long Technic panels | 2 ¹ | 6 | 17 | 24 | 0 |
| Long plates, bricks and tiles | ¹ | 3 | 14 | 1 | 77 |
| Other (rails, chassis, racks…) | ¹ | 14 | 5 | 3 | 20 |
| **Pieces over 80 mm** | **300** | **69** | **350** | **1,593** | **2,502** |

¹ Combined into the first of these three rows: together they total 6 pieces, and we do not publish cells that small separately.

- **In the private sample, 278 of the 300 are three straight beams.** There are no 7×11 or 11×15 frames.
- **Large frames do appear in SPIKE Prime.** With the expansion set there are 13 (1.1% of pieces).
- **In FLL and Technic, long panels matter.** In System, 77% are plates, bricks and tiles.

**Remove them before loading.** V2 warns that an oversize piece bridges across a channel and jams everything behind it `[F]`. The helical tube would not filter them either: a straight beam lies in the groove and rides up, as explained in [document 03](03-inverted-drum-architecture-and-cost.md#9-the-rotary-tube-with-an-internal-helix). Your eyes and an 80 mm gauge are enough.

### What if the feeder limit were raised?

Pieces that would pass under alternative limits `[C]`:

| Feeder limit | Private sample | SPIKE Prime | FLL Challenge | Technic | System |
|---|---:|---:|---:|---:|---:|
| 48 mm | 87.0% | 82.2% | 88.7% | 90.2% | 92.9% |
| 64 mm | 90.8% | 87.2% | 92.9% | 93.2% | 96.7% |
| **80 mm (V2)** | 93.3% | 90.4% | 95.0% | 94.6% | 97.6% |
| 88 mm | 94.8% | 93.2% | 97.5% | 96.2% | 97.6% |
| 104 mm | 95.9% | 94.4% | 98.5% | 96.9% | 98.1% |
| 120 mm | 97.4% | 95.9% | 99.4% | 97.4% | 98.3% |

- **Even the smallest step outgrows a 256 mm bed.** Allowing 88 mm (an 11-module beam) recovers 1.5 percentage points in the private sample. Scaling the stator proportionally moves it from [240 mm][stator] to 264 mm `[E]`. Today [no V2 part exceeds that bed][bed] `[F]`.
- **Reaching 120 mm recovers about 4 points** and needs a stator around 360 mm `[E]`.
- **Singulation would have to be re-validated**, giving up the one thing V2 already solved.

## 4. Concentration: how many bins are needed

### By part type

A part type groups references that make sense in the same bin, such as "1×5 beam" or "angled connector". The table shows how many types reach each share of pieces `[C]` and volume `[E]`:

| Part types | Total | 50% pieces | 80% | 90% | 95% | 50% volume | 80% | 90% | 95% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Private sample** | 52 | 6 | 19 | 26 | 32 | 7 | 15 | 21 | 28 |
| SPIKE Prime | 62 | 10 | 28 | 39 | 47 | 7 | 17 | 26 | 34 |
| FLL Challenge | 72 | 11 | 29 | 40 | 48 | 11 | 27 | 36 | 44 |
| Technic | 78 | 9 | 23 | 34 | 42 | 5 | 21 | 33 | 43 |
| System | 73 | 8 | 15 | 18 | 22 | 7 | 13 | 17 | 20 |

- **Six types make up half of the private sample**, and 19 reach 80%. The last 20 contribute less than 5%.
- **Volume concentrates even faster:** 15 types reach 80%.

### By part reference and color `[C]`

| Part refs | Total | 50% pieces | 80% | 90% | 95% | Ref + color: total | For 80% |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Private sample** | 150 | 7 | 32 | 52 | 69 | 394 | 81 |
| SPIKE Prime | 141 | 20 | 57 | 83 | 105 | 163 | 73 |
| FLL Challenge | 643 | 33 | 153 | 271 | 376 | 1,534 | 553 |
| Technic | 775 | 18 | 77 | 152 | 240 | 2,359 | 309 |
| System | 3,157 | 60 | 275 | 530 | 849 | 12,614 | 3,250 |

A team covers 80% of its pieces with 32 references. A high-variety collection needs 275, or 3,250 if also split by color. No 40-bin drum does that in a single pass.

### By functional category

Pieces `[C]` and volume `[E]`:

| % | **Sample**, pieces | **Sample**, volume | SPIKE, pieces | FLL, pieces | Technic, pieces | System, pieces | System, volume |
|---|---:|---:|---:|---:|---:|---:|---:|
| Pins | 45.6 | 13.1 | 32.1 | 29.5 | 34.2 | 1.7 | 0.3 |
| Beams | 24.2 | 56.8 | 16.0 | 12.7 | 16.3 | 0.2 | 0.5 |
| Connectors | 14.0 | 12.9 | 17.3 | 8.2 | 16.9 | 0.8 | 0.3 |
| Axles | 6.5 | 3.2 | 8.8 | 4.5 | 9.6 | 0.7 | 0.2 |
| Bushings | 3.0 | 0.5 | 3.4 | 1.1 | 2.3 | 0.2 | < 0.1 |
| Gears | 2.6 | 3.0 | 4.2 | 0.5 | 1.7 | 0.1 | 0.1 |
| Frames & special beams | 0.7 | 6.8 | 2.9 | 1.1 | 0.7 | < 0.1 | < 0.1 |
| Technic panels | 0.2 | 2.0 | 0.7 | 1.9 | 5.7 | < 0.1 | 0.1 |
| Chain, steering & other Technic | 2.6 | 0.9 | 1.7 | 1.2 | 3.9 | 0.6 | 0.6 |
| Wheels | 0.4 | 0.6 | 1.6 | 0.5 | 1.2 | 1.5 | 2.7 |
| Plates | < 0.2 | < 0.2 | 1.1 | 9.3 | 1.9 | 26.6 | 26.4 |
| Tiles | < 0.2 | < 0.2 | 1.8 | 5.5 | 1.9 | 15.5 | 4.7 |
| Bricks | < 0.2 | < 0.2 | 2.9 | 4.7 | 0.3 | 16.1 | 20.2 |
| Slopes & curves | < 0.2 | < 0.2 | 1.6 | 5.5 | 1.1 | 11.8 | 10.9 |
| Round, cones & dishes | < 0.2 | < 0.2 | 1.8 | 6.1 | 1.0 | 8.8 | 6.6 |
| Rest | 0.1 | 0.2 | 2.2 | 7.7 | 1.1 | 15.5 | 26.2 |

In the private sample, "< 0.2" marks groups below the publication threshold. Together they total 0.1% of pieces.

**Pins are 46% of pieces and 13% of volume. Beams are the opposite: 24% and 57%.** Piece count cannot size a bin. Beams dominate mass as well: 2.8 of the 5.2 kg, versus 0.9 kg for pins and 0.6 kg for connectors `[E]`.

### Top 15 part types in the private sample

| # | Part type | % pieces | % volume | Rank by volume | Pieces in 0.95 L |
|---:|---|---:|---:|---:|---:|
| 1 | 2L friction pin | 24.2 | 6.1 | 4 | 1,320 |
| 2 | 3L pin | 9.9 | 3.7 | 9 | 890 |
| 3 | 2L pin-axle | 6.1 | 1.4 | 20 | 1,430 |
| 4 | Perpendicular connector | 5.5 | 8.2 | 3 | 230 |
| 5 | 3×5 L-beam | 4.2 | 12.0 | 1 | 120 |
| 6 | Straight connector | 3.8 | 2.2 | 16 | 590 |
| 7 | Thin beam | 2.6 | 1.8 | 18 | 480 |
| 8 | 1×5 beam | 2.5 | 3.3 | 13 | 260 |
| 9 | Gear | 2.5 | 2.9 | 14 | 290 |
| 10 | Pin connector | 2.4 | 1.0 | 22 | 800 |
| 11 | Bushing | 2.3 | 0.4 | 29 | 1,750 |
| 12 | 2×4 L-beam | 2.2 | 3.7 | 10 | 200 |
| 13 | Angled connector | 2.1 | 1.5 | 19 | 490 |
| 14 | 1×7 beam | 2.0 | 3.7 | 11 | 180 |
| 15 | Chain link | 1.9 | 0.3 | 33 | 1,970 |

Chain links do not enter the drum: they are set aside by hand. Five bulky types do not appear on this count-ranked list: 1×15 beam (10.6% of volume), 5×7 frame (6.1%), 1×13 and 1×11 beams (5.0% each), and 1×9 beam (3.9%) `[E]`.

**What overflows first.** With all 13 attachments disassembled and one 0.95 L bin per type, only three small types fail to fit in a single bin: 3×5 L-beams (2.5 L), perpendicular connectors (1.7 L) and 2L friction pins (1.3 L) `[E]`. **The fix is giving those types extra bins, not enlarging every bin.**

## 5. Colors and camera

| % of pieces | Private sample | SPIKE Prime | FLL Challenge | Technic | System |
|---|---:|---:|---:|---:|---:|
| Black | 38.2 | 35.2 | 21.1 | 38.4 | 13.0 |
| Light Bluish Gray | 19.9 | 12.2 | 13.3 | 12.7 | 9.1 |
| Blue | 16.7 | 8.8 | 9.0 | 13.0 | 1.8 |
| Dark Bluish Gray | 9.0 | 0.5 | 7.7 | 7.0 | 5.5 |
| Red | 5.3 | 6.5 | 8.3 | 10.2 | 4.0 |
| Yellow | 2.9 | 13.5 | 3.6 | 4.3 | 3.7 |
| White | 2.3 | 6.1 | 9.9 | 3.8 | 14.6 |
| Tan | 2.2 | 4.3 | 5.6 | 1.6 | 4.4 |
| Medium Azure | 0.6 | 6.3 | 0.7 | < 0.1 | 2.3 |
| Lime | 0.6 | 0 | 2.1 | 1.1 | 2.3 |
| Orange | 0.5 | 0 | 1.2 | 1.6 | 2.1 |
| Magenta | 0.4 | 4.7 | 0.3 | < 0.1 | 0.7 |
| Rest | 1.3 | 1.8 | 17.2 | 6.2 | 36.5 |
| **Black + both grays** | **67.1** | **47.9** | **42.1** | **58.0** | **27.6** |

All `[C]`. **Two out of every three pieces in the private sample are black or gray** (65% to 70% at 95% confidence). Across public cohorts it ranges from 28% to 58%.

### The channel and matching-colored pieces

V2 prints the camera-facing channels in ash gray and [explains why][c4]: white throws off exposure and white balance, while black parts vanish on a black channel `[F]`. For black parts it works well: strong contrast (ΔE 49.5) `[C]`.

The risk sits with a different color. ΔE measures how distinct two colors look, and V2 treats anything [below 6 as indistinguishable][bambu] `[F]`. Share of pieces nearly matching each channel color `[C]`:

| Channel color | Matching LEGO color | Private sample | SPIKE Prime | FLL Challenge | Technic | System |
|---|---|---:|---:|---:|---:|---:|
| **Ash gray**, V2's choice (`#9B9EA0`) | Light Bluish Gray, ΔE 2.4 | 20.0% | 12.2% | 13.3% | 12.7% | 9.1% |
| Nardo gray, same line (`#757575`) | Dark Bluish Gray, ΔE 5.0 | 9.0% | 0.5% | 7.7% | 7.0% | 5.5% |
| Charcoal | Black, ΔE 7.9 ¹ | 38.2% | 35.2% | 21.1% | 38.4% | 13.0% |
| White | White, ΔE 0 | 2.3% | 6.1% | 9.9% | 3.8% | 14.6% |

¹ Above 6, yet V2 treats them as equal because the formula exaggerates gaps between very dark colors `[F]`.

- **Ash gray is almost identical to LEGO Light Bluish Gray.** One in five pieces in the sample sits on a matching background, outlined only by edges and shadows.
- **That does not mean V2 fails.** It detects parts with [trained neural networks][detector] `[F]`, which do not rely on color alone `[E]`. It also notes that it [has not measured how much filament color affects detection][parts] `[F]`.

### What we would do

1. **Start with V2's ash gray** and print a second rotor and stator set in Nardo gray to compare. The conflict drops from 20% to 9% of pieces in the private sample, and from 12.2% to 0.5% in SPIKE Prime `[C]`.
2. **Tighten test P5** (the cheap-camera test in [document 02](02-design-principles-and-cost-impact.md#9-tests-before-cad)): make at least half of the 100 test pieces black or Light Bluish Gray. In the private sample they are 58% `[C]`.
3. **Fix lighting before upgrading the camera.** LEGO's two grays differ almost purely in lightness (ΔE 20.5) `[C]`: drifting exposure confuses them. V2 says [even, soft, daylight-balanced light matters most][light] and sets no minimum CRI requirement `[F]`.
4. **Sort by shape first and color second.** V2 [dropped ML-based color classification][mlcolor] because changing room light broke it, proposing a calibration card instead `[F]`.

## 6. Which bins to put on the 24-slot grid

Each drum level has **24 angular slots, one every 15°**. A bin occupies 2, 3, 4 or 6 slots: 30°, 45°, 60° or 90°. A level therefore holds 12, 8, 6 or 4 bins. Sizes can also be mixed within a level as long as they sum to 24 slots, though the allocations below do not need mixing. Geometry follows [document 03](03-inverted-drum-architecture-and-cost.md): Ø360 drum, 60 mm fill height on upper levels and 100 mm on the bottom ring.

Upper levels take pieces up to 48 mm; the bottom level takes 49 to 80 mm.

### Which bins clear the chute window

| Bin | Volume | Mouth width | Margin per side, 90 mm window | With 64 mm window | 90 mm window on Ø450 drum |
|---|---:|---:|---:|---:|---:|
| 30° | 0.48 L | 93 mm | −1 mm | 12 mm | 10 mm |
| 45° | 0.72 L | 138 mm | 21 mm | 34 mm | 38 mm |
| 60° | 0.95 L | 180 mm | 42 mm | 55 mm | 64 mm |
| 90° | 1.43 L | 255 mm | 79 mm | 92 mm | 111 mm |

Volumes `[E]`, clearances `[C]`. A 90 mm inner window is 96 mm wide outside; a 64 mm window is 70 mm outside.

- **A 30° bin is narrower than the 90 mm chute window.** Fix that either by narrowing the upper-level chute windows to 64 mm (safe, since upper levels take nothing larger than 48 mm) or by enlarging the drum to Ø450 `[E]`.
- **45° is the safe choice** until 30° is tested in cardboard.

### Category count is the binding limit

At the 4–7 PPM rate from document 03, 10,000 pieces take 24 to 42 hours `[C]`—plenty of time to empty a full bin. By contrast, a missing category dumps its parts into "other" and forces a second pass.

In the two tables below (computed for **4 upper levels**), each figure is how many pieces enter the machine before the first upper bin overflows `[E]`. One type may occupy multiple bins, two types never share, and one category is always "other & review". A dash means there are not enough bins for that many categories. Each allocation is optimal `[C]`.

### Educational robotics

The batch combines the 13 attachments plus one SPIKE Prime with expansion: 8,331 pieces, of which 7,739 pass `[C]`.

| Four upper levels | Bins | 16 categories | 24 categories | 32 categories |
|---|---:|---:|---:|---:|
| 4 × (6 × 60°), from document 03 | 24 | 8,600 | 2,900 | — |
| 4 × (8 × 45°) | 32 | 8,600 | 6,700 | 2,100 |
| 2 × (12 × 30°) + 2 × (8 × 45°) | 40 | 11,200 | 10,000 | 6,700 |
| 3 × (12 × 30°) + 1 × (8 × 45°) | 44 | 11,200 | 10,000 | 7,900 |
| 4 × (12 × 30°) | 48 | 10,500 | 9,000 | 7,300 |
| *Pieces with a dedicated category* |  | *82%* | *94%* | *97%* |

- **24 categories is the sweet spot.** At 16, 18% of pieces end up in "other"; at 24, 6%; at 32, 3% `[C]`.
- **On 4 upper levels, two levels of 12 × 30° and two of 8 × 45°** fit 10,000 pieces (+29% over the batch). A third 30° level gains nothing at 24 categories.
- **If 30° bins fail testing, four levels of 8 × 45°** hold 6,700 pieces before one bin needs emptying mid-batch.
- **60° bins only work with few categories.** At 24, none remain free to duplicate bulky types, so the first bin overflows at 2,900 pieces.

**How this scales to the `3+1` baseline (`[E]`).** Dropping from 4 upper levels to 3 (per [ADR 0002](../adr/0002-inverted-drum-architecture.md)) trims height by 140 mm and removes one servo:

- **`3 × (8 × 45°)` upper + `8 × 45°` bottom = 32 total bins** (safe fallback without narrowing chute windows; handles 24 categories cleanly if high-volume bins are emptied once during a full 13-attachment batch).
- **`2 × (12 × 30°) + 1 × (8 × 45°)` upper + `8 × 45°` bottom = 40 total bins** (if the 64 mm upper window passes cardboard testing; ~34 L combined volume, ~14 kg fully loaded with printed bins).

One possible layout for the 4+1 robotics batch `[E]` (bin count per type in parentheses):

| Level | Bins used | Contents |
|---|---:|---|
| Two levels of 12 × 30° | 24 of 24 | Multi-bin: T/cross/other beams (2), 3L pin (2), 2×4 L-beam (2), gear (2), 1×5 beam (2). Single bin: angled connector, thin beam, 2L pin-axle, 1×3 beam, pin connector, 1×2 beam, 3L pin w/ stop, 3L pin-axle, bushing, 3L axle, 4L axle, 2L frictionless pin, 2L axle, half bushing. |
| Two levels of 8 × 45° | 12 of 16 | Multi-bin: 3×5 L-beam (4), perpendicular connector (3), 2L friction pin (2), other & review (2). Single bin: straight connector. |
| Bottom level, 8 × 45° | 6 of 8 | Single bin each: 5×7 frame, bent beam, 1×9 beam, 1×7 beam, other & review, 8L axle. |

### The bottom level

It receives few pieces, yet bulky ones: 6% of the private sample by count `[C]` and 19% by volume `[E]`. **Eight 45° bins suffice** in both benchmarks. Two physical options (volumes and capacities `[E]`):

| Eight 45° bins | Ø600 ring | Ø360 level (matches drum) |
|---|---|---|
| Volume per bin | 2.1 L | 1.2 L |
| Bins used by robotics batch | 6 | 7 |
| Pieces to first overflow, robotics | 18,400 | 10,400 |
| Pieces to first overflow, high-variety | 11,500 | 6,500 |
| Inertia with 13 attachments | 0.31 kg·m² | 0.17 kg·m² |
| Manual storage of > 80 mm pieces | Yes, in the 2 spare bins. Fits up to an 11×15 frame | Only a few. An 11×15 frame does not fit |
| Requirement | Ring wider than the upper drum | Fixed ramp at the foot of the chute |

**Pieces over 80 mm will not arrive automatically**, because they do not fit through the feeder. To store them on the drum, they must be placed by hand. A 15-module beam and a 7×11 frame lie flat in a 45° bin of either diameter `[C]`. All long pieces from the 13 attachments occupy 4.5 L loosely, while the two spare Ø600 bins total 4.2 L `[E]`. Stacked in parallel they fit comfortably: the straight beams alone take only 1.9 L `[C]`.

### High-variety / multi-pass stress-test benchmark (System + Technic)

*Note on scope:* This cohort models a high-variety assortment such as a large personal collection or a **licensed** commercial shop. Commercial operation of V2-derived builds is **out of scope** without a license from Basically Technologies LLC; see [`ATTRIBUTION.md`](../../ATTRIBUTION.md).

Without real store inventories, we pool System and Technic: 278,043 pieces, of which 269,719 pass `[C]`.

| Four upper levels | Bins | 16 categories | 24 categories | 32 categories | 40 categories |
|---|---:|---:|---:|---:|---:|
| 4 × (6 × 60°), from document 03 | 24 | 6,900 | 2,200 | — | — |
| 4 × (8 × 45°) | 32 | 7,800 | 5,600 | 3,500 | — |
| 2 × (12 × 30°) + 2 × (8 × 45°) | 40 | 9,100 | 8,300 | 6,100 | 3,500 |
| 3 × (12 × 30°) + 1 × (8 × 45°) | 44 | 9,100 | 8,100 | 7,300 | 5,400 |
| 4 × (12 × 30°) | 48 | 8,300 | 7,600 | 5,900 | 4,700 |
| *Pieces with a dedicated category* |  | *70%* | *83%* | *90%* | *94%* |

- **32 categories with three 12 × 30° levels and one 8 × 45° level** hits the best trade-off: 90% of pieces get a dedicated bin and the first overflow happens at 7,300 pieces. Going to 40 adds 4 points while cutting capacity by a quarter.
- **Bulkiest categories** in a 5,000-piece batch are special plates and "other" (1.0 L each), round/cones (0.9 L), 2×N bricks (0.8 L), curves and slopes (0.7 L) `[E]`.
- **Bottom, six bins:** 1×N plates, 2×N plates, wide plates, straight tiles, windows/panels, and "other".
- **Good only as a first pass.** Two passes of 40 bins yield at most 1,600 destinations `[C]`—enough for the 275 part references making up 80% of pieces, not for their 3,250 reference-plus-color pairs.

### Mass, inertia, and motor

Using document 03's assumptions `[E]`: printed bins, 5.6 kg empty (4+1), Ø600 bottom ring, 180° turn in 2 s, 0.2 N·m friction, 9.4:1 belt reduction, and half of holding torque available while moving. The NEMA 17 is V2's 0.42 N·m motor. "Margin" is available torque divided by required torque.

| Load | LEGO | Rotating mass | Inertia (kg·m²) | Torque | NEMA 17 margin | NEMA 23 margin |
|---|---:|---:|---:|---:|---:|---:|
| 13 attachments | 4.2 kg · 16 L | 10 kg | 0.31 | 1.16 N·m | 1.7× | 4.8–6.1× |
| Double: 26 ¹ | 8.4 kg · 32 L | 14 kg | 0.42 | 1.53 N·m | 1.3× | 3.7–4.6× |
| Quadruple: 52 ¹ | 16.8 kg · 63 L | 22 kg | 0.66 | 2.26 N·m | 0.9× | 2.5–3.1× |
| Every bin full (4+1) | 10.4 kg · 40 L | 16 kg | 0.56 | 1.97 N·m | 1.0× | 2.9–3.6× |
| Same with 8 levels | 16.6 kg · 63 L | 24 kg | 0.70 | 2.40 N·m | 0.8× | 2.4–2.9× |

¹ Do not fit simultaneously. Upper levels hold 23 L and the bottom ring holds 17 L.

- **All 13 attachments weigh 5.2 kg**, or 4.2 kg without the pieces that do not pass.
- **Loose LEGO weighs less than we assumed**: 0.25 to 0.27 kg/L in these bins, not 0.40 kg/L. That 0.40 figure reflects 2×4 bricks [hand-stacked][packing], 169 in a 1 L cup `[C]`.
- **A NEMA 17 suffices for four levels.** With a 3 s half-turn it clears every row in the table with at least 1.7× margin. In 2 s it sits right on the edge when completely full.
- **A 1.2–1.5 N·m NEMA 23 is validated on paper.** At 8 full levels in 2 s it still keeps ≥2.4× margin. Even if LEGO compacted to 0.40 kg/L, 4 full levels would still leave 2.1× margin. It is not strictly mandatory—it buys vertical scaling headroom.
- **At 8 levels, the Lazy Susan becomes the limit.** At 24 kg it exceeds V2's [22.7 kg rated unit][lazy] `[F]`.
- **A smaller bottom ring cuts inertia most.** Each kilogram on the Ø600 ring costs 3.7× as much inertia as on the Ø360 drum. Using a Ø360 bottom level cuts working inertia by 44% `[C]`.

### What to check first

Three bench checks using a scale, a measuring jug and cardboard:

| Check | Model prediction `[E]` | If it fails |
|---|---|---|
| Weigh 1 L of mixed pieces (no long beams) | About 265 g | Recompute masses and inertias |
| Fill a 45° bin (0.72 L) with 3×5 L-beams | About 87 | Recompute bin allocations |
| Drop 50 pieces ≤ 48 mm through a 64 mm window into a 30° bin | All enter | Use `8 × 45°` levels |

### Where to get more data

- **Rebrickable CSVs work** for part names, categories, colors, mold equivalents and official set inventories.
- **They do not reveal what teams actually build**, because MOCs are absent from both the CSVs and the API.
- **The most valuable next dataset** would be repeating this script on Studio files donated by other teams, with permission and publishing only aggregated sums.

## 7. What changes in the earlier documents

| Topic | Previously stated | Now |
|---|---|---|
| Bulk LEGO density (03) | 0.40 kg/L | 0.25 to 0.27 kg/L `[E]` |
| Mass with every bin full (03) | ≈ 22 kg | ≈ 16 kg on 4+1 `[E]` (≈ 14 kg on 3+1 `[E]`) |
| Columns (03 and [ADR 0002](../adr/0002-inverted-drum-architecture.md)) | 6; 8 as alternative | 6 works up to 16 categories. For 24 or more, use 8 columns or mix 30° and 45° on the 24-slot grid |
| Motor (03 and ADR 0002) | "A NEMA 17 is enough" | Still true at 3–4 levels. The chosen NEMA 23 buys headroom up to 8 levels |
| Bottom level (03 and ADR 0002) | "Large pieces" | Pieces from 49 to 80 mm. Larger ones arrive only by hand |
| Volume per piece (02) | 3 cm³ | 2.3 to 3.6 cm³ depending on cohort, passing pieces only `[E]`. The estimate held up |
| Set 45678 (02) | 557 pieces, per Brickset | 527 per Rebrickable (excluding stickers and trays); LEGO states 528. Pieces > 80 mm are 32 in both lists |
| Test P5 (02) | 100 pieces, unspecified mix | At least half must be black or Light Bluish Gray |

## 8. Limits

- **Single team sample.** 13 designs from one team. Confidence intervals capture variation across those 13 designs, not across different teams.
- **Attachments, not complete robots.** Electronics and most wheels are absent; SPIKE Prime partly compensates.
- **Digital models, not physical bins.** Colors reflect what the designer selected, not always what sits in the bin.
- **Fitting under 80 mm does not guarantee smooth feeding.** We measured bounding boxes, not real flow through C-channels.
- **Color differences come from nominal manufacturer codes**, not photographs. Real filament and lighting shift ΔE.
- **Every set counts once**, regardless of sales volume. A real shop's inventory mix would differ.
- **30° bins, 64 mm windows and the bottom-level ramp are untested concepts.**

## 9. Sources and licenses

- **Catalog and inventories:** [Rebrickable][rbdl], snapshots from 22 and 23 December 2026. Free for personal and commercial use with attribution; bulk CSVs only (no scraping, no MOCs).
- **Geometry:** [LDraw.org Parts Library][ldraw], official and unofficial, under CC BY 2.0 and CC BY 4.0. We publish derived dimensions only—no LDraw geometry files are redistributed.
- **Sorter V2:** documentation and code by Basically Technologies LLC and community contributors at commit `767e94b`, under the licenses detailed in [`ATTRIBUTION.md`](../../ATTRIBUTION.md).
- **Part weights:** [BrickLink](https://www.bricklink.com) catalog entries, seen in search results only.
- **Pick a Brick cups:** hobbyist measurements on [Eurobricks][cups] and [BrickPicker][packing].
- **Rod packing:** [A. P. Philipse, 1996][philipse].

The analysis scripts and numeric summary remain inside `reference/`, which Git ignores, because they read the private designs.

[rbdl]: https://rebrickable.com/downloads/
[rbapi]: https://rebrickable.com/api/v3/docs/
[ldraw]: https://library.ldraw.org/
[philipse]: https://scilit.com/publications/3edaf56837de3f3f6ce792592fac02f8
[cups]: https://www.eurobricks.com/forum/forums/topic/115223-pab-cups-weight-and-bricks-weight/
[packing]: https://brickpicker.com/blog/2013-07-12-pick-a-brick-cups-can-you-pack-an-investing-punch
[oversize]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/software/sorter/backend/hive_metadata.py
[prep]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/sorter/preparing-lego.md
[stator]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/parts-calculator/catalog/parts.json
[bed]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/printing.md
[c4]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/assembly/feeder/c-channels/classification-channel.md
[bambu]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/parts-calculator/src/lib/bambu-colors.ts
[parts]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/printed-parts.md
[detector]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/object-detection/device-benchmarking.md
[light]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/lighting.md
[mlcolor]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/lab/classification-research/index.md
[lazy]: https://github.com/basicallysource/sorter-v2/blob/767e94b1789fe7e40f5cbba011f35b667406f727/docs/src/content/hardware/parts/lazy-susan.md
