# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

<p align="center">
  <img src="docs/images/tinysorter-v012.png" alt="tinysorter v0.12 parametric CAD — 2+1 inverted-drum LEGO sorter with lift-off birch stave helical feeder" width="72%">
</p>

> **Status: parametric CAD v0.12 (pre-prototype).** Nothing has been built or physically tested yet. Browse the live [3D viewer](https://donmerendolo.github.io/tinysorter/viewer.html), [interactive BOM](https://donmerendolo.github.io/tinysorter/bom.html) and [laser DXFs](https://donmerendolo.github.io/tinysorter/) on GitHub Pages.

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
- A **NEMA 17** base motor turns the drum the shortest way round (continuous 360°, no hard stop).
- One of two fixed-servo flaps diverts the piece into its `45°` upper bin—or stays shut so larger `49–80 mm` parts drop straight into the `Ø600` bottom ring.
- Baseline is **`2+1` = 28 removable 3 mm birch bins** (`2 × 8×45° + 12×30°`; `3+1` = 36 bins supported). Choose stock `C1–C4` (`1.16 m` loading) or the lift-off birch `stave_helical` feeder (`0.76 m` seat).

| | Sorter V2 | `tinysorter` (`2+1`) |
|---|---|---|
| What rotates | Active chute with servo, PCB & ribbon per layer | Passive bin drum only (zero wiring moves) |
| Bins | 12–18 (1 layer) / 36–54 (3 layers) | **28** (`3+1` = 36 supported) |
| Loading height | 1.13 m (1 layer) / 1.45 m (3 layers) | **1.16 m** (`c1_c4`) / **0.76 m** seat (`stave_helical`) |
| Computer | Dedicated Orange Pi 5 | Existing laptop |
| Est. cost (all new) | 1,728–2,125 EUR (catalog) | **396–399 EUR** EU packs · **463–466 EUR** exact `[E]` |

## Estimated cost (`2+1`, 28 bins, `[E]`)

All figures come straight from the CAD-derived BOM (±20%, excluding printer, tools and shipping). Certified external **24 V 120 W PSU** is non-negotiable.

| Scenario | `c1_c4` (V2 bulk) | `stave_helical` (birch barrel) |
|---|---:|---:|
| Exact count (`Used`) | **462.99 €** | **466.33 €** |
| Small hardware in spare packs (`Order`) | 489.51 € | 497.96 € |
| **EU packs & kits** *(recommended)* | **395.63 €** | **398.97 €** |
| With optional non-safety cuts *(cardboard bins, etc.)* | 372.63 € | 375.97 € |

*Adding a third upper level (`3+1`, 36 bins): **+32.62 €** `[E]`. Full item list and photos: [interactive BOM](https://donmerendolo.github.io/tinysorter/bom.html).*

**Exact cost breakdown (`Used`, EUR `[E]`):**

| Category | `c1_c4` | `stave_helical` | What's inside |
|---|---:|---:|---|
| Electronics | 107.00 € | 107.00 € | Board + TMC2209s, certified 24 V 120 W PSU, 3 cameras, LEDs |
| V2 channels | 126.35 € | 90.50 € | `C1–C4` vs `C2–C4` (C1 removed with lift-off barrel) |
| Laser-cut birch sheets | 52.40 € | 70.40 € | `3 mm` & `6 mm` bins, chute, deck, barrel, stands, templates |
| Motion, bearings & sensors | 64.70 € | 64.70 € | Steppers, GT2 belt, Lazy Susan, `6807`, `608`, AS5600, servos |
| Feeder drive & hardware | — | 14.60 € | Extra bearings, shims & drive parts for `stave_helical` |
| 2020 extrusion & sawn boards | 58.48 € | 58.48 € | `10.5 m` straight-cut 2020 (`51.59 €`) + frame boards (`6.89 €`) |
| Fasteners & flat washers | 38.48 € | 44.82 € | M3/M5/M8 screws, nuts, T-nuts, DIN 125/9021 washers |
| 3D prints & consumables | 15.58 € | 15.83 € | `706–724 g` PLA/PETG support-free (`9.58–9.83 €`) + tape/wire (`6.00 €`) |
| **Total exact** | **462.99 €** | **466.33 €** | Buying 5-pack NEMA 17, 3-pack cameras, full sheets & corner kit saves **~67 €** |

## Where to read more

| Topic | Document |
|---|---|
| CAD model, DXFs, 3D viewer & pytest commands | [`cad/README.md`](cad/README.md) |
| Architecture decisions & open questions | [ADR 0002 · Inverted drum architecture](docs/adr/0002-inverted-drum-architecture.md) |
| Bench tests, kerf calibration & cut list | [Prototyping 01](docs/prototyping/01-v06-bench-tests-and-first-cuts.md) |
| Physics, sourcing & cost deep-dive | [03 · Architecture, physics and cost](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Real LEGO piece sizes & color contrast | [04 · Part distributions and bin sizing](docs/research/04-part-distributions-and-bin-sizing.md) |
| Latest session & all logs (`001–012`) | [Devlog 012 · CAD v0.12](docs/devlog/012-cad-v012-nema17-drum-involute-gear-washers-and-mobile-viewer.md) |
| Multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Reproducing the V2 audit & catalog benchmarks | [Reproducing the audit](docs/reproducing-audit.md) |

## License & attribution

Original `tinysorter` hardware designs, CAD outputs, images and docs are licensed under **CC BY-NC-SA 4.0**; original non-derived code in `cad/src/` and `cad/tests/` is **MIT** (see [`LICENSE`](LICENSE)).

Adapted from Sorter V2 by **Basically Technologies LLC** and community contributors. Intended for educational robotics, clubs and personal use; commercial BrickLink shops or paid sorting require a license from Basically Technologies LLC. See [`ATTRIBUTION.md`](ATTRIBUTION.md).
