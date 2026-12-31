# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

<p align="center">
  <img src="docs/images/tinysorter-v027.png" alt="tinysorter v0.27 Phase 1 schematic CAD — desktop 3-level (36-bin, default) inverted-drum LEGO sorter with compact 565x505 mm frame, aligned 0 deg chute widened to 84/60 mm on L2/L3, Ø430 mm drum, 8x45 deg Level-1 bins (42 mm fronts, 0.56/0.41/0.32 L drop-cone payload), radial +Y C4 at -75 deg, C4 motor tucked under C3 rim, asymmetric 277.1 cm2 mouth with 19.1% C4 blockage, Ø132.41 mm vertical ball drop, top-deck (-X,-Y) electronics enclosure, upright rear-left -X side PSU, upper optical homing sensor, and 215 mm mini helix (full Phase-3 baseline archived at git tag v0.19)" width="72%">
</p>

> **Status: parametric CAD v0.27 · Phase 1 schematic (pre-prototype).** Nothing has been built or physically tested yet. To prevent cognitive dilution across concept reviews, `v0.27` models ONLY functional envelopes, kinematics, translucent **`keepouts`**, and **`flow_probes`**—zero fasteners, brackets, tabs, clips, DXFs, or BOM. Explore the offline [3D viewer](https://donmerendolo.github.io/tinysorter/viewer.html) (**`desktop_3lvl` · 36 bins, default** and `desktop_2lvl` · 24 bins) with 1-click `Keep-outs` / `Flow probes` toggles, or experiment with earlier `v0.20–v0.21` straight-shaft layouts in the interactive [Layout Explorer](https://donmerendolo.github.io/tinysorter/layout-explorer.html). The complete previous Phase-3 detailed baseline (`25` laser DXFs + interactive BOM) is permanently archived at git tag **`v0.19`**.

## Why it exists

During a robotics season, prototyping and iterating on mechanisms and attachments constantly generates piles of mixed LEGO pieces. Sorting them as they pile up eats up valuable time the team could spend improving the robot.

`tinysorter` adapts [Sorter V2](https://github.com/basicallysource/sorter-v2) (by Basically Technologies LLC and its community contributors) to be smaller, cheaper and easier to maintain—without losing V2's reliable singulation. It is also a public experiment in multi-agent physical engineering: see the [methodology](docs/agents/methodology.md) for what AI agents get right, what humans have to catch, and what still needs a real prototype.

## The idea: rotate the bins, not the chute

<p align="center">
  <img src="docs/concepts/idea-tinysorter.png" alt="Hand-drawn concept sketch: rotating bin drum on a central shaft beside a fixed vertical drop chute with flaps and a wide bottom ring" width="60%">
</p>

*Original Spanish labels: "estructura de aluminio extruido" (extruded aluminum frame) · "piezas funcionales no son estructurales" (functional parts are not structural) · "compartimentos que se pueden quitar y diseño ergonómico" (removable ergonomic bins) · "nivel para piezas más grandes" (level for larger parts).*

Instead of spinning an active chute carrying servos, PCBs and flexing cables inside a fixed tower, **the passive bin drum rotates on a central 2020 aluminum shaft while everything electrical stays still**:

- Two untouched V2 80 mm C-channels (`C3 + C4`) fed by a **hollow `Ø148 × 215 mm` `30°` mini helical barrel envelope** (`1.49 L` to lip, smooth drive ring + pinion at `79:20` ratio, `3 × 608` rollers) singulate pieces—including straight Technic beams up to `1×15` (`119 × 8 × 7 mm`)—using **4 steppers** on **one `BTT SKR Pico`** running V2's RP2040 firmware natively. Compact `< 220 mm` motor brackets keep V2 `stator` and `rotor` STLs untouched (`C3_nema17` tucked under `C3` at `r = 55 mm`; `C4_nema17` tucked under `C3`'s rim at `+240°` / `141.4 mm`, `40.0 mm` below `C3_stator`, `100.6 mm` from the mouth).
- An **inverted core-mounted `NEMA 17 PG5`** (`5.18:1` StepperOnline planetary gearbox, **`4.18× / 5.39×`** dynamic torque margin) hangs directly beneath the flat `feeder_plate` (`22 mm` above the Level-1 bins; coupler and upper `6204` inside the hollow `Ø84 mm` core), turning the **`Ø430 mm` drum** continuously (`360°`, no hard stop, no belt, no tensioner, no `AS5600`) on **`2 × 6204`** bearing envelopes over a single central `base_cross_beam`, with plain `6 mm` shelf discs and flat wedge cardboard bin shells.
- **Compact `565 × 505 mm` frame** (`frame_x = (−240, 325)`, `frame_y = (−240, 265)`) with 4 standard corner posts, full `525 / 465 mm` perimeter beams (`21.0 mm` plate border, `>= 15.5 mm` channel & `15.7 mm` full-helix edge buffers), **top-deck `(−X, −Y)` electronics (`120 × 210 × 58 mm`, `1.46 L`, `41.1 mm` clear of helix + cradle; closed lid required in Phase 3)**, an **upright rear-left `−X` side PSU (`53.2 mm` off drum)**, and an **upper homing sensor** (`index_sensor` on `upper_mount`, `8.44 mm` off `bin_L1_1`, `60°` pulse unchanged) — leaving the lower half passive with zero bottom wiring. Houses an **aligned `0°` Y-diverter chute (`150 mm` throat, `80 mm` deep, widened `+20%` lower outlets: `84 mm` L2 / `60 mm` L3)** over **`8 × 45°` Level-1 bins** (`42 / 42 / 42 mm` fronts on `3lvl`, `48 / 48 mm` on `2lvl`; drop-zone cone payloads **`0.56 / 0.41 / 0.32 L`** & **`0.65 / 0.36 L`**, flat fills **`0.51 / 0.31 / 0.23 L`** & **`0.59 / 0.27 L`**). The outer back wall is **one continuous flat vertical plane (`0°`, `0 mm` step)** from `feeder_plate` to the lowest ramp. Flaring the intake asymmetrically on `−X` and `−Y` (`48.2°`) with a `10.0 mm` plate strip supporting `C4` on `+Y` expands the mouth to **`169.7 × 163.3 mm` (`277.1 cm²`)**, cuts `C4` blockage to **`19.1%`**, lifts straight-down drops to **`Ø132.41 mm`**, ejects CW-fed `1×15` beams **nose-first radially** (`12.34 mm` landing, `32.72 mm` cheek clearance), opens flat yaw spans past `C4` to **`180° / 180°`** (`1×15` / `5×11`, `90°` each way in the throat), and gives **`265.8°` (`C3`) / `255.0°` (`C4`)** channel travel. Flat `1×15` beams fit in Bin 1 at **every `0°–90°` angle (`6.05 mm` least room at `65°`)**, `5×7` frames fit even in Level 2 (`4.88 mm` least room, `16.5 mm` width margin in the `84 mm` outlet), and L1 cheek angular slack is **`1.60°`**. The lowest level has no flap (power-off fail-safe).
- Translucent Phase-1 overlays reserve **`keepouts`** (`electronics` on top-deck `−X,−Y` with a compact `24 × 16 mm` low-voltage `wiring` grommet `60.8 mm` off drum; unmodified `24 V 120 W` `psu` upright on rear-left `−X`, `53.2 mm` off drum, `psu_cuts == 0`; `servos` and `bin_pullout` on `−Y`) and visualize **`flow_probes`** (`C4` exit arc, `1×15` beam at entry and Bin 1, `Ø64`/`Ø40` balls) directly inside `viewer.html`. Phase-2/3 details are deferred to [`docs/backlog.md`](docs/backlog.md) (recoverable from tag `v0.19`).

| | Sorter V2 | `tinysorter` `desktop_3lvl` (default) | `tinysorter` `desktop_2lvl` |
|---|---|---|---|
| What rotates | Active chute with servo, PCB & ribbon per layer | Passive bin drum only (zero wiring moves) | Passive bin drum only (zero wiring moves) |
| Footprint × height | Large floor-standing tower | **565 × 505 × 815 mm** | **565 × 505 × 678 mm** |
| Bins | 12–18 (1 layer) / 36–54 (3 layers) | **36** (cardboard, `0.56 / 0.41 / 0.32 L` cone; `0.51 / 0.31 / 0.23 L` flat) | **24** (cardboard, `0.65 / 0.36 L` cone; `0.59 / 0.27 L` flat) |
| Loading height | 1.13 m (1 layer) / 1.45 m (3 layers) | **689 mm** (mini-helical lip) | **552 mm** (mini-helical lip) |
| Phase-1 solids / overlay zones | — | **88** / **19** (`11.64 kg` envelopes) | **74** / **15** (`10.36 kg` envelopes) |
| Computer | Dedicated Orange Pi 5 | Existing laptop beside machine | Existing laptop beside machine |

## Cost

Headline build-cost estimates are intentionally omitted until a physical prototype is built and real vendor pricing, shipping and laser-cutting costs are verified. For the Sorter V2 catalog cost audit and early order-of-magnitude methodology, see [document 01](docs/research/01-sorter-v2-audit.md) and [document 03](docs/research/03-inverted-drum-architecture-and-cost.md).

## Where to read more

| Topic | Document |
|---|---|
| CAD model, 3D viewer, `check-layout`, `inspect`, `snap`, `diff`, selective render & tests | [`cad/README.md`](cad/README.md) |
| Interactive 2D layout & chute-coupling playground | [`docs/tools/layout-explorer.html`](docs/tools/layout-explorer.html) ([live](https://donmerendolo.github.io/tinysorter/layout-explorer.html)) |
| Agent engineering rules, active phase & test contract | [`AGENTS.md`](AGENTS.md) |
| Given rules vs discovered design couplings (`v0.27`) | [Design couplings](docs/design-couplings.md) |
| Deferred Phase 2–4 ideas (`v0.19` archive reference) | [Deferred backlog](docs/backlog.md) |
| Active architecture (`desktop_3lvl` + `desktop_2lvl`) | [ADR 0003 · Desktop compact architecture](docs/adr/0003-desktop-compact-architecture.md) |
| Previous architecture (`v0.17`, superseded by ADR 0003) | [ADR 0002 · Inverted drum architecture](docs/adr/0002-inverted-drum-architecture.md) |
| Bench tests, kerf calibration & cut list | [Prototyping 01](docs/prototyping/01-v06-bench-tests-and-first-cuts.md) |
| Physics, sourcing & cost deep-dive | [03 · Architecture, physics and cost](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Real LEGO piece sizes & color contrast | [04 · Part distributions and bin sizing](docs/research/04-part-distributions-and-bin-sizing.md) |
| Desktop feasibility, V2 STL slicing & review audits | [05 · Desktop compact feasibility & review findings](docs/research/05-desktop-compact-feasibility-and-review-findings.md) |
| Multi-pass sorting cycles & bin architecture trade-offs | [06 · Multi-pass sorting cycles & bin trade-offs](docs/research/06-multi-pass-sorting-cycles-and-bin-architecture-tradeoffs.md) |
| Cross-dataset generalization (`SPIKE`, `FLL`, `Technic`, `System`) | [07 · Cross-dataset sorting generalization](docs/research/07-cross-dataset-sorting-generalization.md) |
| Latest session & all logs (`001–027`) | [Devlog 027 · CAD v0.27 wider 84/60 mm lower chute, top-deck electronics, −X side PSU & upper homing](docs/devlog/027-cad-v027-wider-lower-chute-top-deck-electronics-side-psu-and-upper-homing.md) |
| Multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Reproducing the V2 audit & catalog benchmarks | [Reproducing the audit](docs/reproducing-audit.md) |

## License & attribution

Original `tinysorter` hardware designs, CAD outputs, images and docs are licensed under **CC BY-NC-SA 4.0**; original non-derived code in `cad/src/` and `cad/tests/` is **MIT** (see [`LICENSE`](LICENSE)).

Adapted from Sorter V2 by **Basically Technologies LLC** and community contributors. Intended for educational robotics, clubs and personal use; commercial BrickLink shops or paid sorting require a license from Basically Technologies LLC. See [`ATTRIBUTION.md`](ATTRIBUTION.md).
