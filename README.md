# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

<p align="center">
  <img src="docs/images/tinysorter-v017.png" alt="tinysorter v0.17 parametric CAD — 2+1 inverted-drum LEGO sorter on through-bolted casters with zero-drill ISO 6807-2RS + 51107 bottom bearings, lift-off birch stave helical feeder, zero-glue front-bolted vented PCB enclosures, KCD1 master switch, PSU birch cradle, top-deck cable saddles, bolted laptop shelf and smoothed integrated belt guard" width="72%">
</p>

> **Status: parametric CAD v0.17 (pre-prototype).** Nothing has been built or physically tested yet. Browse the live [3D viewer](https://donmerendolo.github.io/tinysorter/viewer.html) (`5` selectable electronics configs + `2` feeders, `21` unified commercial modules), [interactive parts list](https://donmerendolo.github.io/tinysorter/bom.html) and [30 laser DXFs](https://donmerendolo.github.io/tinysorter/) (incl. kerf/gear calibration coupons) on GitHub Pages.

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

## Cost

Headline build-cost estimates are intentionally omitted until a physical prototype is built and real vendor pricing, shipping and laser-cutting costs are verified. For the Sorter V2 catalog cost audit and early order-of-magnitude methodology, see [document 01](docs/research/01-sorter-v2-audit.md) and [document 03](docs/research/03-inverted-drum-architecture-and-cost.md).

## Where to read more

| Topic | Document |
|---|---|
| CAD model, DXFs, 3D viewer & pytest commands | [`cad/README.md`](cad/README.md) |
| Active architecture proposal (`v0.18` desktop redesign) | [ADR 0003 · Desktop compact architecture](docs/adr/0003-desktop-compact-architecture.md) |
| Previous architecture (`v0.17`, superseded by ADR 0003) | [ADR 0002 · Inverted drum architecture](docs/adr/0002-inverted-drum-architecture.md) |
| Bench tests, kerf calibration & cut list | [Prototyping 01](docs/prototyping/01-v06-bench-tests-and-first-cuts.md) |
| Physics, sourcing & cost deep-dive | [03 · Architecture, physics and cost](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Real LEGO piece sizes & color contrast | [04 · Part distributions and bin sizing](docs/research/04-part-distributions-and-bin-sizing.md) |
| Latest session & all logs (`001–017`) | [Devlog 017 · CAD v0.17](docs/devlog/017-cad-v017-iso-bottom-bearing-fastener-pruning-calibration-coupons-and-electronics-hardening.md) |
| Multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Reproducing the V2 audit & catalog benchmarks | [Reproducing the audit](docs/reproducing-audit.md) |

## License & attribution

Original `tinysorter` hardware designs, CAD outputs, images and docs are licensed under **CC BY-NC-SA 4.0**; original non-derived code in `cad/src/` and `cad/tests/` is **MIT** (see [`LICENSE`](LICENSE)).

Adapted from Sorter V2 by **Basically Technologies LLC** and community contributors. Intended for educational robotics, clubs and personal use; commercial BrickLink shops or paid sorting require a license from Basically Technologies LLC. See [`ATTRIBUTION.md`](ATTRIBUTION.md).
