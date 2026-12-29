# tinysorter CAD · Phase 1 Schematic (`v0.23`)

Parametric **Phase 1 schematic** 3D model of the desktop sorter, written in Python with `build123d`. It models ONLY functional envelopes, kinematics, translucent **`keepouts`**, and diagnostic **`flow_probes`**—zero fasteners, corner brackets, tabs/slots, bin clips, DXFs, or BOM.

> The complete previous Phase-3 detailed baseline (with fasteners, `6 mm` birch DXFs, cardboard flat patterns, `bom.html`, and `thumbs.py`) is permanently archived at git tag **`v0.19`**. All deferred Phase-2/3/4 items live in [`docs/backlog.md`](../docs/backlog.md).

Nothing has been built yet: every number here is calculated `[C]` on the envelopes or estimated `[E]`, none is measured `[M]`.

| | `desktop_3lvl` (default) | `desktop_2lvl` |
|---|---|---|
| Bins, from the top level down | 6 + 12 + 16 = 34 | 6 + 16 = 22 |
| Level 1 bin: `60°`, three front facets, payload `[C]` | 0.56 L | 0.63 L |
| Frame, width × depth | 500 × 395 mm | 500 × 395 mm |
| Over all, flaps closed | 500 × 395 × 768 mm | 500 × 395 × 651 mm |
| Top of the feeder plate / lip of the mini helix | 472 / 642 mm | 355 / 525 mm |
| Machine solids / overlay zones (`keepouts` + `flow_probes`) | 86 / 19 | 72 / 15 |
| Modeled envelope mass (excl. fasteners/brackets) | 10.20 kg | 9.18 kg |
| Chute cross-sections (inside, Y × X) | mouth 145 × 129 → throat 145 × 112 → shaft 145 × 72.5 → 70 × 72.5 → 50 × 72.5 mm | mouth 145 × 129 → throat 145 × 112 → shaft 145 × 72.5 → 50 mm |
| Largest ball through the chute (wide / lowest) | Ø64 / Ø40 mm | Ø64 / Ø40 mm |
| Straight-down vertical ball under `C4` rotor `[C]` | Ø79.1 mm | Ø79.1 mm |
| Yaw at which a flat part falls past `C4`, off the tangent at its exit: 1×15 beam / 5×11 frame `[C]` | −38°…+47° / −18°…+38° | −38°…+47° / −18°…+38° |
| Flat 1×15 beam in bin 1: least room at any yaw `0°…90°` / where it lands as it left `C4` / square across `[C]` | 8.1 / 4.0 / 6.1 mm | 8.1 / 4.0 / 6.1 mm |
| Chute turned about the drum axis / hole in the feeder plate | 23° / 129 × 145 mm, 186.7 cm² | 23° / 129 × 145 mm, 186.7 cm² |
| Mini helix: barrel / still in it up to the lip `[C]` | 215 mm / 1.49 L | 215 mm / 1.49 L |
| Travel on `C3` / `C4` `[C]` | 283° / 212° | 283° / 212° |
| Centre of gravity to the nearest tipping edge, drum empty `[C]` | 180.0 mm | 177.6 mm |
| Flaps: the Y-diverter `flap_1` (92° swing), and `flap_2` (52°) before the window of level 2 | 2 | 1 |

## What stands where

- **Frame.** A full-height post in every corner, whole `460 mm` beams along both long sides, and a rectangular feeder plate with at least `15 mm` of ply round the mouth. The outside of the mouth clears the `+Y` top beam by `5.7 mm` `[C]`. The `+X` side, where the chute stands, has no beam.
- **Two zones of the chute.** Over level 1, whose bins have low fronts, the chute reaches in to `x = 125 mm`. Below that shelf only the lips of the lower levels reach in; the shaft itself stays `6 mm` off the drum. The chute is turned by `23°`, where its shaft stays inside the frame (`0.3 mm`) and its mouth off the plate edge and the top beam.
- **Outer wall.** Vertical (`0°`) with one clean step. It goes straight down from the plate to just over the end of the open `flap_1`, steps out once by `12.7 mm` at `48°`, and is one flat plane from there to the lowest ramp: no taper at the foot, no notch, no cut corner at the plate. The step covers the open flap, so nothing falls straight past it. In Y the chute is straight from the plate to level 1 and narrows from level to level below `[C]`.
- **Y-diverter.** `flap_1` (`80 mm`) has its hinge right over the inner wall of the shaft (`x = 199 mm`). At rest it leans in at `48°` and sends everything out into the shaft for levels 2 and 3. Open, it leans out at `40°`, closes that shaft and sends everything into bin 1. In both positions its tip hides behind the end of a wall, with a slit of `2.1` / `2.2 mm`; a `Ø69.5` / `Ø78 mm` ball passes beside it, and `Ø64.3 mm` behind the closed `flap_2` `[C]`.
- **Way into bin 1.** The cheeks under the throat end `5.2 mm` inside the inner walls of the `60°` bin, `4 mm` over the turning bins, so what leaves them lands in bin 1 alone even if the drum stops `1.6°` off. A visor as part of the body covers the resting tip from below and keeps bouncing pieces over the bin `[C]`.
- **The worst way for a beam.** A flat `1×15` beam that keeps the angle at which it left `C4` (`21°` off square across), or lies square across, slides over the open flap and the lip to the floor of bin 1 without touching a cheek or a wall: `probe_beam_1x15_bin1` and `probe_beam_1x15_bin1_across` show where it ends. Once there it fits at every yaw `[C]`.
- **Wide mouth.** The wall towards the drum leans out from the throat at `48.2°` up to the plate; the other three go straight up. The exit of `C4` drops on both sides of the hinge of `flap_1` `[C]`.
- **Drive in the core.** The `PG5` hangs under the plate between the gantry beams (`7 mm` a side), over the coupler and the upper `6204`, and reaches `7` / `8 mm` down between the level-1 bins. The round neck of its turret clears them by `6.0 mm`, the wide head stays `17` / `16 mm` over them, and the upper journal clears the shelf by `15` / `20 mm` `[C]`. The plate has no hole over the axis.
- **Servos.** Both keep-outs are on the `-Y` side of the chute. `flap_1` turns by `92°`, too far for the linkage of `flap_2`, so its `MG995` sits right on the hinge.

## Quick start

Requires [`uv`](https://docs.astral.sh/uv/). It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad check-layout        # about 0.5 s, pure-Python geometry & clearance check (no OCCT)
uv run tinysorter-cad build               # both machines: GLB, viewer.html (387 KB), index.html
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
- `check-layout` gives `slack` as well: how far every number is from its limit, in mm, degrees or cm², rounded down to `0.01`. Below zero its check fails, so the smallest ones are where to look first; `0` is a limit that the design uses up.
- A failing overlap test prints each clash with its volume, centre and size.

## Viewer

Open `cad/out/viewer.html` (`387 KB`, single offline WebGL 2 file, no server or external assets).

- **Phase-1 overlay toggles:** `Keep-outs` (default **ON**: `psu`, `electronics`, `wiring`, `servos`, `bin_pullout`) and `Flow probes` (default **OFF**: `C4` `44°` exit arc, `1×15` beam at entry and in Bin 1 the two worst ways, `Ø64`/`Ø40` balls). Depth-sorted translucent rendering ensures overlays never occlude solid envelopes.
- **Controls:** `CATIA` (default) or `Standard` (trackpads); drum angle slider, helical angle slider (`−79:20` ratio), flap open buttons, specification tree search, and `?variant=`, `?view=`, `?angle=`, `?helix=`, `?flap=`, `?keepouts=0/1`, `?probes=0/1`, `?focus=` URL parameters.

## Tests (two-tier suite)

```bash
uv run pytest -q                  # warm default (~9 s): invariants + project checks
uv run pytest -q -m ""            # full release incl. GLB/viewer exports, snap & Node.js motion check
uv run pytest -q --cache-clear    # cold rebuild from scratch
uv run pytest -q --exact          # pure OCCT B-rep checks without Manifold prefilter
```

`uv run python scripts/check_nodev.py` checks the promise of a single runtime dependency: it makes a temporary environment with `build123d` alone, runs `check-layout`, `diff`, `inspect`, `build` and `report` there, sees `snap` refuse with a hint, and compares both pages and both GLBs byte by byte with `cad/out`. Run `build` first; it needs `uv`, and takes about a minute with a warm `uv` cache, more with the network.

- `tests/test_invariants.py` — project-agnostic invariants (zero overlaps, keep-out respect, continuous rotation sweeps, flap swings, bin slide-out, negative guardrails, viewer/export checks).
- `tests/test_project.py` — project-specific checks for `tinysorter`'s given rules ([ADR 0003](../docs/adr/0003-desktop-compact-architecture.md)) and testable consequences of discovered couplings ([`docs/design-couplings.md`](../docs/design-couplings.md)).

## Known limits

- **Flat drops are only geometry.** A `Ø79.1 mm` ball, a `1×15` beam over a span of `85°` and a flat `5×11` frame over `56°` find a way straight down past `C4` and through the hole with `1 mm` all round; in the throat they still fit flat up to `65°` and at any angle off square `[C]`. The spans were `116°` and `83°` in `v0.22`, whose mouth was `35 cm²` larger. Beams are never tipped in these checks, but real ones exit the `44°` notch **nose-first** and tip over the lip (validate in **B1**).
- **Tight by choice:** `0.3 mm` from the shaft to the edge of the frame, `0.3 mm` over a `64 mm` ball behind the closed `flap_2`, `0.3 mm` more than the `1 mm` that `flap_1` needs under the plate, `0.7 mm` more than the `5 mm` to the top beam and `1.0 mm` more than the `15 mm` border `[C]`.
- **The drum may stop up to `1.5°` off** before a piece could meet a wall of bin 1; a full step of the motor is `0.36°` `[C]`.
- **Thin spot:** the edge of the level-1 lip runs out to `0.5 mm` at its corners `[C]`; it needs a blunt edge before it is printed (Phase 3).
- **A quarter of the base ring of `C4` stands over the hole.** The plate has to carry it round the rest `[C]`; how both are joined is a Phase 3 question.
- **`flap_1` has no end stop.** The servo alone holds both positions; if it loses power the flap stays leaning the way it leans, but may sag past its position `[E]`.
- **Friction, bounce, and jams are not modelled.** Ball/beam checks prove geometric room along an assumed path.
- **Drum motor access and heat.** The `PG5` is enclosed by its turret and lies flush under the plate: fixing, cooling and removal are open until Phase 2 `[E]`.
- **Phase-1 exclusions:** fasteners, brackets, shelf stiffness/hubs, tabs/slots, bin clips, DXFs, and BOM are intentionally omitted here; retrieve them from git tag `v0.19` when advancing to Phases 2–3.
- **Downstream firmware reminders:** per-level bin 1 angles are `−7°`, `8°`, and `11.75°` (`−7°` and `11.75°` on two levels); index pulse sits at `60°`; real StepperOnline `PG5` ratio is `5.18:1` `[F]`.

The V2 channels come from Sorter V2 by Basically Technologies LLC and its contributors. See [ATTRIBUTION.md](../ATTRIBUTION.md).
