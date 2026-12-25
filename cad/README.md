# tinysorter CAD

Parametric 3D model of the inverted-drum sorter, written in Python with
build123d. It is a concept model for review: nothing has been
built. The V2 channels above the plate are envelopes, not printable parts; the stave cartridge is made of real parts.

## Quick start

Requires `uv`. It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad build          # two GLBs, all laser DXFs, viewer.html, the BOM and index.html
uv run tinysorter-cad build --step   # the same plus STEP AP242, for SolidWorks and others
uv run tinysorter-cad render         # six PNG review sheets; run it alone, it needs all cores
uv run tinysorter-cad report         # masses, inertia, motor and tipping margins (JSON)
uv run tinysorter-cad bom            # only bom.json, bom.html and index.html, and the totals
uv run pytest                        # every geometry and physics check, one process per core
```

After a small change, run only the tests of the part that you touched. Each test has exactly one subsystem marker,
and those that take long are marked `slow` as well:

```bash
uv run pytest -m drum                # drum, hubs, deck and bins
uv run pytest -m frame               # frame, belt drive, shaft head, fasteners
uv run pytest -m chute               # chute, mouths, flaps and linkages
uv run pytest -m feeder              # cartridge, cradle, gear, stands, drill template
uv run pytest -m bom                 # bill of materials, its page and pictures
uv run pytest -m export              # GLB, STEP, DXF, viewer and report
uv run pytest -m "drum and not slow" # the quick ones among them
```

Run the whole suite before you hand anything over.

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
lower part of the page; `Hide` gives the whole page to the model and `Controls` brings the panel back. The canvas
is absolutely positioned inside `#view` with `min-height: 0; overflow: hidden`, so toggling the panel never loops
with high-DPI backing buffer sizes.

The header links to `index.html`, `bom.html` and the GitHub repository (every published HTML page carries that
single repo link, with no external scripts, styles or assets).

**Setting the centre.** Double-tap a point on a touch screen: it pulses once and the view glides until it is in the middle, just as
after a click of the middle mouse button. With a part selected, the `Center` button at the lower left does the same for the middle of that part.

The header shows the version of the model, such as `v0.12.0`. It comes from the installed package, so the page cannot claim another one.

### Specification tree

The tree on the left is the real assembly tree, with the labels used in the GLB and STEP files. Every part
that is made or bought is a leaf of its own, with one material, grouped by sub-assembly. Only units that nobody
takes apart, such as a servo or the sensor board, are one leaf in two colours. Open a branch with `▸`. A checkbox hides or shows everything below it, and shows a dash when only some of it is
visible, so you can hide one bin, a level, a hood or a feeder channel. Hovering or clicking a name
highlights the part; clicking a part in the view finds it in the tree.

The page opens with an upper bin square to the chute, at a drum angle of −22.5°. `Bottom bins −15°` turns the
drum to the position where a bottom bin is square under the chute, and `Upper bins −22.5°` turns it back. On
`stave_helical`, a **Helical angle** slider (`0°–360°`) rotates the cartridge barrel and the meshed `drive_pinion`
(with its grub screw and captured nut) at the exact −84:20 ratio. For
scripted screenshots the page accepts
`?variant=stave_helical&proj=persp&nav=standard&view=Front&angle=-15&helix=45&flap=2&human=1`.

The `.glb` files keep part names, hierarchy and colours and open in Blender, Windows 3D Viewer or
any glTF viewer.

**Highlight from a link.** `?focus=<row of the BOM>`, as in `viewer.html?variant=c1_c4&focus=m5_tnut`, marks every
part of that row at once. They show through the rest, which turns pale; the view moves to them, tiny ones get a ring, and the tree
opens at the first. `Clear` or `Esc` ends it. `?select=` does the same, and both also take a path of the tree, such as
`?select=drum/level_1/hub`, or the name of a part, such as `?focus=cartridge_back_cap`. A loose tool marks the part that it is used on. The buttons in `bom.html` use these links.

## Two feeders

The machine below the 658 mm plate is the same in both presets. Each feeder drops into C2 of Sorter V2, and C2 → C3 → C4
keep V2's 80 mm drops and centre distances. `bom.html` opens with this comparison, and `detail_cartridge_and_drive.png` shows the closed
end, the gear, the baffles and the drum drive from close up.

| | `c1_c4` | `stave_helical` |
|---|---|---|
| Label | V2 C1–C4 | Stave helix (removable cap) |
| Barrel | - | 280 mm, 8 birch staves |
| Closed end | - | 3 mm cap, four M3, outside the 280 mm |
| Loading height | 1163 mm | 764 mm |
| Hopper | 8.5 L | 2.2 L that tumble, 2.8 L up to the lip |
| Whole machine, exact count [E] | 463 € | 466 € |
| Whole machine, small hardware in packs with spares [E] | 490 € | 498 € |
| Whole machine in packs and kits [E] | 396 € | 399 € |
| New prints for the feeder | 0 g | 18 g, 1.3 h |
| V2 prints [E] | 3.30 kg, 236 h | 1.55 kg, 111 h |
| Parts over 235 mm | 8 | 3 |
| Extra laser beds, tools included | 0 | 6× 6 mm, 5× 3 mm |
| Travel round C2 / C3 / C4 | 255° / 255° / 279° | 260° / 250° / 270° |
| Torque margin of the feeder motor | - | 3.6 |
| Jam risk | Low to medium | Low to medium |

[E] are estimates. Print time is at 14 g/h, preparation and slow walls included. Every machine also needs 707 g (51 h) of prints below
the plate. Beds are 400 × 300 mm. C2 is measured from where an Ø80 ball lands. Pieces that ride 35° up the wall land about 35° closer to the exit.

- **`c1_c4`** is V2 as published, with its bulk cap on C1. Space claims only. Its printed bulk cap could be an eight-sided birch
  hopper instead: about 0.87 kg, 62 h and 4 € less [E], for four more laser beds. That is not modelled.
- **`stave_helical`**: a cartridge of flat birch. Eight 3 mm staves stand edge to edge in two octagonal 6 mm hoops, `cartridge_rear_hoop` and
  `cartridge_gear_hoop`. Nothing in it is printed, glued, bent or clear, so you see the load only through the mouth.

**The removable cap.** `cartridge_back_cap` closes the rear hoop. Eight M3 screws go in from behind: the four M3 × 16 at the even
places run through cap, hoop and lock ring, and the four M3 × 12 between them, under the cap, hold only hoop and lock ring. So
the cap comes off with four screws and the barrel stays whole. The cap lies behind the staves and adds 3 mm: the barrel is 280 mm long, the cartridge 283 mm.

**How the staves are locked.** Next to each hoop every stave has a notch in both edges. A lock ring, 6 mm `cartridge_flange` in front and 3 mm
`cartridge_rear_lock` at the rear, slides on over the flats, turns by 22.5° until its eight teeth stand in the notches, and is bolted
to the hoop: the staves can then move neither way. Order: staves into the hoops, lock rings on, then the baffles from the inside, starting
at the closed end.

**Stepped baffles.** Thirteen straight 3 mm baffles stand in slanted slots at 17.8° and meet in mitred butt joints at the corners of the
barrel. At the wall each starts 1.5 mm lower than the last one ends, so a piece on its way to the mouth steps down there. Nothing has to be
wedged between them: no slit along a mitre is wider than 1.5 mm, less than half of the thinnest LEGO plate, 3.2 mm.
A flat board climbs less near the axis than at the wall, so the step cannot be the same all along the mitre: it shrinks to nothing 6 mm from the
wall, and at the crest, 23 mm from it, the next board stands 4.6 mm *higher*. Small pieces ride at the wall; a large one may turn over there.

**Cradle.** Two yokes, two stringers, three idlers on 608 bearings and one pinion. The cartridge lies on them by its own
weight and lifts straight off with one hand: no belt, no screw, no latch.

**Gear and rolling track.** The 84 teeth of the 6 mm gear hoop and the 20 teeth of the printed pinion are standard 20° involutes of module 2.5,
with full addendum and dedendum and six cuts in each flank. The contact ratio is 1.69 and the tips of the pinion are 1.74 mm wide. The teeth stand 2.5 mm proud of
the `cartridge_flange` beside them, whose Ø210 rim is a true circle. The front idler and the plain shoulder of the pinion roll on that
rim, on the pitch circles of the gear: they carry the weight and set the centre distance of 130 mm, and the teeth only push. Dust cannot make it slip. Backlash is
0.3 mm, all taken from the birch teeth: if your laser's kerf makes it bind, change `BACKLASH` in `short_helical.py`.
It has no torque limit: set the current of the TMC2209 so that the motor stalls before a tooth breaks, and use its stall detection.

**Rear thrust roller.** The tube slopes down towards its closed end, so it pushes backwards with about 5 N. A fourth 608 on a birch `thrust_post`, tabbed into the
low yoke and screwed to the sub-plate, touches the middle of the cap and takes that, and it keeps the cartridge from tipping back. It stands 5.5 mm beside the axis: exactly on
it the bearing would not turn but scrub. Lifted straight up, the cartridge moves away from it, and a test checks that nothing blocks the way.

**Spare holes.** The high yoke, both stringers, the sub-plate and the upper chute walls have patterns of unused Ø3.2 mm holes, for a sensor, a cable clip or a guard.
Each keeps at least 3 mm of wood to everything else that is cut.

**Table sieve.** `table_sieve_3mm.dxf` is a loose birch disc. Stand the cartridge on its closed end, lay the sieve on the mouth and
pour. It keeps out what is wider than 79 mm; a long thin beam can still go through on end. Take it off before you load the cartridge.

**Layout.** `chain_bearings` and `tube_heading` in `params.py` come from a search over the plate. The Ø80 ball passes
0.1 mm under the camera ring of C2, which is only an envelope here: measure the real one.
The cameras of C3 and C4 see their whole channel. There is no guide at the mouth: whatever drops off its lower edge, up to 40° to
either side of the lowest line, lands inside C2. A piece carried higher than that could fall on the plate, so try the discharge with real pieces first.

**NEVER laser-cut PVC.** It gives off chlorine gas, which harms people and the machine. The cartridge is birch only.

**Stands of C2 and C3.** With the cartridge one sheet of 6 mm birch, `feeder_stands_6mm.dxf`, replaces V2's layout guides and printed legs.
Two panels meet in a T, screwed to the plate from below, and three loose keys cross them. Panel and key end in a tongue that fills the
20 mm socket of a V2 `support-dovetail-adapter`, and the adapter locks the key. C4 lies flat on the plate.

**Sub-plate.** The cradle stands on `feeder_subplate_6mm.dxf`, held from below by six flush M3 screws. Four M5 × 25 bolts on a rectangle of
180 × 130 mm fix it to the feeder plate, with their nuts below. Undo them, and cradle, thrust post and motor come off as one unit.
The stringers are 6 mm shorter for it, so the loading height is still 764 mm. It clears the top beams, the chute opening by 19 mm and the stand of C2 by 8 mm.

**Room for V2's C1.** A V2 C1 would fit on another sub-plate with the same four holes; that plate is not drawn. At V2's 200.5 mm from C2 and as far
before its exit as in V2, the centre of C1 is at x 116.1, y −178.9 mm in the machine. `report` measures, and a test checks:

| From C1 | To | Clearance |
|---|---|---|
| Body, r 120 with its hopper | C2 with its camera | **2.5 mm**, as close as in V2: C1 hangs over C2 |
| Body | C3, C4 | over 40 mm |
| Body, in plan | Inner faces of the top beams | 11.1 mm |
| Legs, on a circle of 100 mm | C3, C4 and the stand of C3 | over 40 mm |
| Legs | Chute opening | 38.7 mm |
| Legs | C2 and its stand | free over 285° of the circle; V2's three legs 90° apart fit at 200°, 290° and 20°, with over 40 mm |

**Drill template.** `drill_template_3mm.dxf` is a tool, cut once in 3 mm birch. Join its two halves by the dovetails, lay them on the feeder plate over the
97 × 97 mm chute opening, and push the three keys through the slots into the opening: two side by side and one across, they centre it and keep it square. Mark or drill
Ø3.2 mm through its ten holes, three for each stand and four for the sub-plate, then open those four to Ø5.2 mm. In the files every hole is within 0.01 mm
of its place. On the bench the play of the keys lets the whole template turn by up to 0.14°, or 0.8 mm at the farthest hole. All ten
holes then move together, so stands and sub-plate stay true to each other.

**Assembly.** Boards slot together with tabs and M3 screws whose nuts sit in T-shaped slots. No glue, no inserts: any board can be cut again alone.
`report` lists the holes for the feeder plate, in machine coordinates.

## Printing without supports

Every new printed part lies on the bed as below and needs no support. `test_printed_parts_need_no_supports` measures 0 mm² for each: no
flat or curved face steeper than 45° that starts more than 0.8 mm over the bed; only level holes up to Ø8 mm are bridged.
The V2 channels are not part of this.

| Part | On the bed | Material | Thinnest wall | What makes it work |
|---|---|---|---|---|
| `motor_bracket` | upside down, motor plate down | PETG | 4.1 mm | flat plate, birch shim round the motor boss, 45° screw seats |
| `tensioner_slide` | upside down, sliding face down | PETG | 3.7 mm | nut slot ends in a 45° V |
| `bearing_housing` | as it hangs, slab down | PETG | 5.5 mm | columns from the bed, cone over the bearing, screws from below |
| `as5600_holder` | upside down, flat top down | PETG | 3.0 mm roof | nuts sit on 45° cones, conical hollow |
| `magnet_cap` | upside down | PETG | 2.3 mm | 45° cone on top, coned magnet seat |
| `shaft_coupler` | upright, flange down | PLA | 4.8 mm | full-height flats under the washers |
| `shaft_collar`, `top_collar` | either way up; upright | PLA; PETG | 3.0; 3.5 mm | full-height flats under the washers |
| `drive_wheel_188t` | flange with the flag down | PETG | 1.7 mm rim | the upper flange is a 45° cone |
| `flap_panel` | standing on its free edge, with a brim | PETG | 1.6 mm jaws | - |
| `chute_flange_left`, `_right` | on end, the L down | PLA | 5.0 mm | - |
| `chute_bracket` | on the face against the chute | PLA | 4.9 mm | - |
| `servo_standoff` | standing on end | PLA | 2.5 mm | - |
| `drive_pinion` | teeth down, hub up | PETG, 100 % solid | 1.74 mm tooth tips | every step above is smaller |

Two spots are thinner. The pilot holes of the M2 screws in `as5600_holder` run out 1 mm beside its conical hollow, and the wheel has
1.2 mm of print beside the countersinks in its 3 mm foot. The flap keeps 1.5 mm between slit and sliding face, because the rod leaves no more room.

**Fits.** Printed seats have more play than cut ones: 0.125 mm a side for the 6807 bearing (Ø34.75 journal, Ø47.25 seat), 0.1 mm for the magnet (Ø8.2),
0.15 mm for the spigot of the sensor holder, and 20.4 mm for every square bore on the 2020 shaft. Boards that slot together dry, as in cartridge, cradle, stands and drill template,
use `dry_fit` = 0.08 mm; bins, mouths and chute use `joint_fit` = 0.15 mm. The staves have 0.28 mm to the flats of their hoops.

## Levels: 2+1, and 3+1

All presets have two upper levels of 8 × 45° bins and a bottom ring of 12 × 30° bins: 28 bins. A third upper
level is one more entry in the configuration:

```python
cfg = PRESETS["c1_c4"].with_(upper_bin_angles=(45, 45, 45))   # 36 bins
```

It adds one `level_pitch` of 194 mm to every height above the lowest level (plate at 852 mm, loading at 1.36 m)
and changes nothing below it. The tests build it for both feeders and check interference, the Ø48 mm ball at every
mouth and the engineering report. The long upper walls of the chute then grow to 590 mm and no longer fit a 400 mm bed.

## What changed in v0.12

- Two presets instead of four. `short_stave_removable` is now `stave_helical`; the fixed and the rolled cartridge are gone.
- Standard 20° gear with a round rolling track beside it, a rear thrust roller, and stepped baffles without risers. The discharge guide is gone.
- A NEMA 17 turns the drum, the same motor as in the feeder. The compact bracket has wide washers over its slots.
- The belt runs 1.5 mm higher in its wheel, whose rim is 1.7 mm thick instead of 0.55 mm. The deck and the lowest level stand 2 mm higher for it.
- Thicker walls and bridges, looser printed fits, captive nuts in the sensor holder, spare M3 holes.
- Flat washers are modelled and counted, and the BOM has both the exact count (`Used`) and what to buy (`Order`).
- Viewer: version badge, `Center` button and double-tap. Tests: subsystem markers, and one process per core.

Before that: v0.11 brought the stave barrel, the sub-plate and the drill template; v0.10 the pictures in the BOM and the links into the viewer;
v0.9 the geared hoop, prints without support and the pack prices.

## Bill of materials

`bom.html` works offline on a phone. It starts with the comparison of the two feeders. Below it, pick a feeder, search, filter by category, tick what you have, and export
a CSV with both counts. The ticks stay in the browser.

**Used and Order.** `Used` is the exact count on the model. `Order` is what to buy: for screws, nuts, washers, T-nuts, corner brackets, bushings, 608 bearings
and shims a fifth more, rounded up to a pack of 5, 10, 20, 25, 50 or 100, and to whole packs of 50 beyond that. For everything else the two are the same. The page and the CSV show the
price and the number of pieces for both.

`bom.json` has the same rows, and `index.html` links to everything.

`bom.py` walks the assembly and puts every solid in exactly one row; a part that it does not know stops the build. So
the counts of screws, profiles, boards, sheets and prints cannot drift from the model. Written by hand are only the
prices, which are **estimates [E]**, and what the CAD does not contain: electronics, tape, glue and the inside of the V2 channels.
Three V2 parts exceed a 235 × 235 mm printer bed: the 240 mm `stator`, the `layout-guide` (249 × 233 mm; 240 mm at 45°), and the `bulk-cap` (247 × 247 × 244 mm). They need a 256 mm bed, a FabLab or a print service. The `c1_c4` BOM also lists C1's three 228 mm 2020 extrusion support legs (`ext-2020-c1`, 0.68 m total) inside the V2 feeder section.

| 2+1 machine | `c1_c4` | `stave_helical` |
|---|---|---|
| 2020 extrusion | 10.53 m | 10.53 m |
| 3 mm birch, parts / blanks | 1.95 / 4.44 m² | 2.23 / 5.04 m² |
| 6 mm birch, parts / blanks | 0.31 / 0.48 m² | 0.55 / 1.20 m² |
| Sawn boards | 0.51 m² | 0.51 m² |
| Printed, PLA / PETG | 151 / 555 g | 151 / 573 g |
| Fasteners, washers and T-nuts included, Used | 411 | 568 |
| All small hardware, Used / Order | 443 / 735 | 612 / 960 |
| Parts, all sections, Used / Order [E] | about 463 / 490 € | about 466 / 498 € |

**Pictures.** `thumbs.py` draws them as vectors straight from the triangles of the solids; nothing has to be installed for it, and the
page still needs no network. On the left is the part in the colours of the model, printed parts as they lie on the bed; for a DXF, its nested outlines
on a dashed 400 × 300 mm sheet (600 × 600 mm for the deck). On the right the whole machine in grey with every piece of the row in orange. Pieces of a few
pixels get a dot, and rings where there are few groups. What the CAD does not contain has a symbol marked "not in 3D CAD" and
an "approx. zone (not modeled)": **these zones, the 200 × 120 mm electronics bay among them, are suggestions, not a design.**
A row that cannot be drawn or placed stops the build. The pictures are only in `bom.html`: each backdrop once per machine and equal pictures
once for all, about 1.2 MB in all. `bom.json` stays short and readable.

**Packs and kits [E].** The rows of the list stay exact, piece by piece. Below them `bom.html` shows the same machine bought in packs, and counts
a pack only if it is cheaper for one machine: about 399 € instead of 466 € for `stave_helical`. One pack of five NEMA 17 for 20 € covers
every stepper: C2, C3, C4, the roller and the drum. The optional cuts (cardboard bins, no corner brackets, a hub you
have) bring it to about 376 €. Full sheets of birch and M3 assortments only pay from the second or third machine on.
**The certified external 24 V 120 W power supply is never on a list of cuts,** and a test checks it. A machine for a
classroom always has its guard and interlock.

A T-slot screw counts as two, the screw and its T-nut. Masses are at 60 % solid and leave out the V2 channels.

## Fasteners

Each fastener carries the code of what to buy, such as `m3_csk_10`, `m5_nut` or `2020_620`: size, head and length. Bolts
and nuts are named after it; a `t_slot_screw` carries the codes of its button-head or countersunk screw and of its T-nut.
A test checks that a fastener touches every part that is not glued, pressed in or meant to lift off.

- **Washers.** Every socket head and every free nut on wood or print bears on a flat washer, `m3_washer` or `m5_washer` (DIN 125). The four motor screws, which
  cross slots, have wide ones, `m3_penny` (DIN 9021). Countersunk heads and nuts held in a pocket have none. A test checks that each nut is full of thread.

- **Boards.** The feeder plate and the base board have countersunk M5 screws, flush with the top.
- **Feet.** An M5 × 20 screw in the core hole of each post. Tap those four holes M5.
- **Drive wheel.** Its four M5 screws are countersunk because the belt runs 2.5 mm above them. Clamp the wheel on the shaft
  before the deck goes on: the deck covers its two T-slot screws.
- **Turntable.** Drill four Ø5.5 holes in each ring. The outer edge of the turning ring has to overhang the fixed one, so
  that the nuts under it hang clear. Compare yours with the model before drilling.

## Layout

| File in `src/tinysorter_cad/` | Contents |
|---|---|
| `params.py` | `SorterConfig`: every dimension, plus the two presets and the drum angles that serve a bin |
| `core.py` | Materials, 2020 profile, nominal fasteners with their codes, fillets and small solid helpers |
| `bins.py` | Laser-cut bins: one flat sketch per panel feeds both the solid and the DXF |
| `drum.py` | Shaft with magnet cap, drive wheel, ribbed deck with locating rings, plywood hubs, bins, assembly gauge |
| `frame.py` | 2020 frame, bearing housing, sensor holder, NEMA 17 on its slotted bracket, belt and its tensioner, index sensor |
| `chute.py` | Laser-cut 90 × 90 mm chute in two parts, mouths, flaps, pivots and servo linkages |
| `panels.py` | Boards that slot and bolt together: joints, motors, axles and nesting |
| `channels.py` | Envelopes of the V2 channels, and the birch stands of C2 and C3 |
| `short_helical.py` | The stave cartridge, its gear and track, cradle, thrust roller, sub-plate and table sieve |
| `feeder.py` | Picks the feeder of a preset, its sheets, its holes in the plate and the drill template for them |
| `assembly.py` | Joins the sub-assemblies through joints; sets drum angle and open flap |
| `analysis.py` | Interference, clearance, mass, inertia, motor, belt, feeder drives, tipping and ball paths |
| `export.py`, `viewer.html` | GLB, STEP, DXF and HTML viewer |
| `bom.py`, `bom.html`, `index.html` | Bill of materials and landing page |
| `thumbs.py` | The two pictures of every row of the BOM, in plain Python |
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
| `hub_assembly_gauge_3mm.dxf` | Two assembly tools and the shim of the motor | 153 × 227 mm | once |
| `feeder_stands_6mm.dxf` | Stands of C2 and C3 | 398 × 296 mm | once |
| `feeder_subplate_6mm.dxf` | Sub-plate under the cradle | 226 × 184 mm | once |
| `table_sieve_3mm.dxf` | Loose sieve for filling the cartridge, a tool | 210 × 210 mm | once |
| `drill_template_3mm.dxf` | Two halves and three keys, a tool for the ten holes in the feeder plate | 398 × 299 mm | once |
| `stave_helical_1_3mm.dxf` to `_3_3mm.dxf` | Staves, baffles, cap and rear lock ring | up to 388 × 281 mm | once each |
| `stave_helical_1_6mm.dxf` to `_4_6mm.dxf` | Yokes, stringers, thrust post, hoops, rolling track and roller cores | up to 399 × 266 mm | once each |

All are in millimetres, on the layer `CUT`, and the outlines already include half the kerf. Before
cutting a full set, measure your sheet and your laser's kerf, set `ply`, `kerf`, `joint_fit` and `dry_fit` in
`params.py`, and cut one bin. Only the deck needs a bed of 600 mm; everything else fits 400 × 300 mm, and a test
checks it. Outer corners are rounded in the files, and the hook roots have a radius of 0.8 mm against cracks. The outer wall of the upper chute shares a sheet with the cuff because three walls of 96 × 396 mm do not
fit one bed. The holes for M3 screws are cut as Ø3.2; countersink those that face the inside of the chute.

The laser cut pack is complete: 11 files for the machine and those of the chosen feeder. Every flat part in the 3D model has a
matching DXF, drawn from the same sketch as the solid, and a test compares them. Two
boards are sawn from thicker or larger stock and have no file: the 240 × 240 × 6 mm base
board and the 9 mm feeder plate with its chute opening.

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

The magnet cap embraces the end of the 2020 shaft and seats on it. Its walls are at least 2.3 mm thick, an M3 grub screw
with a captured nut locks it, and it turns
1.5 mm clear of the bearing housing. The sensor holder drops 2 mm into a round
register in the bearing housing, which fixes both its centre and the 1.5 mm gap to the magnet (the AS5600 asks
for 0.5 to 3 mm). Its roof is closed but for a pocket for the chip, 3 mm thick, and holds the board
with two M2 × 6 screws. Its four M3 × 30 screws come from below into nuts that are captive in the roof, so nothing has to be held in the 16 mm under
the gantry beam. The screws out, it lifts over the magnet and comes out through the side window.

The drum motor is a NEMA 17: 42.3 mm square, holes on a 31 mm square, Ø22 mm boss, Ø5 mm shaft. It slides ±9 mm along the belt before its
four M3 screws are tightened (two M3 × 12 and, through the slide of the tensioner, two M3 × 16). They come from below, on wide washers that bridge the
slots, and end 3.2 mm deep in the motor face. The motor is turned by 45°, so the slots run beside each other. It stands on a 3 mm birch
shim, whose opening takes the boss of the motor face. So the printed plate is flat, prints without support, and gets less of the heat.

| Drum, all bins full | 180° in 3 s | 180° in 2 s |
|---|---|---|
| Torque margin, 2+1 | **2.37** | 1.23 |
| Torque margin, 3+1 | 2.27 | 1.17 |

The margin is against 0.20 N·m, half of the 0.40 N·m holding torque. Three seconds is the design speed; at two seconds hardly any reserve is left.

### Motor bracket

- **Material: print `motor_bracket`, `tensioner_slide`, `bearing_housing`, `as5600_holder`, `top_collar`, `magnet_cap` and
  `drive_wheel_188t` in PETG, ABS or ASA, not in PLA.** The motor
  can reach 50 to 65 °C, and PLA creeps at that temperature under the constant pull of the belt. Use at least five walls
  and 40 % infill, and print the bracket with the motor plate on the bed: it then needs no support under the plate.
- **Four M5 screws** hold it to T-nuts in the two base beams, two in each. All are reached from above through the legs.
- **Ribs.** One at the outer edge of each leg ties the plate to the foot of the leg, and the boss of the tensioner does the same job on the
  first leg. All stay clear of belt, pulley and keys over the whole stroke. No wall is under 4 mm, and the bracket weighs 132 g (171 g in v0.11).

### Belt and tensioner

The pitch length of the belt, for 188 and 20 teeth with 2 mm pitch, follows from the distance between the axes:

| Motor in its slots | Pitch length |
|---|---|
| −9 mm, towards the drum | 938.97 mm |
| 0 | 956.78 mm |
| +9 mm, away from the drum | 974.60 mm |

A standard **`960-2GT-10`** closed belt (480 teeth, 10 mm wide) is taut at **+1.6 mm**, near the middle of the slots. A
**`950-2GT-10`** (475 teeth) is taut at −3.4 mm. The belt runs 2.5 mm above the foot of the drive wheel and 3.5 mm below the deck ribs, in the middle of the pulley.

An M5 × 40 cap screw pulls the motor away from the drum, parallel to the belt axis. Its head bears on a boss of the bracket.
Its nut sits in a small printed slide under the motor plate, through which two of the motor screws go, so
it cannot turn. The nut has to be in the slide and not in the bracket, because a screw that pulls needs its nut in the
part that moves. The screw runs 22 mm beside the belt axis: on the axis itself the corner post would block the key.

1. Drop an M5 nut into the slide from above. Hold the slide under the plate and start its two M3 × 16 screws with their wide washers
   from below, through plate and shim into the motor, then the two M3 × 12 on the other side.
2. Slide the motor towards the drum and put on the belt. Leave the four screws just loose enough to slide.
3. From outside the corner, put a straight 4 mm hex key into the tensioner screw, beside the post. Clockwise tightens the belt.
4. Count the turns from the point where the belt stops sagging, 0.8 mm each, or pluck the belt and note its pitch, so that you can
   repeat the setting. Then tighten the four motor screws. They carry the load; the tensioner only sets it.

## Rule: no helical threads

**Never model a helical thread on a screw or a nut.** Use smooth cylinders of nominal
diameter, cones for countersunk heads and hexagonal prisms. Threads make every file heavier and every check
slower, and they tell the maker nothing that "M3" does not. A test enforces it.

## The four-layer feedback loop

Each layer catches what the previous one cannot. Run all four after any change.

1. **Exact geometry** (`uv run pytest`): solid-to-solid interference over several drum angles and
   flap positions, the cartridge in several poses, the mitres of the baffles and the lock of the staves, the teeth in mesh, the washers and nuts, the whole stroke of the linkage, of the motor slots and of the belt tensioner, clearances, wall thickness, bin
   retention, export round trips. Balls of Ø48 mm (upper bins) and
   Ø80 mm (bottom ring, through the cartridge to C2) are moved along the piece's path and must touch nothing.
   Positive controls prove that the interference and ball checks can fail.
2. **Physics** (`uv run tinysorter-cad report`): mass, inertia, motor, belt and tipping margins measured
   on the solids.
3. **Rendered sheets** (`uv run tinysorter-cad render`): open all six PNGs and look for floating,
   inverted or misplaced parts, which numbers do not show.
4. **Human review** (`viewer.html`, or STEP in a CAD program): proportions, ergonomics and assembly.

None of this replaces a prototype: friction, bounce, jams and plywood tolerance are not modelled.

## Assumptions

- Mass uses effective densities per material (`core.py`). Printed parts count as about 60 % solid.
- Loose LEGO is 0.26 kg/L. A full bin is filled to 5 mm below its front rim and slopes up at 25°.
- Worst case for a bin on a table: the same LEGO packed against the front wall, with the free surface starting at
  the front rim and falling inward as steeply as it takes (53° at a quarter load). Loose LEGO would slide back.
- Both NEMA 17 deliver half of a 0.4 N·m holding torque while moving; friction is 0.2 N·m at the drum.
- The tumbling load is taken to lean 40° in the cartridge, with 0.57 kg of LEGO. That leaves the feeder motor a
  margin of 3.6 at 90 % gear efficiency. The weight on the pinion holds the teeth together 6 times over.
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
- **The flap clamps have little thread.** The M3 × 5 screw fills 1.6 mm of its 2.4 mm nut; an M3 × 6 would stick 0.2 mm into the chute. Tighten it by hand, with a drop of thread lock.
- **A held stall can overload the belt.** Turning the full drum 180° in 3 s pulls about 13 N, and the motor stalling at its dynamic torque of 0.20 N·m
  pulls 31 N, below the 44 N rating. But standing still at its full holding torque of 0.40 N·m it could pull 63 N. Set the current of the driver to about 65 % or less.
- **The tensioner can overload the belt.** An M5 screw pulls far harder than the 44 N rating. Stop as soon as the belt is taut.
- **The motor bracket is not calculated for creep.** Its shape is stiffer than in v0.5, but no load or temperature was
  simulated. Check the belt tension again after the first day of warm running.
- **The motor shaft has to be 24 mm long** to hold the pulley over the full width of the belt. Measure yours.
- **The rings hold a bottom bin only 3 mm deep.** They locate it; they do not lock it.
- **The flap hangs on two clamp jaws.** Their grip is not calculated. Check for slip and play
  after some thousands of strokes, and the 0.5 mm side gap after a humid week: plywood moves.
- **The turntable is an assumption.** The rings of a real 200 mm Lazy Susan differ; see the note under Fasteners.
- **The deck is one Ø600 piece of 6 mm plywood**, too large for most hobby lasers. Order it, or rout it.
- **All ways into C2 are estimates.** The ball follows an assumed fall line. Try each discharge with real pieces first.
- **The cartridge is small.** 2.2 L tumble, against 8.5 L in C1: refill it, or keep a second one ready.
- **The baffles step up at their crest.** They step down 1.5 mm at the wall, but flat boards cannot do so over their whole depth. Watch large flat pieces in the first test.
- **The teeth have not been cut yet.** Kerf, damp birch and an out-of-round hoop eat up the 0.3 mm of backlash. Cut one hoop first.
- **The 80 mm ball has 0.1 mm to the camera ring of C2.** The ring is an envelope; measure yours before you cut the yokes.

The V2 channel positions come from Sorter V2 by Basically Technologies LLC and its contributors. See
[ATTRIBUTION.md](../ATTRIBUTION.md) for credits and licence terms.
