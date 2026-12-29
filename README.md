# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

<p align="center">
  <img src="docs/images/tinysorter-v022.png" alt="tinysorter v0.22 Phase 1 schematic CAD — desktop 3-level (36-bin, default) inverted-drum LEGO sorter with L1-overlapping +19.5 deg Y-diverter chute, 222.1 cm2 flared mouth, 4 standard corner posts, inverted core-mounted PG5, 215 mm mini helix and 18 mm lower profile (full Phase-3 baseline archived at git tag v0.19)" width="72%">
</p>

> **Status: parametric CAD v0.22 · Phase 1 schematic (pre-prototype).** Nothing has been built or physically tested yet. To prevent cognitive dilution across concept reviews, `v0.22` models ONLY functional envelopes, kinematics, translucent **`keepouts`**, and **`flow_probes`**—zero fasteners, brackets, tabs, clips, DXFs, or BOM. Explore the `389 KB` offline [3D viewer](https://donmerendolo.github.io/tinysorter/viewer.html) (**`desktop_3lvl` · 36 bins, default** and `desktop_2lvl` · 24 bins) with 1-click `Keep-outs` / `Flow probes` toggles, or experiment with earlier `v0.20–v0.21` straight-shaft layouts in the interactive [Layout Explorer](https://donmerendolo.github.io/tinysorter/layout-explorer.html). The complete previous Phase-3 detailed baseline (`25` laser DXFs + interactive BOM) is permanently archived at git tag **`v0.19`**.

## Why it exists

During a robotics season, prototyping and iterating on mechanisms and attachments constantly generates piles of mixed LEGO pieces. Sorting them as they pile up eats up valuable time the team could spend improving the robot.

`tinysorter` adapts [Sorter V2](https://github.com/basicallysource/sorter-v2) (by Basically Technologies LLC and its community contributors) to be smaller, cheaper and easier to maintain—without losing V2's reliable singulation. It is also a public experiment in multi-agent physical engineering: see the [methodology](docs/agents/methodology.md) for what AI agents get right, what humans have to catch, and what still needs a real prototype.

## The idea: rotate the bins, not the chute

<p align="center">
  <img src="docs/concepts/idea-tinysorter.png" alt="Hand-drawn concept sketch: rotating bin drum on a central shaft beside a fixed vertical drop chute with flaps and a wide bottom ring" width="60%">
</p>

*Original Spanish labels: "estructura de aluminio extruido" (extruded aluminum frame) · "piezas funcionales no son estructurales" (functional parts are not structural) · "compartimentos que se pueden quitar y diseño ergonómico" (removable ergonomic bins) · "nivel para piezas más grandes" (level for larger parts).*

Instead of spinning an active chute carrying servos, PCBs and flexing cables inside a fixed tower, **the passive bin drum rotates on a central 2020 aluminum shaft while everything electrical stays still**:

- Two untouched V2 80 mm C-channels (`C3 + C4`) fed by a **hollow `Ø148 × 215 mm` `30°` mini helical barrel envelope** (`1.49 L` to lip, parallel to the back edge, smooth drive ring + pinion at `79:20` ratio, `3 × 608` rollers) singulate pieces—including straight Technic beams up to `1×15` (`119 × 8 × 7 mm`)—using **4 steppers** on **one `BTT SKR Pico`** running V2's RP2040 firmware natively.
- An **inverted core-mounted `NEMA 17 PG5`** (`5.18:1` StepperOnline planetary gearbox) hangs directly beneath the flat `feeder_plate` (freeing `(0, 0)` on top for `C4`'s motor), dipping `17 mm` inside the hollow `Ø84 mm` drum core and turning the `Ø380 mm` drum continuously (`360°`, no hard stop, no belt, no tensioner, no `AS5600`) on **`2 × 6204`** bearing envelopes over a single central `base_cross_beam`, with plain `6 mm` shelf discs and flat wedge cardboard bin shells.
- **All 4 standard corner posts & full `460 mm` perimeter beams** frame a **`+19.5°` L1-overlapping Y-diverter chute** (`flap_1` hinged at `x = 199 mm`, `48°` rest / `42°` open, `90°` swing, `Ø68 mm` passage both ways, `2.0 / 2.2 mm` shielded slits; lower shaft `126 × 74 → 70 × 74 → 50 mm` with `15°` lower taper). Flaring all four walls above the throat creates a **`138 × 164 mm` (`222.1 cm²`, `48.2°`) mouth** with `15 mm` solid plate border—cutting machine height **`−18 mm`**, lifting straight-down drops to **`Ø90.4 mm`**, widening flat yaw spans to **`116°` (`1×15`)** and **`83°` (`5×11`)**, keeping `36.2 mm` exit-arc margin, and lifting `C4` travel to **`215°`**. The lowest level has no flap (power-off fail-safe).
- Translucent Phase-1 overlays reserve **`keepouts`** (`psu`, `electronics`, `wiring`, `servos`, `bin_pullout`; unmodified `24 V 120 W` PSU kept sacred with `psu_cuts == 0`) and visualize **`flow_probes`** (`C4` exit arc, `1×15` beam at entry and Bin 1, `Ø64`/`Ø40` balls) directly inside `viewer.html`. Phase-2/3 details are deferred to [`docs/backlog.md`](docs/backlog.md) (recoverable from tag `v0.19`).

| | Sorter V2 | `tinysorter` `desktop_3lvl` (default) | `tinysorter` `desktop_2lvl` |
|---|---|---|---|
| What rotates | Active chute with servo, PCB & ribbon per layer | Passive bin drum only (zero wiring moves) | Passive bin drum only (zero wiring moves) |
| Footprint × height | Large floor-standing tower | **500 × 395 × 758 mm** | **500 × 395 × 642 mm** |
| Bins | 12–18 (1 layer) / 36–54 (3 layers) | **36** (cardboard, `0.43 / 0.30 / 0.22 L`) | **24** (cardboard, `0.50 / 0.30 L`) |
| Loading height | 1.13 m (1 layer) / 1.45 m (3 layers) | **632 mm** (mini-helical lip) | **516 mm** (mini-helical lip) |
| Phase-1 solids / overlay zones | — | **88** / **18** (`10.10 kg` envelopes) | **74** / **14** (`9.09 kg` envelopes) |
| Computer | Dedicated Orange Pi 5 | Existing laptop beside machine | Existing laptop beside machine |

## Cost

Headline build-cost estimates are intentionally omitted until a physical prototype is built and real vendor pricing, shipping and laser-cutting costs are verified. For the Sorter V2 catalog cost audit and early order-of-magnitude methodology, see [document 01](docs/research/01-sorter-v2-audit.md) and [document 03](docs/research/03-inverted-drum-architecture-and-cost.md).

## Where to read more

| Topic | Document |
|---|---|
| CAD model, 3D viewer, `check-layout`, `inspect`, `snap`, `diff`, selective render & tests | [`cad/README.md`](cad/README.md) |
| Interactive 2D layout & chute-coupling playground | [`docs/tools/layout-explorer.html`](docs/tools/layout-explorer.html) ([live](https://donmerendolo.github.io/tinysorter/layout-explorer.html)) |
| Agent engineering rules, active phase & test contract | [`AGENTS.md`](AGENTS.md) |
| Given rules vs discovered design couplings (`v0.22`) | [Design couplings](docs/design-couplings.md) |
| Deferred Phase 2–4 ideas (`v0.19` archive reference) | [Deferred backlog](docs/backlog.md) |
| Active architecture (`desktop_3lvl` + `desktop_2lvl`) | [ADR 0003 · Desktop compact architecture](docs/adr/0003-desktop-compact-architecture.md) |
| Previous architecture (`v0.17`, superseded by ADR 0003) | [ADR 0002 · Inverted drum architecture](docs/adr/0002-inverted-drum-architecture.md) |
| Bench tests, kerf calibration & cut list | [Prototyping 01](docs/prototyping/01-v06-bench-tests-and-first-cuts.md) |
| Physics, sourcing & cost deep-dive | [03 · Architecture, physics and cost](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Real LEGO piece sizes & color contrast | [04 · Part distributions and bin sizing](docs/research/04-part-distributions-and-bin-sizing.md) |
| Desktop feasibility, V2 STL slicing & review audits | [05 · Desktop compact feasibility & review findings](docs/research/05-desktop-compact-feasibility-and-review-findings.md) |
| Latest session & all logs (`001–022`) | [Devlog 022 · CAD v0.22 L1-overlapping Y-diverter & 222 cm² mouth](docs/devlog/022-cad-v022-l1-overlapping-y-diverter-and-wide-mouth.md) |
| Multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Reproducing the V2 audit & catalog benchmarks | [Reproducing the audit](docs/reproducing-audit.md) |

## License & attribution

Original `tinysorter` hardware designs, CAD outputs, images and docs are licensed under **CC BY-NC-SA 4.0**; original non-derived code in `cad/src/` and `cad/tests/` is **MIT** (see [`LICENSE`](LICENSE)).

Adapted from Sorter V2 by **Basically Technologies LLC** and community contributors. Intended for educational robotics, clubs and personal use; commercial BrickLink shops or paid sorting require a license from Basically Technologies LLC. See [`ATTRIBUTION.md`](ATTRIBUTION.md).
