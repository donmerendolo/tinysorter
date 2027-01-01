# tinysorter CAD · Phase 2 bench fabrication (`v0.31.0`)

The B1/B2 feeder adds printed drive mounts, a geared barrel, bearing seats and interlocking birch panels to the schematic desktop sorter. The chute adds bonded printed sections, pivot shafts, travel stops and a slotted servo mount. The frame, drum, keep-outs and flow probes retain their Phase 1 scope. The model omits fastening hardware, full-machine fabrication files and a bill of materials.

**Feeder bench (`B1/B2`) ready for prototype review.** Real V2 STL measurements show `stator-323b2d1f94a5.stl` opens only at `224°–264°` (`−69°..−29°` from exit) and the stock `input-gear` spans `9.5–30.352 mm` above the channel base, fixing `MOTOR_FACE = 34.752 mm`. Both two-piece printable brackets (`<= 215 mm`, `0 mm²` overhang) route through that cutout: `C3` uses `(−46.0°, 0.0°)` and `C4` uses `(−53.0°, −17.0°)` (`2.38 mm` idler-to-boss clearance, `2.02 mm` motor-to-stator clearance, `5.25 mm` vertical clearance below `C3_stator` at `80 mm` drop and `25.25 mm` at `100 mm`). The raised `C4` motor corner projects `6.87 mm` (`51.0 mm²`, `0.18%`) over the empty far `−X` corner of the plate opening at `z = 34.75–74.75 mm`, staying `51.3 mm` clear of `exit_arc`, `63.4 mm` clear of `vertical_ball`, and `>= 7.7 mm` clear of flat `1×15` beam drops `[C]`.

> The complete previous Phase-3 detailed baseline (with fasteners, `6 mm` birch DXFs, cardboard flat patterns, `bom.html`, and `thumbs.py`) is permanently archived at git tag **`v0.19`**. All deferred Phase-2/3/4 items live in [`docs/backlog.md`](../docs/backlog.md).

Nothing has been built yet: every number here is calculated `[C]` on the envelopes or estimated `[E]`, none is measured `[M]`.

| | `desktop_3lvl` (default) | `desktop_2lvl` |
|---|---|---|
| Bins, from the top level down | 8 + 12 + 16 = 36 | 8 + 16 = 24 |
| Drum / level 1 bin: `45°`, two front facets | Ø430 mm | Ø430 mm |
| Front rim / walls of a bin, by level from the top | 42 / 92, 42 / 78, 42 / 78 mm | 48 / 98, 48 / 85 mm |
| Payload of a bin, by level: heaped as a cone where pieces drop / filled level `[C]` | 0.56, 0.41, 0.32 / 0.51, 0.31, 0.23 L | 0.65, 0.36 / 0.59, 0.27 L |
| Frame, width × depth | 606 × 512 mm | 606 × 512 mm |
| Over all, flaps closed | 606 × 512 × 815.4 mm | 606 × 512 × 678.4 mm |
| Top of the feeder plate / lip of the mini helix | 517 / 689 mm | 380 / 552 mm |
| Machine solids / overlay zones (`keepouts` + `flow_probes`) | 127 / 19 | 109 / 15 |
| Modeled mass including chute fittings and shafts [C] | 12.36 kg | 11.07 kg |
| Chute cross-sections (inside, Y × X) | opening 163 × 170 → throat 150 × 146 → shaft 150 × 80 → 84 × 80 → 60 × 80 mm | opening 163 × 170 → throat 150 × 146 → shaft 150 × 80 → 60 × 80 mm |
| Largest ball through the chute (wide / lowest) | Ø64 / Ø40 mm | Ø64 / Ø40 mm |
| Share of the mouth under `C4` / straight-down vertical ball beside its rotor `[C]` | 21.8 % / Ø125.53 mm | 21.8 % / Ø125.53 mm |
| Yaw at which a flat part falls past `C4`, off the tangent at its exit: 1×15 beam / 5×11 frame `[C]` | any / any | any / any |
| Flat 1×15 beam in bin 1: least room at any yaw `0°…90°` / where it lands as it left `C4` / square across `[C]` | 6.1 / 14.6 / 4.8 mm | 6.1 / 14.6 / 4.8 mm |
| The same beam to the nearer cheek of the chute, as it left `C4` / square across `[C]` | 43.7 / 3.5 mm | 43.7 / 3.5 mm |
| Flat 5×7 frame in level 2 (`30°` bins): least room at any yaw `[C]` | 4.9 mm | no such level |
| Chute turned about the drum axis / hole in the feeder plate | 0° / 169.7 × 163.3 mm, 277.1 cm² | 0° / 169.7 × 163.3 mm, 277.1 cm² |
| Mini helix: barrel / still in it up to the lip `[C]` | 215 mm / 1.49 L | 215 mm / 1.49 L |
| Travel on `C3` / `C4` `[C]` | 260.8° / 268° | 260.8° / 268° |
| Torque margin of the drum drive, every bin full `[C]` | 4.18× | 5.39× |
| Centre of gravity to the nearest tipping edge, drum empty [C] | 240.4 mm | 238.2 mm |
| Flaps: the Y-diverter `flap_1` (92° swing), and `flap_2` (52°) before the window of level 2 | 2 | 1 |

## What stands where

- **Frame.** Four full-height aluminum posts and straight `566 mm` beams span the long sides. The plate extends from `−240 to +366 mm` in X and `−240 to +272 mm` in Y. The drum clears the beams by at least `5 mm`. The chute clears the nearest top beam and post by `118.65 mm` and `124.9 mm`. The channels, mast surfaces, C4 motor, C3 stand, and complete mini helix clear the plate edges by `15.0`, `25.51`, `192.82`, `38.11`, and `20.27 mm` respectively `[C]`.
- **Laser beds.** Cut over the gantry beam at `x = 38 mm` for halves of `278 × 512` and `328 × 512 mm`. Splitting those at `y = 16 mm` gives quarters up to `328 × 256 mm`. Each shelf quarter is `215 × 215 mm`. The shelf cuts run between bins on every level `[C]`.
- **Two zones of the chute.** The upper intake reaches inward to `x = 130.3 mm`. Below level 1 only the lips reach over the drum. The shaft stays `6 mm` off the drum and `59 mm` inside the frame. C4 needs the plate to reach `231 + 120 + 15 = 366 mm` in X. Cutting the plate back past the chute at `307 mm` would lose rim support. Keeping it whole gives a `62 mm` border around the opening `[C]`.
- **Outer wall.** One flat vertical plane from plate to foot, `3 mm` thick with no step. The intake flares toward the drum and toward `−Y` at `48.2°`. On `+Y` a `10 mm` strip of plate extends over the chute to support C4. The path widens under the strip. Below the throat the side walls run straight to level 1 and narrow in stages `[C]`.
- **Y-diverter.** `flap_1` (`101.35 mm`) has its hinge right over the inner wall of the shaft (`x = 224 mm`). At rest it leans in at `48°` and sends everything out into the shaft for levels 2 and 3. Open, it leans out at `40°`, closes that shaft and sends everything into bin 1. The slit at its tip is `2.1 mm` at rest, hidden behind the inner wall, and `1.2 mm` open, right before the flat outer wall; a `Ø77` / `Ø99.5 mm` ball passes beside it, and `Ø71.8 mm` behind the closed `flap_2` `[C]`.
- **Radial discharge.** C4 is at `(231, 129.5) mm`, within `0.16 mm` of the throat midpoint in X and `7 mm` beyond the hinge. Its `−90°` exit sends pieces along `−X`. The conservative `44°` drop footprint around the `41°` physical exit has `29.17 mm` of opening clearance. The `10 mm` support under the stator leaves `78.2%` of the opening free. C3 sits at `178°` from C4. The helix at `102°` clears the opening in plan and the C3 rim by `7.09 mm` in 3D [C].
- **Way into bin 1.** The cheeks under the throat end `6.2 mm` inside the inner walls of the `45°` bin, `4 mm` over the turning bins, so what leaves them lands in bin 1 alone even if the drum stops `1.6°` off. They open upwards by `17°`, to the full `150 mm` of the throat, so that they leave no ledge under it. A separate bonded visor covers the resting tip from below and keeps bouncing pieces over the bin; it ends just high enough for the nose of a flat `1×15` beam whose other end still lies on the open flap. The bins turn past all of it at no less than `4.0 mm` at any angle `[C]`.
- **Two flat beam paths.** The radial `1×15` beam spans `8 mm` laterally with `13.4 mm` of throat margin. The crosswise beam enters at `y = −35.67 mm`, clears the rotor, follows the `48.2°` flare and reaches `y = 0` by the far throat edge. The two bin probes show the landings with no yaw change. The sweep checks geometric clearance along these assumed paths [C].
- **V2 channel drives.** The `130T/24T/12T` (`m = 1.5 mm`) stock gears remain unmodified STLs and are modeled in CAD as smooth pitch-cylinder envelopes (`Ø195`, `Ø36`, `Ø18 × 8 mm`) while `test_bench_fabrication_and_mesh` verifies all three full swept tip cylinders (`r_tip = 99.0`, `20.28`, `10.5 mm`, `+0.1 mm` witness) against `stator`, `spider`, and `arm`. Both idlers run `116.22 mm` from the output axis and `27.78 mm` from the input axis. Relative to the exit, `C3` uses `(−46.0°, 0.0°)` and `C4` uses `(−53.0°, −17.0°)` (`2.38 mm` idler-to-boss clearance at `−66.14°`, `2.02 mm` motor-to-stator clearance, `>= 2.0 mm` boss check enforced in tests) `[C]`.
- **Print orientation.** Put each spider flat on its underside and rotate it `46°` from the exit frame. Print each bridge upside down on its motor face, the pinion on its teeth and the `215 mm` barrel on its closed end. The `79T/20T` involute pair runs on `99 mm` centres with a calculated contact ratio of `1.690`. Its tip cylinders overlap intentionally [C].
- **Birch.** Two slotted yokes and two upright stringers carry the helix. Three pairs of cross-lapped webs and ribs support C3 at the ring. All ten panels are `6 mm` thick. Raising `c3_drop` from `80` to `100 mm` adds `20 mm` to the stand height, stringer height and loading height [C].
- **Drive over the core.** The PG5 hangs between the gantry beams with `7 mm` each side and `22 mm` above the tallest bins. The turret neck clears the bin backs by `6 mm`. Its head is `46 mm` above the bins. The upper journal clears the shelf by `44 / 50 mm` `[C]`.
- **Lower outlets.** The 12-bin and 16-bin levels have per-side delivery margins of `7.37 mm / 1.99°` and `6.22 mm / 1.70°` at the lip. At `15 mm` inward from the nominal outside front face (inner face plus wall thickness), they retain `4.37 mm / 1.25°` and `4.00 mm / 1.15°`. The two-level machine uses the 16-bin outlet at level 2. Both transitions use a rise/run ratio of `1.12` [C].
- **Homing.** The fixed optical fork hangs from the upper mount. The square-keyed top journal carries the flag through its `5 mm` slot at `60°` once per turn. The lower mount is symmetric and passive [F] ([frame](src/tinysorter_cad/frame.py), [drum](src/tinysorter_cad/drum.py)).
- **Electronics.** The front-left deck (`−X,−Y`) reserves `120 × 210 × 58 mm` (`1.46 L`) with at least `63.15 mm` horizontal separation from the helix and cradle [C]. Phase 3 requires a closed lid against pieces spilled beside the helix. The `24 × 16 mm` grommet ends flush beneath the enclosure and extends `20 mm` below the plate, `60.83 mm` clear of the swept drum [C]. Reserve it only for low-voltage leads to the 24 V supply, PG5, upper index sensor and one or two chute servos [E].
- **Power.** The intact certified external `24 V, 120 W` PSU stands upright along the rear-left wall (`−X,+Y`). Its `35 × 67 × 197 mm` envelope includes two `15 mm` plug allowances, spans `z = 30–227 mm` and clears the drum by `57.81 mm` [C]. Route AC out near desk height and only the thin DC lead up the post [E]. The bin pullout remains on `−Y` [F] ([zones](src/tinysorter_cad/zones.py)).
- **Servos.** Both keep-outs are on the `-Y` side of the chute. `flap_1` turns by `92°`, too far for the linkage of `flap_2`, so its `MG995` sits right on the hinge.

## B1/B2/B3 fabrication pack

Run from the repository root. The [exporter](src/tinysorter_cad/bench.py) writes to `cad/out/bench/<preset>/`. Use the global `--out PATH` before the command to change the output root. Follow the generated `manifest.txt` for one preset at a time. Re-exporting replaces listed files and leaves unrelated files alone.

```bash
uv --directory cad run tinysorter-cad export-bench
uv --directory cad run tinysorter-cad export-bench --preset desktop_2lvl
```

| For one machine | Default `desktop_3lvl` | `desktop_2lvl` |
|---|---|---|
| STL, print each file once in mm | 6 feeder + 20 chute | 6 feeder + 16 chute |
| 6 mm birch, one of each DXF | 3 sheets including coupon | 3 sheets including coupon |
| 3 mm corrugated cardboard, one bin per DXF copy | 8 × 45°, 12 × 30°, 16 × 22.5° | 8 × 45°, 16 × 22.5° |
| Back / front heights, top tier first (mm) | 92 / 42, 78 / 42, 78 / 42 | 98 / 48, 85 / 48 |

Keep the exported print orientations. Check brim and machine margins separately on a 220 × 220 mm bed. DXFs use millimetres and fit 400 × 300 mm. Geometry is nominal. Apply measured kerf compensation once in CAM, outside outlines and inside holes. Leave fold axes unchanged. Cut holes before outside contours.

1. Cut `calibration_6mm.dxf` first. The two 50 × 30 mm coupons each have a 6 × 15 mm slot and Ø8 and Ø3.4 mm holes. Measure stock thickness, check the cross-lap and try the actual shafts and screws. Adjust CAM and repeat on scrap before cutting panels.
2. Pair the three narrow webs in `c3_stand.dxf` with the three wider ribs, slots facing each other. Seat the crosses under the C3 stator ring. Fit each channel's own spider and inverted motor arm at its exit cutout. Check free gear rotation.
3. Fit both stringers from `roller_cradle.dxf` into the two yokes with the straight feet on the deck. The front yoke carries the motor and two track bearings, the rear carries the thrust bearing. Fit the pinion, seat the closed barrel end on the rear bearing and check mesh by hand.
4. For cardboard, score blue `FOLD` first and through-cut red `CUT` only. Fold the sides upright, turn the four tabs inward and glue against the end walls. Seat the end walls between the sides and close the two 45° bin front facets at the centre. Check one sample per tier against the shelf and lip before making multiples. The [net](src/tinysorter_cad/bins.py) uses the outside floor and rim dimensions. Flute crush, bend allowance, tab thickness and glue buildup need a physical trial.

Supply unmodified V2 C3/C4 channels and stock gears separately. Their CAD envelopes are excluded, as are cameras, rings, masts, three NEMA 17 motors, two 6806 bearings, five 608 bearings, steel pivots, servos, couplings, ties, adhesive and fasteners. Deck, frame, drum, electronics and power hardware remain outside the pack. See the chute steps below for shaft and servo fit.

## Chute bench assembly

Start with `desktop_3lvl`. The [chute assembly](src/tinysorter_cad/chute.py) groups the flow surfaces under `chute_body`, the static attachment parts under `chute_fittings` and the moving parts under each flap [F]. The [interface and print tests](tests/test_project.py) check the bonded shell, individual prints, pivot clearances and stop contact [F].

| Parts | XYZ rotation for `inspect --dfm --rot` | Bed face |
|---|---|---|
| `chute_top`, `servo_rail_*` | `0,0,0` | Split plane or rail underside |
| `chute_lower`, `sill_splice_*` | `0,90,0` | Flat back or broad splice face |
| `hood_visor` | `0,180,0` | Intake rim |
| `apron_*` | `0,-90,0` | Flat face toward the drum |
| `sill_1`, `sill_2`, flap panels, stops, split and visor splices | `90,0,0` | End of extrusion along Y |

The three-level assembly has 20 prints and two steel pins. The two-level assembly has 16 prints and one pin. Both presets return one valid solid per print and `0 mm²` of unsupported faces by the 45° screen. The largest bed dimension is `207.5 mm` on the three-level lower section. The minimum sampled wall is `1.172 mm` on its first apron. The widened visor return has a separate `1.54 mm` solid witness above the former thin spot on each side [C]. Check first-layer adhesion, seam warp and bore shrinkage on the printer [E].

1. Dry-fit the upper and lower sections against a straightedge along the inside back wall. Bond the butt joint and both external `split_splice` plates. On three levels the seam is at `z = 327 mm`, with `15 mm` overlap per side. On two levels the lowest ramp crosses the original window plane, so the joint sits above the taper at `z = 253.5 mm`, with `8 mm` overlap [C].
2. Bond each sill to its matching apron, with the flat `sill_splice` centered across their seam on the drum side. Bond the ends to the side walls and seat the visor cheeks on the first lip. Align the intake rim to the plate plane, then bond both external `visor_splice` plates. Keep adhesive off the flow faces, shaft bores and barrel reliefs [E].
3. Center each panel with `0.5 mm` side gaps. Pass a straight `Ø3 mm` steel shaft through the `Ø3.4 mm` journal lands and the `Ø3.1 mm` panel bore. Bond the shaft to the panel only. The 45° journal roofs follow the build direction of each half [C]. Check free movement by hand before attaching the drive [E].
4. Bond the stop arm to shaft 1 on +Y with `0.5 mm` side clearance. Index it vertically at rest. Bond the two stop blocks against its opposite edges at rest and at `92°` open. A further degree of travel collides at either end [C]. Set the servo travel just inside those limits and check that impacts do not twist the shaft bond [E].
5. Bond the two slotted rails on −Y against a `21 mm` spacer, aligned to the first hinge. Fit the MG995 with its output coaxial to the shaft. Shim to center and run two retaining ties through the paired `5 × 3 mm` slots [E]. The [servo reservation](src/tinysorter_cad/zones.py) includes the horn and coupling [F]. The modeled shaft ends at the reservation boundary. Allow additional engagement length inside the selected horn hub when cutting stock. Verify the actual servo case, cable exit, tie path, spline, hub depth and alignment before bonding [E]. Flap 2 has a free pivot for its `52°` travel. Its linkage remains outside this bench step [F].

## Quick start

Requires [`uv`](https://docs.astral.sh/uv/). It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad check-layout        # about 0.5 s, pure-Python geometry & clearance check (no OCCT)
uv run tinysorter-cad build               # both machines: GLB, viewer.html (about 920 KB), index.html
uv run tinysorter-cad build --step        # same plus STEP AP242
uv run tinysorter-cad render              # 7 PNG review & hero sheets (3 cores, mp_context="spawn")
uv run tinysorter-cad render --only hero  # selective fast render: hero | overview | chute | feeder
uv run tinysorter-cad report              # masses, inertia, motor & tipping margins, as JSON
```

Everything goes to `cad/out/`, which git ignores. `check-layout` and `diff` import zero CAD or NumPy libraries; `build`, `report` and `inspect` need only `build123d`; `render`, `snap`, `ruff` and the tests need the `dev` dependency group.

## Feedback while changing the model

```bash
uv run tinysorter-cad inspect --list                               # every solid: subassembly, label, kind, material
uv run tinysorter-cad inspect --dfm chute_lower --rot 0,90,0
uv run tinysorter-cad inspect --bbox chute_body --frame chute      # boxes in mm, here in the frame of the chute
uv run tinysorter-cad inspect --clearance keepout_psu drum         # exact distance, closest pair and points
uv run tinysorter-cad inspect --clearance post drum --clearance post chute       # several pairs, one load of the kernel: a list
uv run tinysorter-cad inspect --clashes                            # machine vs. itself and keep-outs; the declared crossing is marked
uv run tinysorter-cad inspect --dfm C4_bracket_motor_arm --rot '180,0,46'  # size, solids, faces, valid, >45 deg overhang, min_wall

uv run tinysorter-cad snap flap_1 keepout_servos --context chute_body --flap 1    # out/snap.png, about 30-60 kB
uv run tinysorter-cad snap chute --frame chute --view '-90,0' --section '100,300,0,200,0,480' --out cut.png

uv run tinysorter-cad check-layout --set c3_drop=100               # pure-Python what-if override (repeatable, no OCCT)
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

Open `cad/out/viewer.html` (`about 920 KB`, single offline WebGL 2 file, no server or external assets).

- **Phase-1 overlay toggles:** `Keep-outs` (default **ON**: `psu`, `electronics`, `wiring`, `servos`, `bin_pullout`) and `Flow probes` (default **OFF**: `C4` `44°` exit arc, `1×15` beam at entry and in Bin 1 the two worst ways, `Ø64`/`Ø40` balls). Depth-sorted translucent rendering ensures overlays never occlude solid envelopes.
- **Controls:** `CATIA` (default) or `Standard` (trackpads); drum angle slider, helical angle slider (`−79:20` ratio), flap open buttons, specification tree search, and `?variant=`, `?view=`, `?angle=`, `?helix=`, `?flap=`, `?keepouts=0/1`, `?probes=0/1`, `?focus=` URL parameters.

## Tests (two-tier suite)

```bash
uv run python scripts/gate.py     # one-command sequential G6 gate runner (stops on first failure, summary table)
uv run pytest -q                  # warm default: invariants + project checks (see AGENTS.md test speed philosophy)
uv run pytest -q -m ""            # full release incl. GLB/viewer exports, snap & Node.js motion check
uv run pytest -q --cache-clear    # cold rebuild from scratch
uv run pytest -q --exact          # pure OCCT B-rep checks without Manifold prefilter
```

`uv run python scripts/check_nodev.py` checks the promise of a single runtime dependency: it makes a temporary environment with `build123d` alone, runs `check-layout`, `diff`, `inspect`, `build` and `report` there, sees `snap` refuse with a hint, and compares both pages and both GLBs byte by byte with `cad/out`. Run `build` first; it needs `uv`, and takes about a minute with a warm `uv` cache, more with the network.

- `tests/test_invariants.py` — project-agnostic invariants (zero overlaps, keep-out respect, continuous rotation sweeps, flap swings, bin slide-out, negative guardrails, viewer/export checks).
- `tests/test_project.py` — project-specific checks for `tinysorter`'s given rules ([ADR 0003](../docs/adr/0003-desktop-compact-architecture.md)) and testable consequences of discovered couplings ([`docs/design-couplings.md`](../docs/design-couplings.md)).

## Known limits

- **Flat drops are only geometry.** The `Ø125.53 mm` vertical clearance applies to the C4 and plate opening alone. Downstream tests follow `Ø64` and `Ø40 mm` balls. A flat `1×15` beam and a `5×11` frame fit through the opening across a full `180°` yaw span. The radial beam has `1.5 mm` to the visor with its tail still on the open flap. Verify tumbling and bounce in B1 `[C]`.
- **The open `flap_1` hides behind nothing.** Without a step in the outer wall its tip ends `1.2 mm` before that wall. No LEGO part passes so narrow a slit, but dust does, and a warped wall changes it: `tip_gap` is the number to set after the first print `[E]`.
- **Tight by choice.** The raised `C4` motor clears the `C4` stator by `2.02 mm` (and the `C3` stator by `9.14 mm` / `5.25 mm` vertically at `80 mm` drop; `25.25 mm` at `100 mm` drop). A crosswise beam clears the plate opening and rotor by `3.07 mm` and the cheeks by `3.5 mm` `[C]`.
- **The drum may stop up to `1.6°` off** before a piece could meet a wall of bin 1; a full step of the motor is `0.3475°` `[C]`.
- **Part of the base ring of `C4` stands over the hole**, on both sides of its exit. The plate has to carry it round the rest `[C]`; how both are joined is a Phase 3 question.
- **Power loss.** Hard stops limit travel. There is no spring return to the default route. Test sag and stop loads before cycling the servo [E].
- **Friction, bounce, and jams are not modelled.** Ball/beam checks prove geometric room along an assumed path.
- **Drum motor access and heat.** The `PG5` is enclosed by its turret and lies flush under the plate: fixing, cooling and removal are open until Phase 2 `[E]`.
- **Deferred work.** Fasteners, shelf stiffness, hubs, bin clips, frame and drum DXFs and the BOM remain deferred.
- **Downstream firmware reminders:** per-level bin 1 angles are `−22.5°`, `−15°`, and `−11.25°` (`−22.5°` and `−11.25°` on two levels); index pulse sits at `60°`; drive calculations use the actual `PG5` ratio of `5.18:1` ([parameters](src/tinysorter_cad/params.py)) `[F]`.

The V2 channels come from Sorter V2 by Basically Technologies LLC and its contributors. See [ATTRIBUTION.md](../ATTRIBUTION.md).
