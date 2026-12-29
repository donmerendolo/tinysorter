# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

<p align="center">
  <img src="docs/images/tinysorter-v019.png" alt="tinysorter v0.19 parametric CAD — desktop 3-level (36-bin, default) inverted-drum LEGO sorter with +8° straight-back 120×74 mm chute and sealed near-hinged flap_1, 2 untouched V2 C-channels (C3+C4), Ø148×200 mm 30° single-piece support-free mini helical feeder, 6 mm clamped birch shelves, press-fit bin clips, coaxial NEMA 17 PG5 drive on a single central 2020 cross-beam, folded corrugated cardboard bins and 1x BTT SKR Pico" width="72%">
</p>

> **Status: parametric CAD v0.19 (pre-prototype).** Nothing has been built or physically tested yet. Browse the live [3D viewer](https://donmerendolo.github.io/tinysorter/viewer.html) (**`desktop_3lvl` · 36 bins, default** and `desktop_2lvl` · 24 bins), [interactive parts list](https://donmerendolo.github.io/tinysorter/bom.html) and [25 laser DXFs](https://donmerendolo.github.io/tinysorter/) (`14` + `11`, all birch `6 mm`, incl. kerf calibration coupons) on GitHub Pages.

## Why it exists

During a robotics season, prototyping and iterating on mechanisms and attachments constantly generates piles of mixed LEGO pieces. Sorting them as they pile up eats up valuable time the team could spend improving the robot.

`tinysorter` adapts [Sorter V2](https://github.com/basicallysource/sorter-v2) (by Basically Technologies LLC and its community contributors) to be smaller, cheaper and easier to maintain—without losing V2's reliable singulation. It is also a public experiment in multi-agent physical engineering: see the [methodology](docs/agents/methodology.md) for what AI agents get right, what humans have to catch, and what still needs a real prototype.

## The idea: rotate the bins, not the chute

<p align="center">
  <img src="docs/concepts/idea-tinysorter.png" alt="Hand-drawn concept sketch: rotating bin drum on a central shaft beside a fixed vertical drop chute with flaps and a wide bottom ring" width="60%">
</p>

*Original Spanish labels: "estructura de aluminio extruido" (extruded aluminum frame) · "piezas funcionales no son estructurales" (functional parts are not structural) · "compartimentos que se pueden quitar y diseño ergonómico" (removable ergonomic bins) · "nivel para piezas más grandes" (level for larger parts).*

Instead of spinning an active chute carrying servos, PCBs and flexing cables inside a fixed tower, **the passive bin drum rotates on a central 2020 aluminum shaft while everything electrical stays still**:

- Two untouched V2 80 mm C-channels (`C3 + C4`) fed by a **single-piece, support-free 3D-printed mini helical barrel** (`Ø148 × 200 mm` at `30°`, `1.27 L` to lip / `1.5 L` tumbling, `79T`/`20T` module-2 involute gear, lift-off on `3 × 608` bearings, flip-to-empty `45°` flight) singulate pieces—including straight Technic beams up to `1×15` (`119 × 8 × 7 mm`)—using only **4 motors** on **one `BTT SKR Pico`** running V2's RP2040 firmware natively.
- A **top coaxial `NEMA 17 PG5`** (`5.18:1` StepperOnline planetary gearbox) + flexible jaw coupler turns the `Ø380 mm` drum the shortest way round (continuous `360°`, no hard stop, no belt, no tensioner, no `AS5600`) on **`2 × 6204-ZZ`** bearings over a **single central `base_cross_beam`** (no redundant `+X` base cross-bar; `index_sensor` integrated into `bottom_bearing_housing`, zero `base_board`), carrying **`6 mm` birch shelves** clamped between underneath `Ø116 mm` printed hubs and top clamp rings (`6 × M5 × 20`) with press-fit `bin_clip` stops and smooth cardboard bin floors.
- A **`+8°` angled straight-back rectangular chute** (`120 × 74 → 70 × 74 → 50 × 74 mm`, 2-piece bolted shell `chute_top` + `chute_lower` on both presets, `0 mm²` unsupported overhang) places `100%` of `C4`'s real `44°` exit arc inside the shaft so `1×15` beams drop completely flat (`0°` tilt). Both near-hinged flaps seal their windows shut when closed (`flap_1`'s top tip shielded `2.26 mm` under `feeder_plate`); the lowest level has no flap (power-off fail-safe).
- Two desktop presets: **`desktop_3lvl` (default)** (`36` folded corrugated cardboard bins: `8 × 45°` + `12 × 30°` + `16 × 22.5°`, `511.5 × 395 × 776 mm`, `156.9 L`, `13.02 kg`) and **`desktop_2lvl`** (`24` bins: `8 × 45°` + `16 × 22.5°`, `511.5 × 395 × 660 mm`, `133.4 L`, `11.74 kg`), both using whole-mm straight-cut `2020` extrusion, stock `M3`/`M5`/`M8` fasteners (zero heat-set inserts, zero tapped aluminum, zero wood countersinks), an open `6 mm` `-X` electronics plate with a 4-board birch PSU cradle (zero zip ties, `psu_cuts == 0`), printed `switch_guard` and `buck_clip`, panel-mount `USB-C` D-type feedthrough, `WIRE_SLOT` outside the drum, `KCD1` `24 V` master switch, `24 → 6 V` servo buck, `PCA9685` (`3lvl` only), certified unmodified external `24 V 120 W` PSU, and an existing laptop beside the machine.

| | Sorter V2 | `tinysorter` `desktop_3lvl` (default) | `tinysorter` `desktop_2lvl` |
|---|---|---|---|
| What rotates | Active chute with servo, PCB & ribbon per layer | Passive bin drum only (zero wiring moves) | Passive bin drum only (zero wiring moves) |
| Footprint × height | Large floor-standing tower | **511.5 × 395 × 776 mm** (`156.9 L`) | **511.5 × 395 × 660 mm** (`133.4 L`) |
| Bins | 12–18 (1 layer) / 36–54 (3 layers) | **36** (cardboard, `0.44 / 0.30 / 0.22 L`) | **24** (cardboard, `0.50 / 0.30 L`) |
| Loading height | 1.13 m (1 layer) / 1.45 m (3 layers) | **650 mm** (mini-helical lip) | **534 mm** (mini-helical lip) |
| Empty mass / DXFs | Heavy floor frame | **13.02 kg** / **14** DXFs (`10 × 6 mm` birch) | **11.74 kg** / **11** DXFs (`8 × 6 mm` birch) |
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
| Latest session & all logs (`001–019`) | [Devlog 019 · CAD v0.19](docs/devlog/019-cad-v019-angled-chute-clean-c4-drop-6mm-shelves-clips-and-sealed-flap1.md) |
| Multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Reproducing the V2 audit & catalog benchmarks | [Reproducing the audit](docs/reproducing-audit.md) |

## License & attribution

Original `tinysorter` hardware designs, CAD outputs, images and docs are licensed under **CC BY-NC-SA 4.0**; original non-derived code in `cad/src/` and `cad/tests/` is **MIT** (see [`LICENSE`](LICENSE)).

Adapted from Sorter V2 by **Basically Technologies LLC** and community contributors. Intended for educational robotics, clubs and personal use; commercial BrickLink shops or paid sorting require a license from Basically Technologies LLC. See [`ATTRIBUTION.md`](ATTRIBUTION.md).
