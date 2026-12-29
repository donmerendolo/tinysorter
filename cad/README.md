# tinysorter CAD · Phase 1 Schematic (`v0.24`)

Parametric **Phase 1 schematic** 3D model of the desktop sorter, written in Python with `build123d`. It models ONLY functional envelopes, kinematics, translucent **`keepouts`**, and diagnostic **`flow_probes`**—zero fasteners, corner brackets, tabs/slots, bin clips, DXFs, or BOM.

> The complete previous Phase-3 detailed baseline (with fasteners, `6 mm` birch DXFs, cardboard flat patterns, `bom.html`, and `thumbs.py`) is permanently archived at git tag **`v0.19`**. All deferred Phase-2/3/4 items live in [`docs/backlog.md`](../docs/backlog.md).

Nothing has been built yet: every number here is calculated `[C]` on the envelopes or estimated `[E]`, none is measured `[M]`.

| | `desktop_3lvl` (default) | `desktop_2lvl` |
|---|---|---|
| Bins, from the top level down | 8 + 12 + 16 = 36 | 8 + 16 = 24 |
| Drum / level 1 bin: `45°`, two front facets | Ø430 mm | Ø430 mm |
| Payload of a bin, by level from the top `[C]` | 0.63 / 0.41 / 0.31 L | 0.70 / 0.41 L |
| Frame, width × depth | 620 × 480 mm | 620 × 480 mm |
| Over all, flaps closed | 620 × 480 × 785 mm | 620 × 480 × 667 mm |
| Top of the feeder plate / lip of the mini helix | 487 / 659 mm | 369 / 541 mm |
| Machine solids / overlay zones (`keepouts` + `flow_probes`) | 88 / 19 | 74 / 15 |
| Modeled envelope mass (excl. fasteners/brackets) | 11.60 kg | 10.42 kg |
| Chute cross-sections (inside, Y × X) | mouth 150 × 158 → throat 150 × 137 → shaft 150 × 75 → 70 × 75 → 50 × 75 mm | mouth 150 × 158 → throat 150 × 137 → shaft 150 × 75 → 50 mm |
| Largest ball through the chute (wide / lowest) | Ø64 / Ø40 mm | Ø64 / Ø40 mm |
| Share of the mouth under `C4` / straight-down vertical ball beside its rotor `[C]` | 22.8 % / Ø121.3 mm | 22.8 % / Ø121.3 mm |
| Yaw at which a flat part falls past `C4`, off the tangent at its exit: 1×15 beam / 5×11 frame `[C]` | any / any | any / any |
| Flat 1×15 beam in bin 1: least room at any yaw `0°…90°` / where it lands as it left `C4` / square across `[C]` | 6.1 / 4.8 / 4.8 mm | 6.1 / 4.8 / 4.8 mm |
| Flat 5×7 frame in level 2 (`30°` bins): least room at any yaw `[C]` | 4.9 mm | no such level |
| Chute turned about the drum axis / hole in the feeder plate | 5° / 158 × 150 mm, 237.6 cm² | 5° / 158 × 150 mm, 237.6 cm² |
| Mini helix: barrel / still in it up to the lip `[C]` | 215 mm / 1.49 L | 215 mm / 1.49 L |
| Travel on `C3` / `C4` `[C]` | 290° / 245° | 290° / 245° |
| Torque margin of the drum drive, every bin full `[C]` | 4.15× | 5.01× |
| Centre of gravity to the nearest tipping edge, drum empty `[C]` | 214.4 mm | 212.4 mm |
| Flaps: the Y-diverter `flap_1` (92° swing), and `flap_2` (52°) before the window of level 2 | 2 | 1 |

## What stands where

- **Frame.** Deliberately spacious: a full-height post in every corner, whole `580 mm` beams along both long sides, and a rectangular feeder plate with at least `30 mm` of ply round the mouth. Mouth to `+Y` top beam `116 mm`, to the posts `118 mm`, channels to the plate edge `21 mm`, mini helix with motor and cradle `20.5 mm`, drum to the long beams `5 mm` in plan `[C]`. The `+X` side, where the chute stands, has no beam.
- **Laser beds.** The plate is `323` / `297 × 480 mm` in two halves, or four quarters of at most `323 × 240 mm`. A shelf in quarters of `90°` is `215 × 215 mm`, and those cuts run between bins of all three levels `[C]`.
- **Two zones of the chute.** Over level 1, whose bins have low fronts, the chute reaches in to `x = 137 mm`. Below that shelf only the lips of the lower levels reach in; the shaft itself stays `6 mm` off the drum, and `27 mm` inside the frame.
- **Outer wall.** One flat vertical plane (`0°`, no step) from the feeder plate to the lowest ramp, `3 mm` thick, inside and outside. In Y the chute is straight from the plate to level 1 and narrows from level to level below `[C]`.
- **Y-diverter.** `flap_1` (`94.8 mm`) has its hinge right over the inner wall of the shaft (`x = 224 mm`). At rest it leans in at `48°` and sends everything out into the shaft for levels 2 and 3. Open, it leans out at `40°`, closes that shaft and sends everything into bin 1. The slit at its tip is `2.1 mm` at rest, hidden behind the inner wall, and `1.2 mm` open, right before the flat outer wall; a `Ø72` / `Ø93 mm` ball passes beside it, and `Ø66.8 mm` behind the closed `flap_2` `[C]`.
- **`C4` off the mouth.** All of its `44°` exit is over the throat, inward of the hinge: what falls from it lands on the resting `flap_1`, or, with that open, on the end of the ramp or straight in bin 1. Nothing else on the plate stands over the hole `[C]`.
- **Way into bin 1.** The cheeks under the throat end `6.2 mm` inside the inner walls of the `45°` bin, `4 mm` over the turning bins, so what leaves them lands in bin 1 alone even if the drum stops `1.6°` off. They open upwards by `17°`, to the full `150 mm` of the throat, so that they leave no ledge under it. A visor as part of the body covers the resting tip from below and keeps bouncing pieces over the bin `[C]`.
- **The worst way for a beam.** A flat `1×15` beam that keeps the angle at which it left `C4` (`20°` off square across), or lies square across, gets over the lip to the floor of bin 1 without touching a cheek or a wall: `probe_beam_1x15_bin1` and `probe_beam_1x15_bin1_across` show where it ends. Once there it fits at every yaw `[C]`.
- **Motors of the channels.** On the V2 STLs the motor of a channel is outside its stator, `141.4 mm` from the axis and at `−46.6°` from the exit, on a bracket of `256 mm`. For `C4` that spot is over the mouth, so `C4_nema17` keeps the radius, for the stock gears, but stands at `+165°`: on the free side of the plate, `152 mm` from the mouth and near the electronics. `C3_nema17` hangs within `80 mm` of the axis of `C3`, between three columns at real V2 dovetail grooves. Both need a new bracket under `220 mm` (Phase 3). Stators and rotors stay as they are.
- **Drive over the core.** The `PG5` hangs under the plate between the gantry beams (`7 mm` a side) and ends `7` / `6 mm` over the level-1 bins; coupler and upper `6204` are in the hollow core under it. The round neck of the turret clears the bins by `6.0 mm`, its wide head stays `31` / `30 mm` over them, and the upper journal clears the shelf by `29` / `34 mm` `[C]`. The plate has no hole over the axis.
- **Electronics.** The bay is `45 × 120 × 263 mm`, in the corner at `−X` / `+Y`, `38 mm` off the drum, with the cable corridor right over it. Both are placed from the outer faces of the frame `[C]`.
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
- `check-layout` gives `slack` as well: how far every number is from its limit, in mm, degrees or cm², rounded down to `0.01`. Below zero its check fails, so the smallest ones are where to look first; `0` is a limit that the design uses up. `c4_mouth_blocked_pct` is the share of the mouth under `C4`, and `mini_helical_mm` the box round all of the helix, with motor and cradle.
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

- **Flat drops are only geometry.** A `Ø121.3 mm` ball, and a flat `1×15` beam or `5×11` frame turned any way, find a way straight down past `C4` and through the hole with `1 mm` all round, and lie in the throat any way as well `[C]`. Beams are never tipped in these checks, but real ones exit the `44°` notch **nose-first** and tip over the lip (validate in **B1**).
- **The open `flap_1` hides behind nothing.** Without a step in the outer wall its tip ends `1.2 mm` before that wall. No LEGO part passes so narrow a slit, but dust does, and a warped wall changes it: `tip_gap` is the number to set after the first print `[E]`.
- **Tight by choice:** `1.3 mm` from the inner end of the throat to the nearest piece that `C4` can drop, `0.4 mm` between `C4_nema17` and its stator, which follows from the stock radius, and `2 mm` at either end of a `1×15` beam that slides past the cheeks as it left `C4` `[C]`.
- **The drum may stop up to `1.6°` off** before a piece could meet a wall of bin 1; a full step of the motor is `0.36°` `[C]`.
- **Thin spot:** the edge of the level-1 lip runs out to `0.5 mm` at its corners `[C]`; it needs a blunt edge before it is printed (Phase 3).
- **Part of the base ring of `C4` stands over the hole**, on both sides of its exit. The plate has to carry it round the rest `[C]`; how both are joined is a Phase 3 question.
- **`flap_1` has no end stop.** The servo alone holds both positions; if it loses power the flap stays leaning the way it leans, but may sag past its position `[E]`.
- **Friction, bounce, and jams are not modelled.** Ball/beam checks prove geometric room along an assumed path.
- **Drum motor access and heat.** The `PG5` is enclosed by its turret and lies flush under the plate: fixing, cooling and removal are open until Phase 2 `[E]`.
- **Phase-1 exclusions:** fasteners, brackets, shelf stiffness/hubs, tabs/slots, bin clips, DXFs, and BOM are intentionally omitted here; retrieve them from git tag `v0.19` when advancing to Phases 2–3.
- **Downstream firmware reminders:** per-level bin 1 angles are `−17.5°`, `−10°`, and `−6.25°` (`−17.5°` and `−6.25°` on two levels); index pulse sits at `60°`; real StepperOnline `PG5` ratio is `5.18:1` `[F]`.

The V2 channels come from Sorter V2 by Basically Technologies LLC and its contributors. See [ATTRIBUTION.md](../ATTRIBUTION.md).
