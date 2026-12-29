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
| Modeled envelope mass (excl. fasteners/brackets) | 10.14 kg | 9.13 kg |
| Chute cross-sections (inside) | 124 × 74 → 70 × 74 → 50 mm, tapering in depth to the last ramp | 124 × 74 → 50 mm, tapering in depth to the last ramp |
| Largest ball through the chute (wide / lowest) | Ø64 / Ø40 mm | Ø64 / Ø40 mm |
| Straight-down vertical ball under `C4` rotor `[C]` | Ø57.7 mm | Ø57.7 mm |
| Chute turned about the drum axis / hole in the feeder plate | 24° / 67 × 120 mm | 24° / 67 × 120 mm |
| Mini helix: barrel / still in it up to the lip `[C]` | 215 mm / 1.49 L | 215 mm / 1.49 L |
| Travel on `C3` / `C4` `[C]` | 285° / 204° | 285° / 204° |
| Centre of gravity to the nearest tipping edge, drum empty `[C]` | 162.7 mm | 165.5 mm |
| Flaps (near-hinged, sealing upper windows) | 2 | 1 |

## What stands where

- **Shifted post.** The `+Y` post on the chute side stands at `x = 105.5 mm`, `11.6 mm` off the drum and `50.2 mm` off the chute `[C]`. It ends under the `+Y` top beam (`480 mm`), which goes on `167 mm` beyond it over the chute; the base beam (`293 mm`) stops at it. The machine therefore tips over the slanted line between the two `+X` side feet, which `report` measures.
- **Corner chute.** Turned by `24°`, it passes `5.9 mm` under the inside of that beam `[C]`; at `25°` only `1.9 mm` would be left. Both servo keep-outs are on its `-Y` side. The outer wall is flat behind the flaps and leans in by `15°` under the lowest one.
- **Drive in the core.** The `PG5` hangs under the plate between the gantry beams (`7 mm` a side), over the coupler and the upper `6204`, in the hollow middle of the level-1 bins. The turret round them clears the turning bins by `6.0 mm` and the shelf by `51` / `57 mm` `[C]`. The plate has no hole over the axis, so the motor of `C4` stands right above it.

## Quick start

Requires [`uv`](https://docs.astral.sh/uv/). It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad check-layout        # < 0.2 s pure-Python geometry & clearance check (no OCCT)
uv run tinysorter-cad build               # both machines: GLB, viewer.html (386 KB), index.html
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
uv run tinysorter-cad inspect --clashes                            # machine vs. itself and keep-outs; the declared crossing is marked

uv run tinysorter-cad snap flap_panel_1 servo_1 --context chute_body --flap 1    # out/snap.png, about 30-60 kB
uv run tinysorter-cad snap chute --frame chute --view '-90,0' --section '100,300,0,200,0,480' --out cut.png

uv run tinysorter-cad check-layout > before.json                   # then edit params.py, and see what moved:
uv run tinysorter-cad diff --against before.json                   # or: diff BEFORE.json AFTER.json [--json], also for `report`

uv run ruff check src tests
```

- **Patterns** are globs for a whole label, kind or sub-assembly, or any part of one, in any case. `bin_L3_1` also finds `bin_L3_10` to `bin_L3_16`; `bin_L3_[1]` is that bin alone. A pattern that finds nothing is an error.
- `inspect` and `snap` share `--preset`, `--angle`, `--flap` and `--frame`. The drum angle defaults to `0`, as in the tests.
- `diff` and `inspect --clashes` exit with `0` whatever they find: read `changes` and `unexpected`.
- A failing overlap test prints each clash with its volume, centre and size.

## Viewer

Open `cad/out/viewer.html` (`386 KB`, single offline WebGL 2 file, no server or external assets).

- **Phase-1 overlay toggles:** `Keep-outs` (default **ON**: `psu`, `electronics`, `wiring`, `servos`, `bin_pullout`) and `Flow probes` (default **OFF**: `C4` `44°` exit arc, `1×15` beam at entry and Bin 1, `Ø64`/`Ø40` balls). Depth-sorted translucent rendering ensures overlays never occlude solid envelopes.
- **Controls:** `CATIA` (default) or `Standard` (trackpads); drum angle slider, helical angle slider (`−79:20` ratio), flap open buttons, specification tree search, and `?variant=`, `?view=`, `?angle=`, `?helix=`, `?flap=`, `?keepouts=0/1`, `?probes=0/1`, `?focus=` URL parameters.

## Tests (two-tier suite)

```bash
uv run pytest -q                  # warm default (~6 s): invariants + project checks
uv run pytest -q -m ""            # full release incl. GLB/viewer exports, snap & Node.js motion check
uv run pytest -q --cache-clear    # cold rebuild from scratch
uv run pytest -q --exact          # pure OCCT B-rep checks without Manifold prefilter
```

- `tests/test_invariants.py` — project-agnostic invariants (zero overlaps, keep-out respect, continuous rotation sweeps, flap swings, bin slide-out, negative guardrails, viewer/export checks).
- `tests/test_project.py` — project-specific checks for `tinysorter`'s given rules ([ADR 0003](../docs/adr/0003-desktop-compact-architecture.md)) and testable consequences of discovered couplings ([`docs/design-couplings.md`](../docs/design-couplings.md)).

## Known limits

- **`C4` bounds straight-down drops below the chute:** between its finned rotor and stator edge, only **~Ø57.7 mm** drops vertically `[C]` (vs `Ø64 mm` inside the chute below). The exit arc clears the edge of the hole towards the drum by `0.9 mm`, and a centered flat `1×15` probe clears its ends by `1.2 mm` `[C]` — real `1×15` beams exit `C4`'s `44°` notch **nose-first** (validate in **B1**).
- **Friction, bounce, and jams are not modelled.** Ball/beam checks prove geometric room along an assumed path.
- **Drum motor access and heat.** The `PG5` is enclosed by its turret and lies flush under the plate, with the `C4` motor `6 mm` above it: fixing, cooling and removal are open until Phase 2 `[E]`.
- **Phase-1 exclusions:** fasteners, brackets, shelf stiffness/hubs, tabs/slots, bin clips, DXFs, and BOM are intentionally omitted here; retrieve them from git tag `v0.19` when advancing to Phases 2–3.
- **Downstream firmware reminders:** per-level bin 1 angles are `1.5°`, `9°`, and `12.75°`; index pulse sits at `60°`; real StepperOnline `PG5` ratio is `5.18:1` `[F]`.

The V2 channels come from Sorter V2 by Basically Technologies LLC and its contributors. See [ATTRIBUTION.md](../ATTRIBUTION.md).
