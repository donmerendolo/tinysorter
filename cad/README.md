# tinysorter CAD

Parametric 3D model of the inverted-drum sorter, written in Python with
build123d. It is a concept model for review: nothing has been
built, and the feeder above the plate is an envelope, not a set of printable parts.

## Quick start

Requires `uv`. It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad build          # GLB, eight laser DXFs and viewer.html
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

The tree on the left is the real assembly tree, with the labels used in the GLB and STEP files. Every part
that is made or bought is a leaf of its own, with one material, grouped by sub-assembly. Only units that nobody
takes apart, such as the NEMA 23 with its shaft, are one leaf in two colours. Open a branch with `▸`. A checkbox hides or shows everything below it, and shows a dash when only some of it is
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
| Loading | Pour in at 1.34 m | Fill the cartridge on a table, then set it down at 0.84 m |

Frame, drum, chute and bins are the same in both. The helical variant swings C2, C3 and C4 along the
back edge of the plate. Their 80 mm drops and centre distances are those of V2, but the angles between
them are not, so pieces travel less far round C3 and C4 (see the limits below).

The cartridge is a Ø200 × 500 mm tube with an internal helix and a flat closed cap. It lies on two rubber
rollers, one turned by a NEMA 17, and leans on an end-stop roller under the cap. Only gravity holds it:
lift it off, stand it on its cap, fill it through the mouth and put it back. A full one weighs about 3.6 kg.

A fixed guide bridges the mouth and C2, 3.2 mm clear of the tube. It hangs from the cradle, not from the
cartridge, so the tube still lifts straight off. Its curved flank closes the side of C2's exit, and the
left-handed helix carries the load to the other side, so pieces land where they still have to go round C2.

## What changed in v0.4

| | v0.3 | v0.4 |
|---|---|---|
| Lip of the upper mouths | 30°, printed, 1.8 mm | 40°, 3 mm plywood; the open flap laps over it |
| Throat of the upper mouths | 50.4 mm | 50.2 mm |
| Level pitch | 165 mm | 184 mm |
| Feeder plate height | 783 mm | 832 mm |
| Mouths | One FDM print each | Five flat 3 mm panels each, held by four bolts |
| Chute | Plain walls, brackets not fastened | Tab-and-slot walls, screwed to the plate and to the post |
| Flap pivot | Printed Ø2.4 pin | Ø3 steel rod in flanged bushings, Ø7 seats |
| Servo | On the pivot | On the side, with horn, pushrod and crank arm |
| AS5600 magnet | Ø6, spigot in the core hole | Ø8 × 2.5, in a cap round the shaft end |
| AS5600 holder | Block under the beam | Registers on the bearing housing |
| Thinnest wall: housing, motor bracket | 2 mm | 5 mm |
| Belt tension | Fixed holes | Slots, ±9 mm along the belt |
| Bottom bins held by | 24 loose glued cleats | 12 ring segments keyed by tabs of the deck ribs |
| Laser files | 2 | 8 |

The pitch grew for the mouths. The steeper lip lifts the hinge by 9 mm, and the roof is now 3 mm board and
has to clear a ball that rides over the nose of the flap. The bins keep their 22° slant: it is not the slant
that limits stability (see below), and at 20° the bins above would lean into the mouths and cost another
13 mm of pitch per level.

## Layout

| File in `src/tinysorter_cad/` | Contents |
|---|---|
| `params.py` | `SorterConfig`: every dimension, plus the two presets |
| `core.py` | Materials, 2020 profile, nominal fasteners, small solid helpers |
| `bins.py` | Laser-cut bins: one flat sketch per panel feeds both the solid and the DXF |
| `drum.py` | Shaft with magnet cap, drive wheel, ribbed deck with locating rings, plywood hubs, bins, assembly gauge |
| `frame.py` | 2020 frame, bearing housing, sensor holder, NEMA 23 on its slotted bracket, belt, index sensor |
| `chute.py` | Laser-cut 90 × 90 mm chute and mouths, three flaps, pivots and servo linkages |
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

## Laser-cut parts

| File in `cad/out/` | Contents | Size | Cut |
|---|---|---|---|
| `bin_45deg_3mm.dxf` | 5 panels, one upper bin | 262 × 270 mm | 24 times |
| `bin_30deg_bottom_3mm.dxf` | 6 panels, one bottom bin | 355 × 273 mm | 12 times |
| `chute_3mm.dxf` | 4 walls | 421 × 645 mm | once |
| `hood_3mm.dxf` | 5 panels, mouth of level 2 or 3 | 374 × 200 mm | twice |
| `hood_top_3mm.dxf` | 5 panels, mouth of level 1 | 368 × 173 mm | once |
| `bottom_deck_locators_3mm.dxf` | 3 inner and 3 outer ring segments | 289 × 291 mm | twice |
| `bottom_deck_6mm.dxf` | Deck with its key slots, 12 ribs with their tabs | 595 × 870 mm | once |
| `hub_assembly_gauge_3mm.dxf` | Two assembly tools | 106 × 217 mm | once |

All are in millimetres, on the layer `CUT`, and the outlines already include half the kerf. Before
cutting a full set, measure your sheet and your laser's kerf, set `ply`, `kerf` and `joint_fit` in
`params.py`, and cut one bin. The chute needs a bed of 650 mm and the deck one of 600 mm; everything else fits
400 × 300 mm. The holes for M3 screws are cut as Ø3.2; countersink those that face the inside of the chute.

To remove an upper bin, lift it 11 mm and pull; one hand is enough. Its bottom corner rests on the hub
ledge and two hooks drop 10 mm into the ring above. A bottom bin lifts straight off.

**Locating rings.** Each segment is one piece for two bottom bins. Its wide pads fit under the raised bin floors
and its necks pass under notches in the side walls. Tabs of the ribs come up through slots in the deck and fill
slots in the necks, and two segments share a tab where they meet. A ring that is shifted or turned does not go
on. The bin floors have no holes.

**Assembly gauge.** The comb slips over a hub ledge, the hook ring above it and the ledge of the next level, so
that each T-slot screw is tightened at the right height without a tape. The second piece stands on the deck
and sets the lowest ledge. Both come off again and add nothing to the drum.

## Chute, mouths and linkage

- **Material.** The walls and mouths are 3 mm birch plywood. Cast acrylic or polycarbonate of the same thickness
  uses the same files; do not laser-cut polycarbonate, mill it. No part of a mouth is printed.
- **Fastening.** Two printed angles hang the chute from the feeder plate and two brackets hold it to the chute
  post. With the bins off, undo those screws, lower the chute 32 mm and take it out sideways past the post.
  The frame stays as it is.
- **Mouths.** Cheeks lap the outside of the chute and the sill sits in notches of its edge. Open the flap, take
  off four nuts, and the mouth slides towards the drum, past the pivot and the crank. Each roof covers the joint with the sill
  above it, so take the mouths off from the bottom up.
- **Shingle.** The nose of the open flap reaches 3 mm over the top edge of the lip and lies about 4 mm above it: a
  step down in the direction of travel, never up.
- **Flap edges.** The gap is 0.5 mm a side, less than the thinnest LEGO panel. Only two narrow lands come
  that close. A rebate between them, 1.7 mm deep, leaves room for whatever is forced past.
- **Slide tape.** Line the inside of the chute sides and mouth cheeks next to the flap with PTFE or UHMW-PE tape,
  0.13 to 0.25 mm thick. Take its thickness off the 0.5 mm gap. Do not use rubber or foam there: it grips
  pieces and drags on the flap.
- **Pivots.** The Ø7 seats take flanged 3 × 7 mm bushings or 683ZZ bearings (3 × 7 × 3 mm).
- **Linkage.** Horn and crank arm are both 16 mm long and the pushrod is as long as the distance between their
  axes, so the flap turns exactly as far as the servo: 47°.

## Shaft head and motor

The magnet cap embraces the end of the 2020 shaft and seats on it. The sensor holder drops 2 mm into a round
register in the bearing housing, which fixes both its centre and the 1.5 mm gap to the magnet (the AS5600 asks
for 0.5 to 3 mm). Its four screws undone, it lifts over the magnet and comes out through the side window.

The motor slides ±9 mm along the belt before its four M5 bolts are tightened. The boss of the motor face moves in
a 2 mm deep recess and not in a through slot: two bolts lie on the belt axis, and a Ø38.1 slot of that length
would cut away the plate under them.

## Rule: no helical threads

**Never model a helical thread on a screw, a nut or a heat-set insert.** Use smooth cylinders of nominal
diameter, cones for countersunk heads and hexagonal prisms. Threads make every file heavier and every check
slower, and they tell the maker nothing that "M3" does not. A test enforces it. The helix inside the
feeding tube is a working surface, not a thread.

## The four-layer feedback loop

Each layer catches what the previous one cannot. Run all four after any change.

1. **Exact geometry** (`uv run pytest`): solid-to-solid interference over several drum angles and
   flap positions, the whole stroke of the linkage and of the motor slots, clearances, wall thickness, bin
   retention, export round trips. Balls of Ø48 mm (upper bins) and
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
- Worst case for a bin on a table: the same LEGO packed against the front wall, with the free surface starting at
  the front rim and falling inward as steeply as it takes (53° at a quarter load). Loose LEGO would slide back.
- The NEMA 23 delivers half of a 1.2 N·m holding torque while moving; friction is 0.2 N·m at the drum.
- The tumbling load is taken to lean 40° in the cartridge, with 1.5 kg of LEGO and rubber at μ = 0.7. The
  NEMA 17 delivers half of its 0.4 N·m holding torque while turning.
- GT2 belt is rated at 111 N per 25.4 mm of width, so 44 N at 10 mm. This is scaled from a general figure, not
  taken from a 10 mm data sheet.
- Screws of the chute, shaft head, motor and hubs are modelled as smooth nominal shapes. Other screws, wiring,
  guards and control electronics are not. Sensors and servos are envelopes.

## Known limits

- **Bottom bins need accurate indexing.** At the innermost edge of the 90 mm stream the 30° dividers are
  only 1.95 mm away, so the drum must stop within about ±0.6°. The AS5600 resolves 0.09°.
- **Upper and bottom bins are served at different drum angles**, because both follow the same 15° grid: at
  multiples of 45° above, and 7.5° before multiples of 30° below. Software must turn the drum for each.
- **The mouths of the upper bins are 50 mm high.** A Ø48 ball passes with only about 2 mm to spare. Longer pieces
  pass lying along the slide, but anything over 48 mm in all three directions must go to the bottom ring.
- **Slant, stability and pitch.** At 22° an upper bin on a table keeps 18.8 mm of tipping margin with a normal full
  load, 17.4 mm brim-full with a flat top, 15.8 mm with half a load packed forward and 14.8 mm with a quarter.
- **A stall can overload the belt.** Turning the full drum 180° in 2 s pulls about 27 N, but the motor at its
  assumed torque limit pulls 94 N, above the 44 N rating. Limit the motor current and acceleration.
- **The rings hold a bottom bin only 3 mm deep.** They locate it; they do not lock it.
- **The flap is screwed to nothing but its rod.** Two spring pins and glue hold it there. Check for slip and play
  after some thousands of strokes, and the 0.5 mm side gap after a humid week: plywood moves.
- **The deck is one Ø600 piece of 6 mm plywood**, too large for most hobby lasers. Order it, or rout it.
- **The guide to C2 is an estimate.** The ball path uses an assumed fall line, and the guide hides part of C2 from
  its camera. Try it with real pieces first.
- **Shorter travel in the helical layout.** Pieces go round about 218° of C3 and 244° of C4, against 255°
  and 279° in V2, which leaves less distance to separate them. Test this before building.

The V2 channel positions come from Sorter V2 by Basically Technologies LLC and its contributors. See
[ATTRIBUTION.md](../ATTRIBUTION.md) for credits and licence terms.
