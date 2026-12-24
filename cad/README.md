# tinysorter CAD

Parametric 3D model of the inverted-drum sorter, written in Python with
[build123d](https://build123d.readthedocs.io/). It is a concept model for review: nothing has been
built, and the feeder above the plate is an envelope, not a set of printable parts.

## Quick start

Requires [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad build          # GLB, two laser DXFs and viewer.html
uv run tinysorter-cad build --step   # the same plus STEP AP242, for SolidWorks and others
uv run tinysorter-cad render         # four PNG review sheets
uv run tinysorter-cad report         # masses, inertia, motor and tipping margins (JSON)
uv run pytest                        # geometry and physics checks, four processes
```

Everything is written to `cad/out/`, which git ignores. Add packages with `uv add`, never with
`uv pip install`, so that `uv.lock` stays correct.

## Looking at the model without SolidWorks

Double-click `cad/out/viewer.html`. It is one file with the geometry inside, uses plain WebGL 2,
and needs no server, network or library. It opens in an **orthographic** view, as CAD programs do;
`Ortho` / `Persp` switches projection without changing the scale at the target.

### Mouse

| Action | `CATIA` mode (default) | `Standard` mode (trackpads) |
|---|---|---|
| Pan | Hold the middle button and drag | Right button, or Shift + left button |
| Rotate | Hold middle + left, or middle + right, and drag inside the circle | Left button; stays upright |
| Roll in the screen plane | The same, outside the circle | - |
| Zoom | Hold middle, click left or right once, drag up or down; or Ctrl + middle; or the wheel | Wheel |
| Centre on a point | Click the middle button on it | Click the middle button on it |
| Select a part | Click it; `Esc` clears | Click it; `Esc` clears |

In `CATIA` mode the rotation circle appears while you rotate, and the cursor shows the gesture: pan,
rotate, roll or zoom. A point you centre on is marked for a moment, and the model then turns about it.
There is no fixed "up", so you can tumble over the top; a `View` button sets the model upright again.
These gestures were driven with real mouse events in headless Edge; `pytest` only checks that the
cursors and the circle are in the page.

On a touch screen, one finger orbits and two fingers pan and zoom.

### Specification tree

The tree on the left is the real assembly tree, with the labels used in the GLB and STEP files. Open a
branch with `▸`. A checkbox hides or shows everything below it, and shows a dash when only some of it is
visible, so you can hide one bin, a level, a hood or a feeder channel. Hovering or clicking a name
highlights the part; clicking a part in the view finds it in the tree.

`Bottom bins −7.5°` turns the drum to the position where a bottom bin is square under the chute. For
scripted screenshots the page accepts
`?variant=helical&proj=persp&nav=standard&view=Front&angle=-7.5&flap=2&human=1`.

The `.glb` files keep part names, hierarchy and colours and open in Blender, Windows 3D Viewer or
any glTF viewer.

## Two variants

| | `c1_c4` | `helical` |
|---|---|---|
| Feeder | Sorter V2 channels C1–C4 | Lift-off helical cartridge in place of C1, then C2–C4 |
| Overall plan | 686 × 668 mm | 693 × 692 mm (v0.1: 988 × 668) |
| Loading | Pour in at 1.29 m | Fill the cartridge on a table, then set it down at 0.79 m |

Frame, drum, chute and bins are the same in both. The helical variant swings C2, C3 and C4 along the
back edge of the plate. Their 80 mm drops and centre distances are those of V2, but the angles between
them are not, so pieces travel less far round C3 and C4 (see the limits below).

The cartridge is a Ø200 × 500 mm tube with an internal helix and a flat closed cap. It lies on two rubber
rollers, one turned by a NEMA 17, and leans on an end-stop roller under the cap. Only gravity holds it:
lift it off, stand it on its cap, fill it through the mouth and put it back. A full one weighs about 3.6 kg.

A fixed guide bridges the mouth and C2, 3.2 mm clear of the tube. It hangs from the cradle, not from the
cartridge, so the tube still lifts straight off. Its curved flank closes the side of C2's exit, and the
left-handed helix carries the load to the other side, so pieces land where they still have to go round C2.

## What changed in v0.3

| | v0.2 | v0.3 |
|---|---|---|
| Level pitch | 140 mm | 165 mm |
| Feeder plate height | 711 mm | 783 mm |
| Throat of the upper mouths | 34.7 mm, pinched | 50.4 mm under one straight roof; a Ø48 ball passes |
| Upper bin front | 78 mm high, 11° slant | 96 mm high, 22° slant |
| Upper 45° bin | 0.51 L | 0.52 L |
| Full upper bin on a table, tipping margin | 37 mm | 19 mm |
| Hook drop | 7 mm | 10 mm |
| Printed parts in one hub | 88 g spool | Two 10 mm collars, 12 g in all |
| Bottom bins held by | Pegs through the floor | Plywood cleats under the floor; no holes |
| GT2 belt | 6 mm | 10 mm |
| Helical cartridge to C2 | Open gap | Curved fixed guide |
| Laser files | Upper bin | Upper and bottom bin |

## Layout

| File in `src/tinysorter_cad/` | Contents |
|---|---|
| `params.py` | `SorterConfig`: every dimension, plus the two presets |
| `core.py` | Materials, 2020 profile, small solid helpers |
| `bins.py` | Laser-cut bins: one flat sketch per panel feeds both the solid and the DXF |
| `drum.py` | Shaft, drive wheel, ribbed bottom deck with cleats, plywood hubs on clamp collars, bins |
| `frame.py` | 2020 frame, bearings, NEMA 23, belt, encoder and index sensor |
| `chute.py` | Straight 90 × 90 mm chute, three flaps, closed straight-roofed hoods, servos |
| `feeder.py` | Envelopes of the V2 channels, helical cartridge, roller cradle and discharge guide |
| `assembly.py` | Joins the sub-assemblies through joints; sets drum angle and open flap |
| `analysis.py` | Interference, clearance, mass, inertia, motor, belt, friction drive, tipping and ball paths |
| `export.py`, `viewer.html` | GLB, STEP, DXF and HTML viewer |
| `render.py` | Annotated PNG sheets |

To try a change, build a new configuration:

```python
from tinysorter_cad.analysis import report
from tinysorter_cad.params import PRESETS

cfg = PRESETS["c1_c4"].with_(upper_bin_angles=(45, 60, 90))
print(report("c1_c4", cfg))
```

Upper levels accept 45°, 60° and 90° bins on the 24-slot grid; the bottom ring also accepts 30°, because
at Ø600 a 30° bin is still wider than the chute. `bin_floor_tilt` slopes the upper bin floors towards
the front (4° costs about 0.01 L), and `eva_thickness` adds foam: on the back wall of upper bins and on
the floor of bottom bins. Both are 0 by default. With a `bottom_ring_outer_radius`
too small to reach under the whole chute the model still builds, but `direct_drop` becomes false:
that design would need a ramp.

## Laser-cut bins

| File in `cad/out/` | Panels | Size | Sheet |
|---|---|---|---|
| `bin_45deg_3mm.dxf` | 5, one upper bin | 262 × 270 mm | 300 × 300 mm |
| `bin_30deg_bottom_3mm.dxf` | 6, one bottom bin | 355 × 273 mm | 400 × 300 mm |

Both are in millimetres, on the layer `CUT`, and the outlines already include half the kerf. Before
cutting a full set, measure your sheet and your laser's kerf, set `ply`, `kerf` and `joint_fit` in
`params.py`, and cut one bin.

To remove an upper bin, lift it 11 mm and pull; one hand is enough. Its bottom corner rests on the hub
ledge and two hooks drop 10 mm into the ring above. A bottom bin lifts straight off its cleats.

## The four-layer feedback loop

Each layer catches what the previous one cannot. Run all four after any change.

1. **Exact geometry** (`uv run pytest`): solid-to-solid interference over several drum angles and
   flap positions, clearances, bin retention, export round trips. Balls of Ø48 mm (upper bins) and
   Ø80 mm (bottom ring, cartridge to C2) are moved along the piece's path and must touch nothing.
   Positive controls prove that the interference and ball checks can fail.
2. **Physics** (`uv run tinysorter-cad report`): mass, inertia, motor, belt and tipping margins measured
   on the solids.
3. **Rendered sheets** (`uv run tinysorter-cad render`): open all four PNGs and look for floating,
   inverted or misplaced parts, which numbers do not show.
4. **Human review** (`viewer.html`, or STEP in a CAD program): proportions, ergonomics and assembly.

None of this replaces a prototype: friction, bounce, jams and plywood tolerance are not modelled.

## Assumptions

- Mass uses effective densities per material (`core.py`). Printed parts count as about 60 % solid.
- Loose LEGO is 0.26 kg/L. A full bin is filled to 5 mm below its front rim and slopes up at 25°.
- The NEMA 23 delivers half of a 1.2 N·m holding torque while moving; friction is 0.2 N·m at the drum.
- The tumbling load is taken to lean 40° in the cartridge, with 1.5 kg of LEGO and rubber at μ = 0.7. The
  NEMA 17 delivers half of its 0.4 N·m holding torque while turning.
- GT2 belt is rated at 111 N per 25.4 mm of width, so 44 N at 10 mm. This is scaled from a general figure, not
  taken from a 10 mm data sheet.
- Screws, wiring, guards and control electronics are not modelled. Sensors are envelopes.

## Known limits

- **Bottom bins need accurate indexing.** At the innermost edge of the 90 mm stream the 30° dividers are
  only 1.95 mm away, so the drum must stop within about ±0.6°. The AS5600 resolves 0.09°.
- **Upper and bottom bins are served at different drum angles**, because both follow the same 15° grid: at
  multiples of 45° above, and 7.5° before multiples of 30° below. Software must turn the drum for each.
- **The mouths of the upper bins are 50 mm high.** A Ø48 ball passes with only about 2 mm to spare. Longer pieces
  pass lying along the slide, but anything over 48 mm in all three directions must go to the bottom ring.
- **More slant costs stability.** At 22° a full upper bin has 19 mm of tipping margin on a table. At 32° it would
  keep only 8 to 12 mm and hold about 0.4 L.
- **A stall can overload the belt.** Turning the full drum 180° in 2 s pulls about 27 N, but the motor at its
  assumed torque limit pulls 94 N, above the 44 N rating. Limit the motor current and acceleration.
- **Cleats hold a bottom bin only 3 mm deep.** They locate it; they do not lock it.
- **The guide to C2 is an estimate.** The ball path uses an assumed fall line, and the guide hides part of C2 from
  its camera. Try it with real pieces first.
- **Shorter travel in the helical layout.** Pieces go round about 218° of C3 and 244° of C4, against 255°
  and 279° in V2, which leaves less distance to separate them. Test this before building.

The V2 channel positions come from Sorter V2 by Basically Technologies LLC and its contributors. See
[ATTRIBUTION.md](../ATTRIBUTION.md) for credits and licence terms.
