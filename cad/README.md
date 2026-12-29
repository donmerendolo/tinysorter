# tinysorter CAD · Phase 1 Schematic (`v0.20`)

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
| Modeled envelope mass (excl. fasteners/brackets) | 10.08 kg | 9.07 kg |
| Chute cross-sections (inside) | 120 × 74 → 70 × 74 → 50 × 74 mm | 120 × 74 → 50 × 74 mm |
| Largest ball through the chute (wide / lowest) | Ø64 / Ø40 mm | Ø64 / Ø40 mm |
| Straight-down vertical ball under `C4` rotor `[C]` | Ø51.6 mm | Ø51.6 mm |
| Flaps (near-hinged, sealing upper windows) | 2 | 1 |

## Quick start

Requires [`uv`](https://docs.astral.sh/uv/). It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad check-layout        # < 0.2 s pure-Python geometry & clearance check (no OCCT)
uv run tinysorter-cad build               # both machines: GLB, viewer.html (380 KB), index.html
uv run tinysorter-cad build --step        # same plus STEP AP242
uv run tinysorter-cad render              # 7 PNG review & hero sheets (3 cores, mp_context="spawn")
uv run tinysorter-cad render --only hero  # selective fast render: hero | overview | chute | feeder
uv run tinysorter-cad report              # masses, inertia, motor & tipping margins, as JSON
```

Everything goes to `cad/out/`, which git ignores. `check-layout` imports zero CAD or NumPy libraries; `build` and `report` need only `build123d`; `render` and the tests need the `dev` dependency group.

## Viewer

Open `cad/out/viewer.html` (`380 KB`, single offline WebGL 2 file, no server or external assets).

- **Phase-1 overlay toggles:** `Keep-outs` (default **ON**: `psu`, `electronics`, `wiring`, `servos`, `bin_pullout`) and `Flow probes` (default **OFF**: `C4` `44°` exit arc, `1×15` beam at entry and Bin 1, `Ø64`/`Ø40` balls). Depth-sorted translucent rendering ensures overlays never occlude solid envelopes.
- **Controls:** `CATIA` (default) or `Standard` (trackpads); drum angle slider, helical angle slider (`−79:20` ratio), flap open buttons, specification tree search, and `?variant=`, `?view=`, `?angle=`, `?helix=`, `?flap=`, `?keepouts=0/1`, `?probes=0/1`, `?focus=` URL parameters.

## Tests (two-tier suite)

```bash
uv run pytest -q                  # warm default (~4.6 s): invariants + project checks
uv run pytest -q -m ""            # full release incl. GLB/viewer exports & Node.js motion check
uv run pytest -q --cache-clear    # cold rebuild from scratch
uv run pytest -q --exact          # pure OCCT B-rep checks without Manifold prefilter
```

- `tests/test_invariants.py` — project-agnostic invariants (zero overlaps, keep-out respect, continuous rotation sweeps, flap swings, bin slide-out, negative guardrails, viewer/export checks).
- `tests/test_project.py` — project-specific checks for `tinysorter`'s given rules ([ADR 0003](../docs/adr/0003-desktop-compact-architecture.md)) and testable consequences of discovered couplings ([`docs/design-couplings.md`](../docs/design-couplings.md)).

## Known limits

- **`C4` bounds straight-down drops below the chute:** between its finned rotor and stator edge, only **~Ø51.6 mm** drops vertically `[C]` (vs `Ø64 mm` inside the chute below). Moreover, `detail_chute` probe visuals show `C4`'s stator rim overhanging the top-right corner of the `67 × 116 mm` hole relative to a centered `1×15` probe — real `1×15` beams exit `C4`'s `44°` notch **nose-first** (validate in **B1**).
- **Friction, bounce, and jams are not modelled.** Ball/beam checks prove geometric room along an assumed path.
- **Phase-1 exclusions:** fasteners, brackets, shelf stiffness/hubs, tabs/slots, bin clips, DXFs, and BOM are intentionally omitted here; retrieve them from git tag `v0.19` when advancing to Phases 2–3.
- **Downstream firmware reminders:** per-level bin 1 angles are `−14.5°`, `−7°`, and `−3.25°`; index pulse sits at `60°`; real StepperOnline `PG5` ratio is `5.18:1` `[F]`.

The V2 channels come from Sorter V2 by Basically Technologies LLC and its contributors. See [ATTRIBUTION.md](../ATTRIBUTION.md).
