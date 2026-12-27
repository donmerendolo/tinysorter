# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

<p align="center">
  <img src="docs/images/tinysorter-v017.png" alt="tinysorter v0.17 parametric CAD — 2+1 inverted-drum LEGO sorter on through-bolted casters with zero-drill ISO 6807-2RS + 51107 bottom bearings, lift-off birch stave helical feeder, zero-glue front-bolted vented PCB enclosures, KCD1 master switch, PSU birch cradle, top-deck cable saddles, bolted laptop shelf and smoothed integrated belt guard" width="72%">
</p>

> **Status: parametric CAD v0.17 (pre-prototype).** Nothing has been built or physically tested yet. Browse the live [3D viewer](https://donmerendolo.github.io/tinysorter/viewer.html) (`5` selectable electronics configs + `2` feeders, `21` unified commercial modules), [interactive BOM](https://donmerendolo.github.io/tinysorter/bom.html) and [30 laser DXFs](https://donmerendolo.github.io/tinysorter/) (incl. kerf/gear calibration coupons) on GitHub Pages.

## Why it exists

During a robotics season, prototyping and iterating on mechanisms and attachments constantly generates piles of mixed LEGO pieces. Sorting them as they pile up eats up valuable time the team could spend improving the robot.

`tinysorter` adapts [Sorter V2](https://github.com/basicallysource/sorter-v2) (by Basically Technologies LLC and its community contributors) to be smaller, cheaper and easier to maintain—without losing V2's reliable singulation. It is also a public experiment in multi-agent physical engineering: see the [methodology](docs/agents/methodology.md) for what AI agents get right, what humans have to catch, and what still needs a real prototype.

## The idea: rotate the bins, not the chute

<p align="center">
  <img src="docs/concepts/idea-tinysorter.png" alt="Hand-drawn concept sketch: rotating bin drum on a central shaft beside a fixed vertical drop chute with flaps and a wide bottom ring" width="60%">
</p>

*Original Spanish labels: "estructura de aluminio extruido" (extruded aluminum frame) · "piezas funcionales no son estructurales" (functional parts are not structural) · "compartimentos que se pueden quitar y diseño ergonómico" (removable ergonomic bins) · "nivel para piezas más grandes" (level for larger parts).*

Instead of spinning an active chute carrying servos, PCBs and flexing cables inside a fixed tower, **the passive bin drum rotates on a central 2020 aluminum shaft while everything electrical stays still**:

- Untouched V2 80 mm C-channels singulate pieces (93.3% pass rate across 7,200 real attachment pieces; see [document 04](docs/research/04-part-distributions-and-bin-sizing.md)).
- A **NEMA 17** base motor turns the drum the shortest way round (continuous 360°, no hard stop), shielded by a `motor_bracket` with a smoothed continuous belt guard (`152 g`, `4.19 mm` min wall, single print, zero extra screws).
- Two fixed-servo flaps (stub commercial `Ø3 × 40 mm` D-shafts, anti-bounce `hood_visor`s, `11.24 mm` clear of `C4`) divert pieces into `45°` upper bins—or stay shut so larger `49–80 mm` parts drop straight into the `Ø600` bottom ring.
- Baseline is **`2+1` = 28 removable 3 mm birch bins** (`2 × 8×45° + 12×30°`; `3+1` = 36 bins supported) on a **`727 mm` desk-height frame** with total-lock `Ø40 mm` swivel casters (`8` identical `6 mm` birch plates clamped with flush `M5 × 16` through both plates, **zero glue and zero tapped/drilled aluminum**), zero-drill ISO **`6807-2RS` + `51107`** bottom bearings (`±2 mm` self-alignment slots, no Lazy Susan), **`32` fastener SKUs** (`90` countersunk screws, zero `M2`, zero countersinks in `3 mm` enclosures/cradle/frame plates), a unified `C2–C4` layout, and **modeled electronics** (`None` + `4` selectable setups on one universal `-X` `6 mm` birch plate with a `KCD1` `24 V` master rocker switch, Neutrik D-type USB-B port, zero-glue front-bolted shear-tabbed `3 mm` birch controller/OPi/servo-buck covers with `≥ 22 mm` terminal clearance + `24 V` `4010` fan, zero-glue `6 mm` birch PSU cradle, `4 ×` WAGO 221-415, PWM-dimmed LEDs, `5 V`-powered USB hub, chute-post `24 → 6 V 5 A` servo buck, spiral `2020` clips + `8` top/bottom tie saddles, and a bolted `6 mm` birch laptop shelf with `0 mm` overhang).

| | Sorter V2 | `tinysorter` (`2+1`) |
|---|---|---|
| What rotates | Active chute with servo, PCB & ribbon per layer | Passive bin drum only (zero wiring moves) |
| Bins | 12–18 (1 layer) / 36–54 (3 layers) | **28** (`3+1` = 36 supported) |
| Loading height | 1.13 m (1 layer) / 1.45 m (3 layers) | **1.23 m** (`c1_c4`) / **0.83 m** seat (`stave_helical`) |
| Computer | Dedicated Orange Pi 5 | Existing laptop, Orange Pi 5 or mini-PC (`4` modeled setups + `None`) |
| Est. cost (all new) | 1,728–2,125 EUR (catalog) | **465–469 EUR** EU packs · **531–538 EUR** exact `[E]` |

## Estimated cost (`2+1`, 28 bins, `[E]`)

All figures come straight from the CAD-derived BOM (`laptop_5axis` baseline; ±20%, excluding printer, tools and shipping). Certified external **24 V 120 W PSU** is non-negotiable.

| Scenario | `c1_c4` (V2 bulk) | `stave_helical` (birch barrel) |
|---|---:|---:|
| Exact count (`Used`) | **531.11 €** | **538.12 €** |
| Small hardware in spare packs (`Order`) | 556.60 € | 574.71 € |
| **EU packs & kits** *(recommended)* | **464.85 €** | **469.16 €** |
| With optional non-safety cuts *(cardboard bins, etc.)* | 441.85 € | 446.16 € |

*Adding a third upper level (`3+1`, 36 bins): **+32.74 €** `[E]`. Standalone host deltas vs laptop baseline: **+190.56 €** (`Orange Pi 5 + 5-axis`), **+217.06 €** (`OPi 5 + 2× SKR Pico`), **+233.04 €** (`Mini-PC + 5-axis`) `[E]`. Full item list and 3D thumbnails: [interactive BOM](https://donmerendolo.github.io/tinysorter/bom.html).*

**Exact cost breakdown (`Used`, EUR `[E]`):**

| Category | `c1_c4` | `stave_helical` | What's inside |
|---|---:|---:|---|
| Electronics | 134.00 € | 134.00 € | 5-axis board + 5× TMC2209 + PCA9685, certified 24 V 120 W PSU, DIN-4 adapter, `KCD1` switch + `2 A` fuse, 4× WAGO 221-415, 5 V + 6 V bucks, `4010` fan, `5 V`-powered USB hub, USB-B port, 3 cameras, PWM LEDs, ferrules & wire |
| V2 channels | 126.35 € | 90.50 € | `C1–C4` vs `C2–C4` (C1 removed with lift-off barrel) |
| Laser-cut birch sheets | 61.80 € | 80.60 € | `3 mm` & `6 mm` bins, chute, visors, deck, barrel, casters + `psu_cradle`, `-X` bay, PCB covers, laptop shelf, `calibration_3mm/6mm` coupons |
| Motion, bearings & sensors | 70.70 € | 70.70 € | Steppers, casters, GT2 belt, `2 × 6807-2RS`, `51107` thrust bearing, `608`, AS5600, D-shafts (zero Lazy Susan) |
| Feeder drive & hardware | — | 15.60 € | Extra bearings, shims & drive parts for `stave_helical` |
| 2020 extrusion & sawn boards | 58.84 € | 58.84 € | `10.602 m` straight-cut 2020 (`51.95 €`) + frame boards (`6.89 €`) |
| Fasteners, standoffs & washers | 55.91 € | 64.11 € | `29–32` SKUs (`M3/M5/M8`, zero `M2`, `90` CSKs), nuts, T-nuts, locknuts, DIN 125/9021 washers, `8` nylon standoffs, `8` tie saddles |
| 3D prints & consumables | 23.51 € | 23.77 € | `778–796 g` PLA/PETG support-free (`10.51–10.77 €`) + tape, glue, ties, Loctite, CA (`13.00 €`) |
| **Total exact** | **531.11 €** | **538.12 €** | Buying 5-pack NEMA 17, 3-pack cameras, full sheets & 40-pc corner kit saves **~66–69 €** |

## Where to read more

| Topic | Document |
|---|---|
| CAD model, DXFs, 3D viewer & pytest commands | [`cad/README.md`](cad/README.md) |
| Architecture decisions & open questions | [ADR 0002 · Inverted drum architecture](docs/adr/0002-inverted-drum-architecture.md) |
| Bench tests, kerf calibration & cut list | [Prototyping 01](docs/prototyping/01-v06-bench-tests-and-first-cuts.md) |
| Physics, sourcing & cost deep-dive | [03 · Architecture, physics and cost](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Real LEGO piece sizes & color contrast | [04 · Part distributions and bin sizing](docs/research/04-part-distributions-and-bin-sizing.md) |
| Latest session & all logs (`001–017`) | [Devlog 017 · CAD v0.17](docs/devlog/017-cad-v017-iso-bottom-bearing-fastener-pruning-calibration-coupons-and-electronics-hardening.md) |
| Multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Reproducing the V2 audit & catalog benchmarks | [Reproducing the audit](docs/reproducing-audit.md) |

## License & attribution

Original `tinysorter` hardware designs, CAD outputs, images and docs are licensed under **CC BY-NC-SA 4.0**; original non-derived code in `cad/src/` and `cad/tests/` is **MIT** (see [`LICENSE`](LICENSE)).

Adapted from Sorter V2 by **Basically Technologies LLC** and community contributors. Intended for educational robotics, clubs and personal use; commercial BrickLink shops or paid sorting require a license from Basically Technologies LLC. See [`ATTRIBUTION.md`](ATTRIBUTION.md).
