# tinysorter CAD

Parametric 3D model of the inverted-drum sorter, written in Python with
build123d. It is a concept model for review: nothing has been
built. The V2 channels above the plate are envelopes, not printable parts; the four plywood feeders are real parts.

## Quick start

Requires `uv`. It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad build          # five GLBs, all laser DXFs, viewer.html, the BOM and index.html
uv run tinysorter-cad build --step   # the same plus STEP AP242, for SolidWorks and others
uv run tinysorter-cad render         # five PNG review sheets
uv run tinysorter-cad report         # masses, inertia, motor and tipping margins (JSON)
uv run tinysorter-cad bom            # only bom.json, bom.html and index.html, and the totals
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

On a touch screen, one finger orbits and two fingers pan and zoom. On a screen up to 640 px wide the panel takes the
lower part of the page; `Hide` gives the whole page to the model and `Controls` brings the panel back.

### Specification tree

The tree on the left is the real assembly tree, with the labels used in the GLB and STEP files. Every part
that is made or bought is a leaf of its own, with one material, grouped by sub-assembly. Only units that nobody
takes apart, such as the NEMA 23 with its shaft, are one leaf in two colours. Open a branch with `▸`. A checkbox hides or shows everything below it, and shows a dash when only some of it is
visible, so you can hide one bin, a level, a hood or a feeder channel. Hovering or clicking a name
highlights the part; clicking a part in the view finds it in the tree.

The page opens with an upper bin square to the chute, at a drum angle of −22.5°. `Bottom bins −15°` turns the
drum to the position where a bottom bin is square under the chute, and `Upper bins −22.5°` turns it back. For
scripted screenshots the page accepts
`?variant=paddle_wheel&proj=persp&nav=standard&view=Front&angle=-15&flap=2&human=1`.

The `.glb` files keep part names, hierarchy and colours and open in Blender, Windows 3D Viewer or
any glTF viewer.

## Five feeders

The machine below the 658 mm plate is the same in all five presets. Each feeder drops into C2 of Sorter V2, and C2 → C3 → C4
keep V2's 80 mm drops and centre distances. `bom.html` opens with this comparison, and `compare_feeders.png` shows all five
at one scale with sections of the new ones.

| | `c1_c4` | `step_feeder` | `paddle_wheel` | `flatpack_helical` | `cleated_belt` |
|---|---|---|---|---|---|
| Loading height | 1163 mm | 954 mm | 951 mm | 710 mm | 954 mm |
| Hopper | 8.5 L | 3.6 L | 3.2 L | 3.2 L | 2.9 L |
| Feeder / whole machine [E] | 36 / 475 € | 51 / 490 € | 36 / 475 € | 37 / 476 € | 50 / 489 € |
| New prints for the feeder | 0 g, 0 h | 0 g, 0 h | 0 g, 0 h | 42 g, 3 h | 91 g, 6.5 h |
| V2 prints [E] | 3.30 kg, 236 h | 1.55 kg, 111 h | 1.55 kg, 111 h | 1.55 kg, 111 h | 1.55 kg, 111 h |
| Parts over 235 mm | 8 | 3 | 3 | 3 | 3 |
| Extra laser beds | 0 | 5× 6 mm, 5× 3 mm | 2× 6 mm, 7× 3 mm, 1× 3 mm acrylic | 3× 6 mm, 3× 3 mm, 2× 1 mm PP | 4× 6 mm, 3× 3 mm |
| Travel round C2 / C3 / C4 | 255° / 255° / 279° | 253° / 218° / 244° | 256° / 218° / 244° | 255° / 218° / 244° | 253° / 218° / 244° |
| Jam risk | Low to medium | Medium | Low to medium | Low | Medium |

[E] are estimates. The price of a feeder is what its machine costs above the rows that all five share. Print time is at 14 g/h,
preparation and slow walls included. Every machine also needs 724 g (52 h) of prints below the plate. Beds are 400 × 300 mm.

- **`c1_c4`** is V2 as published, with its bulk cap on C1. Space claims only. Its printed bulk cap could be an eight-sided birch
  hopper instead: about 0.87 kg, 62 h and 4 € less [E], for four more laser beds. That is not modelled.
- **`step_feeder`**: three birch steps, 80 mm of stroke, the first and third against the second. Treads fall 15° forward, and
  each step arrives 1 mm above the next one. One NEMA 17 turns the crank shaft through a 3:1 belt. Line the sliding faces
  with 0.2 mm PTFE tape; the 0.5 mm side gaps are the calibration.
- **`paddle_wheel`**: a Ø268 mm birch drum with six tilted scoops turns on one M8 bolt and two 608 bearings. A fixed chute catches the pieces
  inside it and leaves through the clear 3 mm pane. The rubber drive wheel on its rim slips when something jams. The motor slides in slots to set its pressure.
- **`flatpack_helical`**: a lift-off cartridge. Two birch hoops with a flange, three combs, four flat split rings of 1 mm PP
  and a rolled 1 mm clear sheet; no part of it is printed. It lies on four rollers and only gravity holds it. Fill it on a table
  and set it down. To change a flight, undo four sheet screws and the three of an end: 2 to 3 minutes, not seconds. Emptying it is
  only tipping it.
- **`cleated_belt`**: the bottom of a narrow hopper is a belt at 40° with a cleat every 66 mm. Skirts lap its edges.

**NEVER laser-cut PVC.** It gives off chlorine gas, which harms people and the machine. The flights are PP, the window is
acrylic, and the rolled sheet is PETG or polycarbonate cut with a knife.

**Pre-screen.** The three open hoppers carry a lift-off birch grate with holes of 80 mm, which keeps out beams of 1×11 and longer
unless somebody pushes them through on end. An 88 mm beam can still pass a square hole diagonally.

**Stands of C2 and C3.** On the four new presets one sheet, `feeder_stands_3mm.dxf`, replaces V2's layout guides and printed legs.
Two panels meet in a T, screwed to the plate from below, and three loose keys cross them. Panel and key end in a tongue that fills the
20 mm socket of a V2 `support-dovetail-adapter`, and the adapter locks the key. C4 lies flat on the plate.

**Assembly.** Boards slot together with tabs and M3 screws whose nuts sit in T-shaped slots. No glue, no inserts: any board can be cut again alone.
`report` lists the holes for the feeder plate, in machine coordinates.

## Levels: 2+1, and 3+1

All presets have two upper levels of 8 × 45° bins and a bottom ring of 12 × 30° bins: 28 bins. A third upper
level is one more entry in the configuration:

```python
cfg = PRESETS["c1_c4"].with_(upper_bin_angles=(45, 45, 45))   # 36 bins
```

It adds one `level_pitch` of 194 mm to every height above the lowest level (plate at 852 mm, loading at 1.36 m)
and changes nothing below it. The tests build it for all five feeders and check interference, the Ø48 mm ball at every
mouth and the engineering report. The long upper walls of the chute then grow to 590 mm and no longer fit a 400 mm bed.

## What changed in v0.8

- Five feeders instead of two. The tube of 500 mm with a printed helix, its 2020 cradle and its long shafts are gone; `flatpack_helical` takes their place.
- C2 and C3 stand on laser-cut birch on every new preset. Only V2's stators are then larger than a 235 mm bed.
- New modules: `panels.py` turns one sketch per board into the solid and the DXF, with tabs, nut slots and nesting; `channels.py` holds the V2 envelopes and the stands.
- The BOM compares the feeders, and counts acrylic, PP and PETG sheets apart from birch.
- The viewer stores shared sub-assemblies once and loads a machine to the graphics card when it is first shown.

Frame, drum, chute, bins, belt, heights and drum angles are those of v0.7.

## Bill of materials

`bom.html` works offline on a phone. It starts with the comparison of the feeders. Below it, pick a feeder, search, filter by category, tick what you have, and export
a CSV. The ticks stay in the browser. `bom.json` has the same rows, and `index.html` links to everything.

`bom.py` walks the assembly and puts every solid in exactly one row; a part that it does not know stops the build. So
the counts of screws, profiles, boards, sheets and prints cannot drift from the model. Written by hand are only the
prices, which are **estimates [E]**, and what the CAD does not contain: electronics, tape, glue and the inside of the V2 channels.
Three V2 parts exceed a 235 × 235 mm printer bed: the 240 mm `stator`, the `layout-guide` (249 × 233 mm; 240 mm at 45°), and the `bulk-cap` (247 × 247 × 244 mm). They need a 256 mm bed, a FabLab or a print service. The `c1_c4` BOM also lists C1's three 228 mm 2020 extrusion support legs (`ext-2020-c1`, 0.68 m total) inside the V2 feeder section.

| 2+1 machine | `c1_c4` | `step_feeder` | `paddle_wheel` | `flatpack_helical` | `cleated_belt` |
|---|---|---|---|---|---|
| 2020 extrusion | 10.53 m | 10.53 m | 10.53 m | 10.53 m | 10.53 m |
| 3 mm birch, parts / blanks | 1.95 / 4.44 m² | 2.24 / 5.04 m² | 2.49 / 5.28 m² | 2.06 / 4.80 m² | 2.09 / 4.80 m² |
| 6 mm birch, parts / blanks | 0.31 / 0.48 m² | 0.70 / 1.08 m² | 0.43 / 0.72 m² | 0.45 / 0.84 m² | 0.62 / 0.96 m² |
| Other sheets | - | - | 1× 3 mm clear acrylic | 2× 1 mm polypropylene | - |
| Sawn boards | 0.51 m² | 0.51 m² | 0.51 m² | 0.51 m² | 0.51 m² |
| Printed, PLA / PETG, ABS or ASA | 129 / 595 g | 129 / 595 g | 129 / 595 g | 170 / 595 g | 219 / 595 g |
| Screws, nuts and T-nuts | 332 | 492 | 464 | 406 | 408 |
| Parts, all sections [E] | about 475 € | about 490 € | about 475 € | about 476 € | about 489 € |

A T-slot screw counts as two, the screw and its T-nut. Masses are at 60 % solid and leave out the V2 channels.

## Fasteners

Each fastener carries the code of what to buy, such as `m3_csk_10`, `m5_nut` or `2020_620`: size, head and length. Bolts
and nuts are named after it; a `t_slot_screw` carries the codes of its button-head or countersunk screw and of its T-nut.
A test checks that a fastener touches every part that is not glued, pressed in or meant to lift off.

- **Boards.** The feeder plate and the base board have countersunk M5 screws, flush with the top.
- **Feet.** An M5 × 20 screw in the core hole of each post. Tap those four holes M5.
- **Drive wheel.** Its four M5 screws are countersunk because the belt runs 1 mm above them. Clamp the wheel on the shaft
  before the deck goes on: the deck covers its two T-slot screws.
- **Turntable.** Drill four Ø5.5 holes in each ring. The outer edge of the turning ring has to overhang the fixed one, so
  that the nuts under it hang clear. Compare yours with the model before drilling.

## Layout

| File in `src/tinysorter_cad/` | Contents |
|---|---|
| `params.py` | `SorterConfig`: every dimension, plus the five presets and the drum angles that serve a bin |
| `core.py` | Materials, 2020 profile, nominal fasteners with their codes, fillets and small solid helpers |
| `bins.py` | Laser-cut bins: one flat sketch per panel feeds both the solid and the DXF |
| `drum.py` | Shaft with magnet cap, drive wheel, ribbed deck with locating rings, plywood hubs, bins, assembly gauge |
| `frame.py` | 2020 frame, bearing housing, sensor holder, NEMA 23 on its slotted bracket, belt and its tensioner, index sensor |
| `chute.py` | Laser-cut 90 × 90 mm chute in two parts, mouths, flaps, pivots and servo linkages |
| `panels.py` | Boards that slot and bolt together: joints, motors, axles, belt drive and nesting |
| `channels.py` | Envelopes of the V2 channels, and the birch stands of C2 and C3 |
| `step_feeder.py`, `paddle_wheel.py`, `flatpack_helical.py`, `cleated_belt.py` | The four new feeders |
| `feeder.py` | Picks the feeder of a preset, its sheets and its holes in the plate |
| `assembly.py` | Joins the sub-assemblies through joints; sets drum angle and open flap |
| `analysis.py` | Interference, clearance, mass, inertia, motor, belt, feeder drives, tipping and ball paths |
| `export.py`, `viewer.html` | GLB, STEP, DXF and HTML viewer |
| `bom.py`, `bom.html`, `index.html` | Bill of materials and landing page |
| `render.py` | Annotated PNG sheets |

To try a change, build a new configuration:

```python
from tinysorter_cad.analysis import report
from tinysorter_cad.params import PRESETS

cfg = PRESETS["c1_c4"].with_(upper_bin_angles=(45, 90))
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
| `bin_45deg_3mm.dxf` | 5 panels, one upper bin | 269 × 261 mm | 16 times |
| `bin_30deg_bottom_3mm.dxf` | 6 panels, one bottom bin | 355 × 273 mm | 12 times |
| `chute_upper_3mm.dxf` | The two sides of the upper chute | 396 × 221 mm | once |
| `chute_lower_3mm.dxf` | 4 walls of the cuff, 2 splice plates, and the outer wall of the upper chute | 396 × 281 mm | once |
| `hood_3mm.dxf` | 5 panels, mouth of level 2 | 384 × 220 mm | once |
| `hood_top_3mm.dxf` | 5 panels, mouth of level 1 | 370 × 183 mm | once |
| `bottom_deck_locators_3mm.dxf` | 3 inner and 3 outer ring segments | 289 × 291 mm | twice |
| `deck_ribs_6mm.dxf` | 12 ribs with their tabs | 309 × 270 mm | once |
| `bottom_deck_6mm.dxf` | Deck with its key slots | 580 × 580 mm | once |
| `hub_rings_3mm.dxf` | Ledge Ø200, step Ø143.4 and hook ring Ø143 of one upper level | 349 × 292 mm | twice (three times for 3+1) |
| `hub_assembly_gauge_3mm.dxf` | Two assembly tools | 106 × 227 mm | once |
| `feeder_stands_3mm.dxf` | Stands of C2 and C3, for the four plywood feeders | 398 × 297 mm | once |
| `<feeder>_…mm.dxf` | The boards of one feeder, nested; the end of the name says material and thickness | up to 399 × 299 mm | once each |

All are in millimetres, on the layer `CUT`, and the outlines already include half the kerf. Before
cutting a full set, measure your sheet and your laser's kerf, set `ply`, `kerf` and `joint_fit` in
`params.py`, and cut one bin. Only the deck needs a bed of 600 mm; everything else fits 400 × 300 mm, and a test
checks it. Outer corners are rounded in the files, and the hook roots have a radius of 0.8 mm against cracks. The outer wall of the upper chute shares a sheet with the cuff because three walls of 96 × 396 mm do not
fit one bed. The holes for M3 screws are cut as Ø3.2; countersink those that face the inside of the chute.

The laser cut pack is complete: 11 files for the machine and those of the chosen feeder. Every flat part in the 3D model has a
matching DXF, drawn from the same sketch as the solid, and a test compares them. Two
boards are sawn from thicker or larger stock and have no file: the 240 × 240 × 6 mm base
board and the 9 mm feeder plate with its chute opening. The rolled clear sheet of the cartridge, 585 × 391 mm, is cut by hand.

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
- **Two parts.** The walls butt at a height of 262 mm, above the rim of the bottom bins and below the lowest
  mouth. Inside, the two parts are one straight 90 × 90 mm bore without a step. Outside, a 3 mm splice plate with four
  M3 bolts bridges each side, and the lower bracket clamps the outer wall with four more. The inner wall of the
  cuff runs on 9 mm past the joint and centres the cuff between the upper sides. The cuff keeps the 96 × 96 mm section
  that the whole chute had at the rim.
- **Fastening.** Two printed angles hang the chute from the feeder plate and two brackets hold it to the chute
  post.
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
- **Flap on its rod.** File two flats, 0.5 mm deep and 15 mm long, into the Ø3 rod, 30 mm to either side of the middle of the
  flap and both on the same side. Push an M3 nut into each pocket on the back of the flap, slide the rod in with its flats
  towards the back, and tighten the two M3 × 5 countersunk screws from the sliding face, which you reach with the mouth
  off. Each closes a slit jaw onto its flat. Print the flap in PETG, because the jaws bend. The rod needs no drilled hole.
- **Pivots.** The Ø7 seats take flanged 3 × 7 mm bushings or 683ZZ bearings (3 × 7 × 3 mm).
- **Linkage.** Horn and crank arm are both 16 mm long and the pushrod is as long as the distance between their
  axes, so the flap turns exactly as far as the servo: 47°.

### Taking the chute out

Neither way loosens the frame, and a test moves the parts along both paths.

The cuff alone, for cleaning or to clear a jam at the bottom:

1. Lift off the bottom bins. The upper bins and the mouths can stay.
2. Take out the lower screws of the joint: two in each splice plate and two in the lower bracket.
3. Lower the cuff 30 mm and slide it out sideways, away from the arms of the brackets (+Y, the servo side). The splice plates
   stay on the upper chute.

The whole chute, with its mouths, flaps and servos:

1. Unplug the servos and lift off all bins.
2. Undo the four screws through the feeder plate and the T-slot screw of each bracket.
3. Lower the chute 32 mm, move it 45 mm sideways (+Y) past the post, then 25 mm towards the drum, and
   slide it out along +Y.

## Shaft and grid

The bin walls stand on a grid of 15° that starts at a face of the 2020 shaft. At 0°, 90°, 180° and 270° an upper
divider, a bottom divider and a deck rib lie in one plane with a T-slot, so a straight edge laid on the
shaft shows whether a hub or the deck sits square. All bores in the drum are square to the same faces.

At a drum angle of 0° a divider points at the chute. `upper_index_deg` (−22.5°) and `bottom_index_deg` (−15°)
bring bin number 1 of either kind square to it; each further bin is 45° or 30° more in the same direction. A
level with bins of another size needs its own angle: half the bin angle, turned back. The
CAD model, the GLB and STEP files and the viewer all start at `upper_index_deg`.

## Shaft head and motor

The magnet cap embraces the end of the 2020 shaft and seats on it. Its walls are at least 4.0 mm thick, an M3 grub screw
with a captured nut locks it, and it turns
1.5 mm clear of the bearing housing. The sensor holder drops 2 mm into a round
register in the bearing housing, which fixes both its centre and the 1.5 mm gap to the magnet (the AS5600 asks
for 0.5 to 3 mm). Its four screws undone, it lifts over the magnet and comes out through the side window.

The motor slides ±9 mm along the belt before its four M5 bolts are tightened (two M5 × 20 and, through the slide of the
tensioner, two M5 × 25). The boss of the motor face moves in
a 2 mm deep recess and not in a through slot: two bolts lie on the belt axis, and a Ø38.1 slot of that length
would cut away the plate under them.

### Motor bracket

- **Material: print `motor_bracket`, `tensioner_slide`, `bearing_housing`, `as5600_holder`, `top_collar`, `magnet_cap` and
  `drive_wheel_188t` in PETG, ABS or ASA, not in PLA.** A NEMA 23
  reaches 50 to 65 °C, and PLA creeps at that temperature under the constant pull of the belt. Use at least five walls
  and 40 % infill, and print the bracket with the motor plate on the bed: it then needs no support under the plate.
- **Four M5 screws** hold it to T-nuts in the two base beams, two in each. All are reached from above through the legs.
- **Ribs.** One at the outer edge of each leg and one in the middle of the second leg tie the plate to the foot of the
  legs. The boss of the tensioner does the same job on the first leg. All stay clear of belt, pulley, nuts and a
  14 mm socket over the whole stroke. No wall is under 5 mm.

### Belt and tensioner

The pitch length of the belt, for 188 and 20 teeth with 2 mm pitch, follows from the distance between the axes:

| Motor in its slots | Pitch length |
|---|---|
| −9 mm, towards the drum | 938.97 mm |
| 0 | 956.78 mm |
| +9 mm, away from the drum | 974.60 mm |

A standard **`960-2GT-10`** closed belt (480 teeth, 10 mm wide) is taut at **+1.6 mm**, near the middle of the slots. A
**`950-2GT-10`** (475 teeth) is taut at −3.4 mm.

An M5 × 40 cap screw pulls the motor away from the drum, parallel to the belt axis. Its head bears on a boss of the bracket.
Its nut sits in a small printed slide under the motor plate, which also holds the nuts of the two outer motor bolts, so
nothing can turn. The nut has to be in the slide and not in the bracket, because a screw that pulls needs its nut in the
part that moves. The screw runs 20 mm beside the belt axis: on the axis itself the corner post would block the key.

1. Drop an M5 nut into the slide from above and press two into its underside. Hold the slide under the plate and start
   its two M5 × 25 bolts through the motor flange, then the other two motor bolts.
2. Slide the motor towards the drum and put on the belt. Leave the four bolts just loose enough to slide.
3. From outside the corner, put a straight 4 mm hex key into the tensioner screw, beside the post. Clockwise tightens the belt.
4. Count the turns from the point where the belt stops sagging, 0.8 mm each, or pluck the belt and note its pitch, so that you can
   repeat the setting. Then tighten the four motor bolts. They carry the load; the tensioner only sets it.

## Rule: no helical threads

**Never model a helical thread on a screw or a nut.** Use smooth cylinders of nominal
diameter, cones for countersunk heads and hexagonal prisms. Threads make every file heavier and every check
slower, and they tell the maker nothing that "M3" does not. A test enforces it. The flights of the
cartridge are a working surface, not a thread.

## The four-layer feedback loop

Each layer catches what the previous one cannot. Run all four after any change.

1. **Exact geometry** (`uv run pytest`): solid-to-solid interference over several drum angles and
   flap positions, the four feeders in several poses, the whole stroke of the linkage, of the motor slots and of the belt tensioner, clearances, wall thickness, bin
   retention, export round trips. Balls of Ø48 mm (upper bins) and
   Ø80 mm (bottom ring, every new feeder to C2) are moved along the piece's path and must touch nothing.
   Positive controls prove that the interference and ball checks can fail.
2. **Physics** (`uv run tinysorter-cad report`): mass, inertia, motor, belt and tipping margins measured
   on the solids.
3. **Rendered sheets** (`uv run tinysorter-cad render`): open all five PNGs and look for floating,
   inverted or misplaced parts, which numbers do not show.
4. **Human review** (`viewer.html`, or STEP in a CAD program): proportions, ergonomics and assembly.

None of this replaces a prototype: friction, bounce, jams and plywood tolerance are not modelled.

## Assumptions

- Mass uses effective densities per material (`core.py`). Printed parts count as about 60 % solid.
- Loose LEGO is 0.26 kg/L. A full bin is filled to 5 mm below its front rim and slopes up at 25°.
- Worst case for a bin on a table: the same LEGO packed against the front wall, with the free surface starting at
  the front rim and falling inward as steeply as it takes (53° at a quarter load). Loose LEGO would slide back.
- The NEMA 23 delivers half of a 1.2 N·m holding torque while moving; friction is 0.2 N·m at the drum.
- The tumbling load is taken to lean 40° in the cartridge, with 0.83 kg of LEGO and rubber at μ = 0.7. Half of the
  0.4 N·m holding torque of a NEMA 17 leaves margins of 1.5 (steps), 3.0 (wheel), 2.4 (cartridge) and 3.2 (belt).
  The loads on treads, scoops and cleats are assumptions, named in `report`.
- GT2 belt is rated at 111 N per 25.4 mm of width, so 44 N at 10 mm. This is scaled from a general figure, not
  taken from a 10 mm data sheet.
- Screws and nuts are smooth nominal shapes. Those inside the V2 channels, wiring,
  guards and control electronics are not. Sensors and servos are envelopes.

## Known limits

- **Bottom bins need accurate indexing.** At the innermost edge of the 90 mm stream the 30° dividers are
  only 1.95 mm away, so the drum must stop within about ±0.6°. The AS5600 resolves 0.09°.
- **Upper and bottom bins are served at different drum angles**, because both follow the same 15° grid: at
  −22.5° and every 45° from there above, at −15° and every 30° below. Software must turn the drum for each.
- **The mouths of the upper bins are 55 mm high.** A Ø48 ball passes with about 7 mm to spare. Longer pieces
  pass lying along the slide, but anything over about 50 mm in all three directions must go to the bottom ring.
- **The joint of the chute is only as flush as the plywood.** The model has no step, but sheets vary in thickness and
  warp. Break the upper inside edges of the cuff lightly with sandpaper, and feel for a lip after assembly.
- **Slant, stability and pitch.** At 22° an upper bin on a table keeps 18.8 mm of tipping margin with a normal full
  load, 17.4 mm brim-full with a flat top, 15.8 mm with half a load packed forward and 14.8 mm with a quarter.
- **A stall can overload the belt.** Turning the full drum 180° in 2 s pulls about 26 N, but the motor at its
  assumed torque limit pulls 94 N, above the 44 N rating. Limit the motor current and acceleration.
- **The tensioner can overload the belt.** An M5 screw pulls far harder than the 44 N rating. Stop as soon as the belt is taut.
- **The motor bracket is not calculated for creep.** Its shape is stiffer than in v0.5, but no load or temperature was
  simulated. Check the belt tension again after the first day of warm running.
- **The motor shaft reaches 13 mm into the pulley,** past the middle of the belt, with a 24 mm shaft. Measure yours.
- **The rings hold a bottom bin only 3 mm deep.** They locate it; they do not lock it.
- **The flap hangs on two clamp jaws.** Their grip is not calculated. Check for slip and play
  after some thousands of strokes, and the 0.5 mm side gap after a humid week: plywood moves.
- **The turntable is an assumption.** The rings of a real 200 mm Lazy Susan differ; see the note under Fasteners.
- **The deck is one Ø600 piece of 6 mm plywood**, too large for most hobby lasers. Order it, or rout it.
- **All ways into C2 are estimates.** The ball follows an assumed fall line. Try each discharge with real pieces first.
- **Shorter travel in the new layout.** The chain swings round the plate to make room, so pieces go round about 253° to 256° of C2, 218° of C3 and
  244° of C4, against 255°, 255° and 279° in V2. That leaves less distance to separate them. Test this before building.
- **Small hoppers.** The new feeders hold 2.9 to 3.6 L against 8.5 L on C1: they need filling more often.
- **Steps.** The hand-over between steps is not simulated. Plywood that swells closes the side gaps. The cranks and the belt need a guard.
- **Paddle wheel.** Pieces over about 50 to 70 mm may not fit between two scoops. The spokes pass the feed window: a place to pinch fingers
  or beams. It hangs on one side on one bolt; the play of the two bearings shows at the rim.
- **Cartridge.** With dusty rubber (μ = 0.4) the grip is only 1.2 times what is needed: wipe the rollers. The last pieces stay in a pocket of 16 mm behind the first flight.
- **Cleated belt.** Small pieces can stick to the belt and ride back under the lip. The cleats and the seam of the belt depend on what you can buy.

The V2 channel positions come from Sorter V2 by Basically Technologies LLC and its contributors. See
[ATTRIBUTION.md](../ATTRIBUTION.md) for credits and licence terms.
