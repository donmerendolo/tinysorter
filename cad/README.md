# tinysorter CAD · Phase 1 Schematic (`v0.21`)

Parametric **Phase 1 schematic** 3D model of the desktop sorter, written in Python with `build123d`. It models ONLY functional envelopes, kinematics, translucent **`keepouts`**, and diagnostic **`flow_probes`**—zero fasteners, corner brackets, tabs/slots, bin clips, DXFs, or BOM.

> The complete previous Phase-3 detailed baseline (with fasteners, `6 mm` birch DXFs, cardboard flat patterns, `bom.html`, and `thumbs.py`) is permanently archived at git tag **`v0.19`**. All deferred Phase-2/3/4 items live in [`docs/backlog.md`](../docs/backlog.md).

Nothing has been built yet: every number here is calculated `[C]` on the envelopes or estimated `[E]`, none is measured `[M]`.

| | `desktop_3lvl` (default) | `desktop_2lvl` |
|---|---|---|
| Bins, from the top level down | 8 + 12 + 16 = 36 | 8 + 16 = 24 |
| Frame, width × depth | 500 × 395 mm | 500 × 395 mm |
| Over all, flaps closed | 500 × 395 × 776 mm | 500 × 395 × 660 mm |
| Top of the feeder plate / lip of the mini helix | 480 / 650 mm | 364 / 534 mm |
| Machine solids / overlay zones (`keepouts` + `flow_probes`) | 89 / 18 | 75 / 14 |
| Modeled envelope mass (excl. fasteners/brackets) | 10.05 kg | 9.04 kg |
| Chute cross-sections (inside) | mouth 150 × 91 → 126 × 74 → 70 × 74 → 50 mm, tapering in depth to the last ramp | mouth 150 × 91 → 126 × 74 → 50 mm, tapering in depth to the last ramp |
| Largest ball through the chute (wide / lowest) | Ø64 / Ø40 mm | Ø64 / Ø40 mm |
| Straight-down vertical ball under `C4` rotor `[C]` | Ø68.3 mm | Ø68.3 mm |
| Chute turned about the drum axis / hole in the feeder plate | 26° / 91 × 150 mm with two cut corners, 127.5 cm² | 26° / 91 × 150 mm with two cut corners, 127.5 cm² |
| Mini helix: barrel / still in it up to the lip `[C]` | 215 mm / 1.49 L | 215 mm / 1.49 L |
| Travel on `C3` / `C4` `[C]` | 284° / 201° | 284° / 201° |
| Centre of gravity to the nearest tipping edge, drum empty `[C]` | 164.2 mm | 167.1 mm |
| Flaps (near-hinged, sealing upper windows) | 2 | 1 |

## What stands where

- **Shifted post.** The `+Y` post on the chute side stands at `x = 105.5 mm`, `11.6 mm` off the drum and `37.4 mm` off the mouth of the chute `[C]`. It is as tall as the other three, and both `+Y` beams (`293 mm` each) end at it, so no bar is over the corner of the chute. The machine tips over the slanted line between the two `+X` side feet, which `report` measures.
- **Corner chute.** Turned by `26°`, where the mouth is largest inside the unchanged `500 × 395 mm`. Both servo keep-outs are on its `-Y` side. The outer wall is flat behind the flaps and leans in by `15°` under the lowest one.
- **Wide mouth.** From just over the end of the open `flap_1` up to the plate (`32.6 mm`) the outer wall leans out by `24 mm` (`53.6°` from horizontal) and both sides by `12 mm` (`69.8°`) `[C]`. It is cut along the edges of the plate, which keeps `8 mm` round the hole and loses the dead corner beyond it. The side pockets begin behind the closed `flap_1` and have a wall of their own towards the drum; under the end of the open flap all walls are upright, so nothing gets past it.
- **Drive in the core.** The `PG5` hangs under the plate between the gantry beams (`7 mm` a side), over the coupler and the upper `6204`, in the hollow middle of the level-1 bins. The turret round them clears the turning bins by `6.0 mm` and the shelf by `51` / `57 mm` `[C]`. The plate has no hole over the axis, so the motor of `C4` stands right above it.

## Quick start

Requires [`uv`](https://docs.astral.sh/uv/). It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad check-layout        # < 0.2 s pure-Python geometry & clearance check (no OCCT)
uv run tinysorter-cad build               # both machines: GLB, viewer.html (389 KB), index.html
uv run tinysorter-cad build --step        # same plus STEP AP242
uv run tinysorter-cad render              # 7 PNG review & hero sheets (3 cores, mp_context="spawn")
uv run tinysorter-cad render --only hero  # selective fast render: hero | overview | chute | feeder
uv run tinysorter-cad report              # masses, inertia, motor & tipping margins, as JSON
```

Everything goes to `cad/out/`, which git ignores. `check-layout` and `diff` import zero CAD or NumPy libraries; `build`, `report` and `inspect` need only `build123d`; `render`, `snap`, `ruff` and the tests need the `dev` dependency group.

## Feedback while changing the model

```bash
uv run tinysorter-cad inspect --list                               # every solid: subassembly, label, kind, material
uv run tinysorter-cad inspect --bbox chute_body --frame chute      # boxes in mm, here in the frame of the chute
uv run tinysorter-cad inspect --clearance keepout_psu drum         # exact distance, closest pair and points
uv run tinysorter-cad inspect --clearance post drum --clearance post chute       # several pairs, one load of the kernel: a list
uv run tinysorter-cad inspect --clashes                            # machine vs. itself and keep-outs; the declared crossing is marked

uv run tinysorter-cad snap flap_1 keepout_servos --context chute_body --flap 1    # out/snap.png, about 30-60 kB
uv run tinysorter-cad snap chute --frame chute --view '-90,0' --section '100,300,0,200,0,480' --out cut.png

uv run tinysorter-cad check-layout > before.json                   # then edit params.py, and see what moved:
uv run tinysorter-cad diff --against before.json                   # or: diff BEFORE.json AFTER.json [--json], also for `report`

uv run ruff check src tests scripts
```

- **Patterns** are globs for a whole label, kind or group, or any part of one, in any case. Groups count at any depth: `level_1`, `bins`, `keepout_servos`, `c3`, `mini_helical`. `bin_L3_1` also finds `bin_L3_10` to `bin_L3_16`; `bin_L3_[1]` is that bin alone. A pattern that finds nothing is an error.
- `inspect` and `snap` share `--preset`, `--angle`, `--flap` and `--frame`. The drum angle defaults to `0`, as in the tests.
- `diff` and `inspect --clashes` exit with `0` whatever they find: read `changes` and `unexpected`.
- `diff` matches machines by `variant` and `2020` cuts by `part` and `mm`, so one new length is one line.
- `check-layout` also gives `travel_deg` and `barrel_to_c3_rim_mm`, the least distance from the turning barrel to the rim of `C3`.
- A failing overlap test prints each clash with its volume, centre and size.

## Viewer

Open `cad/out/viewer.html` (`389 KB`, single offline WebGL 2 file, no server or external assets).

- **Phase-1 overlay toggles:** `Keep-outs` (default **ON**: `psu`, `electronics`, `wiring`, `servos`, `bin_pullout`) and `Flow probes` (default **OFF**: `C4` `44°` exit arc, `1×15` beam at entry and Bin 1, `Ø64`/`Ø40` balls). Depth-sorted translucent rendering ensures overlays never occlude solid envelopes.
- **Controls:** `CATIA` (default) or `Standard` (trackpads); drum angle slider, helical angle slider (`−79:20` ratio), flap open buttons, specification tree search, and `?variant=`, `?view=`, `?angle=`, `?helix=`, `?flap=`, `?keepouts=0/1`, `?probes=0/1`, `?focus=` URL parameters.

## Tests (two-tier suite)

```bash
uv run pytest -q                  # warm default (~6 s): invariants + project checks
uv run pytest -q -m ""            # full release incl. GLB/viewer exports, snap & Node.js motion check
uv run pytest -q --cache-clear    # cold rebuild from scratch
uv run pytest -q --exact          # pure OCCT B-rep checks without Manifold prefilter
```

`uv run python scripts/check_nodev.py` checks the promise of a single runtime dependency: it makes a temporary environment with `build123d` alone, runs `check-layout`, `diff`, `inspect`, `build` and `report` there, sees `snap` refuse with a hint, and compares both pages and both GLBs byte by byte with `cad/out`. Run `build` first; it needs `uv`, and takes about a minute with a warm `uv` cache, more with the network.

- `tests/test_invariants.py` — project-agnostic invariants (zero overlaps, keep-out respect, continuous rotation sweeps, flap swings, bin slide-out, negative guardrails, viewer/export checks).
- `tests/test_project.py` — project-specific checks for `tinysorter`'s given rules ([ADR 0003](../docs/adr/0003-desktop-compact-architecture.md)) and testable consequences of discovered couplings ([`docs/design-couplings.md`](../docs/design-couplings.md)).

## Known limits

- **`C4` no longer bounds the chute, on paper:** past its finned rotor and stator a **Ø68.3 mm** ball drops straight down, against `Ø64 mm` in the chute below `[C]`. The exit arc clears the edge of the hole by `5.9 mm`, and a flat `1×15` beam falls clear of `C4` with `6.1 mm` at its nearer end and `4.2 mm` at each end in the shaft `[C]`. Real `1×15` beams exit the `44°` notch **nose-first** (validate in **B1**).
- **The plate reaches freely over the chute corner.** No beam holds it between the shifted post and the `+X -Y` post, and only `8 mm` of ply is left round the mouth: how the chute, which hangs there, stiffens it is a Phase 3 question `[E]`.
- **Travel on `C4` is `201°`,** just over the `200°` that the layout check asks for `[C]`.
- **Friction, bounce, and jams are not modelled.** Ball/beam checks prove geometric room along an assumed path.
- **Drum motor access and heat.** The `PG5` is enclosed by its turret and lies flush under the plate, with the `C4` motor `6 mm` above it: fixing, cooling and removal are open until Phase 2 `[E]`.
- **Phase-1 exclusions:** fasteners, brackets, shelf stiffness/hubs, tabs/slots, bin clips, DXFs, and BOM are intentionally omitted here; retrieve them from git tag `v0.19` when advancing to Phases 2–3.
- **Downstream firmware reminders:** per-level bin 1 angles are `3.5°`, `11°`, and `14.75°`; index pulse sits at `60°`; real StepperOnline `PG5` ratio is `5.18:1` `[F]`.

The V2 channels come from Sorter V2 by Basically Technologies LLC and its contributors. See [ATTRIBUTION.md](../ATTRIBUTION.md).
