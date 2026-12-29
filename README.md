# tinysorter

**A smaller, lower-cost LEGO sorting machine for educational robotics, school clubs and hobbyists.**

<p align="center">
  <img src="docs/images/tinysorter-v023.png" alt="tinysorter v0.23 Phase 1 schematic CAD — desktop 3-level (34-bin, default) inverted-drum LEGO sorter with 6x60 deg Level-1 bins, +23 deg widened 145 mm Y-diverter chute, vertical single-step outer back wall, 186.7 cm2 rectangular mouth, 4 standard corner posts, inverted core-mounted PG5, 215 mm mini helix and all-angle 1x15 beam proof (full Phase-3 baseline archived at git tag v0.19)" width="72%">
</p>

> **Status: parametric CAD v0.23 · Phase 1 schematic (pre-prototype).** Nothing has been built or physically tested yet. To prevent cognitive dilution across concept reviews, `v0.23` models ONLY functional envelopes, kinematics, translucent **`keepouts`**, and **`flow_probes`**—zero fasteners, brackets, tabs, clips, DXFs, or BOM. Explore the `387 KB` offline [3D viewer](https://donmerendolo.github.io/tinysorter/viewer.html) (**`desktop_3lvl` · 34 bins, default** and `desktop_2lvl` · 22 bins) with 1-click `Keep-outs` / `Flow probes` toggles, or experiment with earlier `v0.20–v0.21` straight-shaft layouts in the interactive [Layout Explorer](https://donmerendolo.github.io/tinysorter/layout-explorer.html). The complete previous Phase-3 detailed baseline (`25` laser DXFs + interactive BOM) is permanently archived at git tag **`v0.19`**.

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
- **All 4 standard corner posts & full `460 mm` perimeter beams** frame a **`+23°` widened (`145 mm`) Y-diverter chute** over **`6 × 60°` Level-1 bins** (`flap_1` `80 mm`, hinged at `x = 199 mm`, `48°` rest / `40°` open, `92°` swing, `Ø69.5 / Ø78.2 mm` passage, `2.05 / 2.22 mm` shielded slits; lower shaft `145 × 72.5 → 70 × 72.5 → 50 mm`). The outer back wall is **vertical (`0°`) with one clean `12.7 mm` step** (no lower `15°` taper, no concave V-notch). A **`129 × 145 mm` (`186.7 cm²`) rectangular mouth** (`16.0 mm` plate border) keeps straight-down drops at **`Ø79.1 mm`**, flat yaw spans past `C4` at **`85°` (`1×15`) / `56°` (`5×11`)** (`65°` / `90°` in throat), and `C4` travel at **`212°`**. Switching Level 1 to `6 × 60°` eliminates `v0.22`'s `60°–80°` `1×15` dead zone: flat `1×15` beams fit in Bin 1 at **every `0°–90°` angle (`8.1 mm` least room)**, drop continuously without turning at `C4`'s exit tangent (`4.0 mm`) and pure crosswise (`6.1 mm`), and raise L1 cheek angular slack to **`1.62°`**. The lowest level has no flap (power-off fail-safe).
- Translucent Phase-1 overlays reserve **`keepouts`** (`psu`, `electronics`, `wiring`, `servos`, `bin_pullout`; unmodified `24 V 120 W` PSU kept sacred with `psu_cuts == 0`) and visualize **`flow_probes`** (`C4` exit arc, `1×15` beam at entry and Bin 1, `Ø64`/`Ø40` balls) directly inside `viewer.html`. Phase-2/3 details are deferred to [`docs/backlog.md`](docs/backlog.md) (recoverable from tag `v0.19`).

| | Sorter V2 | `tinysorter` `desktop_3lvl` (default) | `tinysorter` `desktop_2lvl` |
|---|---|---|---|
| What rotates | Active chute with servo, PCB & ribbon per layer | Passive bin drum only (zero wiring moves) | Passive bin drum only (zero wiring moves) |
| Footprint × height | Large floor-standing tower | **500 × 395 × 768 mm** | **500 × 395 × 651 mm** |
| Bins | 12–18 (1 layer) / 36–54 (3 layers) | **34** (cardboard, `0.56 / 0.30 / 0.22 L`) | **22** (cardboard, `0.63 / 0.30 L`) |
| Loading height | 1.13 m (1 layer) / 1.45 m (3 layers) | **642 mm** (mini-helical lip) | **525 mm** (mini-helical lip) |
| Phase-1 solids / overlay zones | — | **86** / **19** (`10.20 kg` envelopes) | **72** / **15** (`9.18 kg` envelopes) |
| Computer | Dedicated Orange Pi 5 | Existing laptop beside machine | Existing laptop beside machine |

## Cost

Headline build-cost estimates are intentionally omitted until a physical prototype is built and real vendor pricing, shipping and laser-cutting costs are verified. For the Sorter V2 catalog cost audit and early order-of-magnitude methodology, see [document 01](docs/research/01-sorter-v2-audit.md) and [document 03](docs/research/03-inverted-drum-architecture-and-cost.md).

## Where to read more

| Topic | Document |
|---|---|
| CAD model, 3D viewer, `check-layout`, `inspect`, `snap`, `diff`, selective render & tests | [`cad/README.md`](cad/README.md) |
| Interactive 2D layout & chute-coupling playground | [`docs/tools/layout-explorer.html`](docs/tools/layout-explorer.html) ([live](https://donmerendolo.github.io/tinysorter/layout-explorer.html)) |
| Agent engineering rules, active phase & test contract | [`AGENTS.md`](AGENTS.md) |
| Given rules vs discovered design couplings (`v0.23`) | [Design couplings](docs/design-couplings.md) |
| Deferred Phase 2–4 ideas (`v0.19` archive reference) | [Deferred backlog](docs/backlog.md) |
| Active architecture (`desktop_3lvl` + `desktop_2lvl`) | [ADR 0003 · Desktop compact architecture](docs/adr/0003-desktop-compact-architecture.md) |
| Previous architecture (`v0.17`, superseded by ADR 0003) | [ADR 0002 · Inverted drum architecture](docs/adr/0002-inverted-drum-architecture.md) |
| Bench tests, kerf calibration & cut list | [Prototyping 01](docs/prototyping/01-v06-bench-tests-and-first-cuts.md) |
| Physics, sourcing & cost deep-dive | [03 · Architecture, physics and cost](docs/research/03-inverted-drum-architecture-and-cost.md) |
| Real LEGO piece sizes & color contrast | [04 · Part distributions and bin sizing](docs/research/04-part-distributions-and-bin-sizing.md) |
| Desktop feasibility, V2 STL slicing & review audits | [05 · Desktop compact feasibility & review findings](docs/research/05-desktop-compact-feasibility-and-review-findings.md) |
| Latest session & all logs (`001–023`) | [Devlog 023 · CAD v0.23 6×60° L1, vertical back wall & all-angle 1×15 proof](docs/devlog/023-cad-v023-6bin-l1-vertical-back-chute-and-1x15-proof.md) |
| Multi-agent engineering experiment | [Methodology](docs/agents/methodology.md) |
| Reproducing the V2 audit & catalog benchmarks | [Reproducing the audit](docs/reproducing-audit.md) |

## License & attribution

Original `tinysorter` hardware designs, CAD outputs, images and docs are licensed under **CC BY-NC-SA 4.0**; original non-derived code in `cad/src/` and `cad/tests/` is **MIT** (see [`LICENSE`](LICENSE)).

Adapted from Sorter V2 by **Basically Technologies LLC** and community contributors. Intended for educational robotics, clubs and personal use; commercial BrickLink shops or paid sorting require a license from Basically Technologies LLC. See [`ATTRIBUTION.md`](ATTRIBUTION.md).
