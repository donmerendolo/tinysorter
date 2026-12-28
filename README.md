# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

<p align="center">
  <img src="docs/images/tinysorter-v018.png" alt="tinysorter v0.18 parametric CAD — desktop 3-level (36-bin) inverted-drum LEGO sorter with 2 untouched V2 C-channels (C3+C4), single-piece support-free 3D-printed mini helical feeder, coaxial NEMA 17 PG5 drive over 2x 6204-ZZ bearings on a single central 2020 cross-beam, folded corrugated cardboard bins and 1x BTT SKR Pico" width="72%">
</p>

> **Status: parametric CAD v0.18 (pre-prototype).** Nothing has been built or physically tested yet. Browse the live [3D viewer](https://donmerendolo.github.io/tinysorter/viewer.html) (`desktop_2lvl` · 24 bins and `desktop_3lvl` · 36 bins), [interactive parts list](https://donmerendolo.github.io/tinysorter/bom.html) and [27 laser DXFs](https://donmerendolo.github.io/tinysorter/) (`12` + `15`, incl. kerf calibration coupons) on GitHub Pages.

## Why it exists

During a robotics season, prototyping and iterating on mechanisms and attachments constantly generates piles of mixed LEGO pieces. Sorting them as they pile up eats up valuable time the team could spend improving the robot.

`tinysorter` adapts [Sorter V2](https://github.com/basicallysource/sorter-v2) (by Basically Technologies LLC and its community contributors) to be smaller, cheaper and easier to maintain—without losing V2's reliable singulation. It is also a public experiment in multi-agent physical engineering: see the [methodology](docs/agents/methodology.md) for what AI agents get right, what humans have to catch, and what still needs a real prototype.

## The idea: rotate the bins, not the chute

<p align="center">
  <img src="docs/concepts/idea-tinysorter.png" alt="Hand-drawn concept sketch: rotating bin drum on a central shaft beside a fixed vertical drop chute with flaps and a wide bottom ring" width="60%">
</p>

*Original Spanish labels: "estructura de aluminio extruido" (extruded aluminum frame) · "piezas funcionales no son estructurales" (functional parts are not structural) · "compartimentos que se pueden quitar y diseño ergonómico" (removable ergonomic bins) · "nivel para piezas más grandes" (level for larger parts).*

Instead of spinning an active chute carrying servos, PCBs and flexing cables inside a fixed tower, **the passive bin drum rotates on a central 2020 aluminum shaft while everything electrical stays still**:

- Two untouched V2 80 mm C-channels (`C3 + C4`) fed by a **single-piece, support-free 3D-printed mini helical barrel** (`Ø143 × 185 mm`, `0.87 L` to lip / `1.2–1.5 L` tumbling, lift-off on `3 × 608` bearings, flip-to-empty `45°` flight) singulate pieces—including straight Technic beams up to `1×15` (`119 × 8 × 7 mm`)—using only **4 motors** on **one `BTT SKR Pico`** running V2's RP2040 firmware natively.
- A **top coaxial `NEMA 17 PG5`** (`5.18:1` StepperOnline planetary gearbox) + flexible jaw coupler turns the `Ø380 mm` drum the shortest way round (continuous `360°`, no hard stop, no belt, no tensioner, no `AS5600`) on **`2 × 6204-ZZ`** bearings over a **single central `base_cross_beam`** (`index_sensor` integrated into `bottom_bearing_housing`, zero `base_board`).
- One or two fixed-servo flaps divert larger pieces straight off a smooth stepped FDM chute (`0 mm²` unsupported overhang); the lowest level has no flap (power-off fail-safe).
- Two desktop presets: **`desktop_2lvl`** (`24` folded corrugated cardboard bins: `8 × 45°` + `16 × 22.5°`, `465 × 395 × 612 mm`, `112 L`, `10.64 kg`) and **`desktop_3lvl`** (`36` bins: `8 × 45°` + `12 × 30°` + `16 × 22.5°`, `483.5 × 395 × 722 mm`, `138 L`, `11.69 kg`), both using whole-mm straight-cut `2020` extrusion, stock `M3`/`M5`/`M8` fasteners (zero heat-set inserts, zero tapped aluminum), `KCD1` `24 V` master switch, `24 → 6 V` servo buck, `PCA9685` (`3lvl` only), certified unmodified external `24 V 120 W` PSU (`psu_cuts == 0`), and an existing laptop beside the machine.

| | Sorter V2 | `tinysorter` `desktop_2lvl` | `tinysorter` `desktop_3lvl` |
|---|---|---|---|
| What rotates | Active chute with servo, PCB & ribbon per layer | Passive bin drum only (zero wiring moves) | Passive bin drum only (zero wiring moves) |
| Footprint × height | Large floor-standing tower | **465 × 395 × 612 mm** (`112 L`) | **483.5 × 395 × 722 mm** (`138 L`) |
| Bins | 12–18 (1 layer) / 36–54 (3 layers) | **24** (cardboard, `0.55 / 0.33 L`) | **36** (cardboard, `0.48 / 0.33 / 0.25 L`) |
| Loading height | 1.13 m (1 layer) / 1.45 m (3 layers) | **486 mm** (mini-helical lip) | **596 mm** (mini-helical lip) |
| Computer | Dedicated Orange Pi 5 | Existing laptop beside machine | Existing laptop beside machine |

## Cost

Headline build-cost estimates are intentionally omitted until a physical prototype is built and real vendor pricing, shipping and laser-cutting costs are verified. For the Sorter V2 catalog cost audit and early order-of-magnitude methodology, see [document 01](docs/research/01-sorter-v2-audit.md) and [document 03](docs/research/03-inverted-drum-architecture-and-cost.md).

## Where to read more

| Topic | Document |
|---|---|
| CAD model, DXFs, 3D viewer, BOM & pytest commands | [`cad/README.md`](cad/README.md) |
| Agent engineering rules & test-speed contract | [`AGENTS.md`](AGENTS.md) |
| Active architecture (`v0.18` desktop redesign) | [ADR 0003 · Desktop compact architecture](docs/adr/0003-desktop-compact-architecture.md) |
| Previous architecture (`v0.17`, superseded by ADR 0003) | [ADR 0002 · Inverted drum architecture](docs/adr/0002-inverted-drum-architecture.md) |
| Bench tests, kerf calibration & cut list | [Prototyping 01](docs/prototyping/01-v06-bench-tests-and-first-cuts.md) |
| Physics, sourcing & cost deep-dive | [03 · Architecture, physics and cost](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Real LEGO piece sizes & color contrast | [04 · Part distributions and bin sizing](docs/research/04-part-distributions-and-bin-sizing.md) |
| Desktop feasibility, V2 STL slicing & review audits | [05 · Desktop compact feasibility & review findings](docs/research/05-desktop-compact-feasibility-and-review-findings.md) |
| Latest session & all logs (`001–018`) | [Devlog 018 · CAD v0.18](docs/devlog/018-cad-v018-desktop-compact-10x-tests-single-beam-viewer-and-bom.md) |
| Multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Reproducing the V2 audit & catalog benchmarks | [Reproducing the audit](docs/reproducing-audit.md) |

## License & attribution

Original `tinysorter` hardware designs, CAD outputs, images and docs are licensed under **CC BY-NC-SA 4.0**; original non-derived code in `cad/src/` and `cad/tests/` is **MIT** (see [`LICENSE`](LICENSE)).

Adapted from Sorter V2 by **Basically Technologies LLC** and community contributors. Intended for educational robotics, clubs and personal use; commercial BrickLink shops or paid sorting require a license from Basically Technologies LLC. See [`ATTRIBUTION.md`](ATTRIBUTION.md).
