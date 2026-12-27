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
uv run tinysorter-cad render         # seven PNG review sheets; run it alone, it needs all cores
uv run tinysorter-cad report         # masses, inertia, motor and tipping margins (JSON)
uv run tinysorter-cad bom            # only bom.json, bom.html and index.html, and the totals
uv run pytest                        # the fast core checks, about two minutes on three cores
```

After a small change, run only the tests of the part that you touched. Each test has exactly one subsystem marker,
and those that take long are marked `slow` as well. With `-m` the `release` tests come along, unless you leave them out as here:

```bash
uv run pytest -m "drum and not release"   # drum, hubs, deck and bins
uv run pytest -m "frame and not release"  # frame, belt drive, shaft head, fasteners
uv run pytest -m "chute and not release"  # chute, mouths, flaps and linkages
uv run pytest -m "feeder and not release" # cartridge, cradle, gear, stands, drill template
uv run pytest -m "bom and not release"    # bill of materials, its page and pictures
uv run pytest -m "export and not release" # DXF, viewer
```

The core checks the machine with the stave cartridge: overlaps, drum clearance, the balls, lift-off, gear, supports, nuts,
laser sheets, the counts and packs of the BOM, and the certified power supply. Run the rest before a release, or after a change to the part
it covers: the machine with C1, the 3+1 machine, other bin layouts and angles, assembly and removal of the chute, the joints of the cartridge,
the motor slots, washers, the engineering report, STEP and GLB export, meshes and every picture of the BOM.

```bash
uv run pytest -m release             # only those
uv run pytest -m ""                  # everything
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
lower part of the page; `Hide` gives the whole page to the model and `Controls` brings the panel back. The canvas
is absolutely positioned inside `#view` with `min-height: 0; overflow: hidden`, so toggling the panel never loops
with high-DPI backing buffer sizes.

The header links to `index.html`, `bom.html` and the GitHub repository (every published HTML page carries that
single repo link, with no external scripts, styles or assets).

**Setting the centre.** Double-tap a point on a touch screen: it pulses once and the view glides until it is in the middle, just as
after a click of the middle mouse button. With a part selected, the `Center` button at the lower left does the same for the middle of that part.

The header shows the version of the model, such as `v0.17.0`. It comes from the installed package, so the page cannot claim another one.

### Specification tree

The tree on the left is the real assembly tree, with the labels used in the GLB and STEP files. Every part
that is made or bought is a leaf of its own, with one material, grouped by sub-assembly. Only products that are
bought as one and that nobody takes apart, such as a caster, a circuit board or the power supply, are one leaf in all their colours; their screws are leaves beside them. Open a branch with `▸`. A checkbox hides or shows everything below it, and shows a dash when only some of it is
visible, so you can hide one bin, a level, a hood or a feeder channel. Hovering or clicking a name
highlights the part; clicking a part in the view finds it in the tree.

**Find part…** above the tree searches names and paths; case does not matter and a space finds an underscore, so `bearing housing`
finds `bearing_housing`. The tree then shows only the matches, highlighted, and the branches that lead to them, with their number beside the box.
`Enter` selects the first match and centres it. `Esc` or an empty box brings the tree back as it was, and the selection stays.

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
If the electronics on show do not have the part, such a link opens some that do: those of the parts list first.

## Electronics: four choices, one plate

`electronics` in the configuration, and the row of buttons under `Feeder` in the viewer (`?electronics=`), pick a host and a controller. The
choice does not depend on the feeder, and `None` leaves everything out.

| `electronics` | Host | Controller | Drivers and servos |
|---|---|---|---|
| `none` | - | - | - |
| `laptop_5axis`, the default and the one in the parts list | Your laptop, on a shelf over the feeder plate | 5-axis mainboard, 110 × 85 mm | 5 × TMC2209, PCA9685 |
| `opi_5axis` | Orange Pi 5 | the same | the same |
| `minipc_5axis` | Mini-PC on VESA 100 | the same | the same |
| `opi_dual_pico` | Orange Pi 5 | 2 × BTT SKR Pico | on board, eight, five in use |

All of them have the certified 24 V 120 W supply, a master switch, a USB hub with its own 5 V, a 24 to 5 V converter for the logic and the host, a 24 to 6 V converter for the servos, a
ventilated box over the controller and three OV9732 cameras in the rings of C2, C3 and C4.
`electronics_plate_6mm.dxf` takes any of the four, and a Raspberry Pi 5 as well, with 6.25 mm of wood or more between any two cuts of different
parts. Only inside the D-type cutout there is less, 1.7 mm from its bore to its own screw holes: that is the standard, and the flange of the coupler covers it. Boards stand on 8 mm nylon
standoffs with M3 × 20 screws; hub and converters are tied on, and the supply stands on a birch cradle. The plate hangs 124 mm from the drum and 162 mm over the bottom ring, and
70 mm or more are left to the drum in front of the controller box. `detail_electronics.png` shows all of it, and `bom.html` compares the prices.

- **The boards are envelopes** with the usual hole patterns, not copies of one product. Buy yours first, and measure its holes and its USB, SD and terminal edges before you cut `electronics_plate_6mm.dxf`.
- **Firmware.** A 5-axis printer board needs custom firmware. Only the SKR Pico runs the RP2040 firmware of Sorter V2 as it is, for steppers and outputs; that firmware drives servos through a PCA9685 on I²C,
  so with `opi_dual_pico` add one for 3 € (not modelled), or change the firmware to use the servo pins of the board. On a 5-axis board with two free servo PWM pins the PCA9685 is optional.
- **The three covers need no glue.** Every wall of `controller_box`, `opi_cover` and `servo_buck_cover` stands with 3 mm tabs in closed slots of the board behind it, of the lid and of
  its neighbours, so wood carries every sideways push. M3 cap screws on washers and nuts in T-slots pull it together. The lid comes off from the front: four M3 × 12 screws for either cover on the plate, two
  for the servo converter. Walls stay where they are. Four M3 × 16 screws from behind the plate (two M3 × 12 for the servo converter) hold them.
  Nothing is countersunk: all heads stand 3.5 mm proud in free air. The lid stands 3.2 mm past the walls, so no nut sticks out. Order: slide the four walls together, push them into the plate, screw them from behind, then the lid.
  70 mm are left in front of the box, so use a short 2.5 mm hex key.
- **Controller box.** 191 × 192 × 50 mm, in `electronics_box_3mm.dxf`. From every terminal and pin header to the nearest wall there are 22 mm or more, and 20 mm or more to those of the next board. Nine ways for cables,
  12 mm wide and 17 mm high, are open towards the plate: three below, three above, three on the left. A 40 × 40 × 10 mm 24 V fan under the lid blows on the
  stepper drivers from 5 mm away, and the air leaves at the top and at the bottom. No vent is wider than 4 mm. Leave the lead of the fan 150 mm of slack.
- **Cover of the Orange Pi 5.** `opi_box_3mm.dxf`, 132 × 105 × 33 mm. It has no fan, and openings for Ethernet, USB, HDMI and USB-C.
  Supply, hub and mini-PC have closed cases of their own and stay uncovered.
- **The power supply stands on `psu_cradle`.** A 6 mm birch ledge carries its 0.6 kg, and a cheek at either end, 0.5 mm away, stops it when you push the mains plug in or pull it. Two M3 × 16 screws from behind hold the cheeks,
  and the ledge is locked in closed slots between them: no glue. The zip ties only keep the supply against the plate. The three boards share `caster_plates_6mm.dxf` with the casters, so they cost no extra bed.
- **Mains and 24 V.** Take a mains lead with a 90° right-angle C13 plug: 31 mm are free beside the inlet, inside the frame, and the lead runs straight down. At the other end 60 mm are free past the grommet for the stiff 24 V lead.
  Two pairs of slots hold the rest of its 1.2 m in a coil of Ø60 mm. Do not cut the plug off: a DIN 4-pin adapter (`e_din4_adapter`) takes it, and four WAGO 221-415 (`e_wago_24v`) share it out: +24 V, +24 V behind the fuse, and two for GND.
  Slots for zip ties above the supply hold them. They are not modelled. The USB ports of the hub look down, past the edge of the plate into free air.
- **Master switch and fuse.** `power_switch`, a KCD1 rocker, sits in a cutout of 19.2 × 13 mm beside the panel USB port, with 16 mm of wood round it. It switches the +24 V lead between the DIN adapter and the
  WAGO connectors. Take one rated 6 A or more at 24 V **DC**: many KCD1 only state a value for AC. Behind it an inline fuse, 2 A slow-blow (not modelled), feeds only fan and both converters. If it blows with an Orange Pi 5 at
  full load, take 3 A. The switch is no substitute for the mains plug: pull that before you work on the wires.
- **LED rings.** Wire the three 24 V rings to a PWM MOSFET output of the mainboard (HB, HE0 or FAN), never straight to 24 V: at full power all the time they soften PLA and blind the cameras.
- **Hub and cameras.** Feed the 5 V input of the hub from the 24 to 5 V converter above it, and take a hub that does not feed back into the host. Set the three cameras to MJPEG, not YUYV: only then do they share the bandwidth of USB 2.0.
- **The servos have a converter of their own**, 24 to 6 V and 5 A, on the +Y side of the chute post, 13 cm at most from each servo. Their peaks never reach the 5 V
  of the logic and of an Orange Pi 5, which takes up to 4 A. Set it to 6 V before you connect a servo; later, two screws in front open its vented cover to the trimpot. Two M5 screws in the slot of the post hold its
  birch mount, 132 × 43 mm, and two zip ties the board. Screw the walls to the mount before you screw the mount to the post. Chute and cuff come out past it.
- **Panel USB port.** With a laptop, `usb_panel_port` sits in the plate 88 mm under the feeder plate, in a standard Neutrik D-type cutout: a Ø24 mm bore and two M3 holes
  19 × 24 mm apart. One cable goes from the laptop to it, and the lead of the hub plugs in behind. Take USB-B outside: it is sturdy and goes in only one way.
  Many passive USB-C couplers connect in one orientation only, so a plug turned by 180° fits and nothing works. Inside, take USB-A female if your hub has a fixed USB-A lead. Two M3 × 16 countersunk screws hold it. The other choices leave the cutout open, and nothing for it is in their price; it also takes an RJ45 Ethernet
  or an HDMI coupler. Beside an Orange Pi 5 its rear end comes close to the plugs of the upper USB ports: check them first.
- **The laptop is a silhouette for its size only.** It is not in the parts list nor in any mass. C2 stands 4.3 mm behind its screen, so its base reaches
  94 mm over the edge of the feeder plate. `laptop_shelf_6mm.dxf`, 260 × 340 mm, carries all of it: four flush M5 × 25 screws with locknuts below the plate,
  and in front a glued lip, 6 mm high, that stops the laptop. With it the machine is 790 mm deep instead of 682 mm. Its centre of gravity is 52 mm inside the edge of the plate. The shelf is made for a laptop only; the other choices leave its four holes empty.
  Use it as the drill template for them.
- The cameras float in the middle of their rings: the mount is part of the V2 channels, which are envelopes here.

## Two feeders

The machine below the feeder plate, whose top is at 727 mm on casters, is the same in both presets. Each feeder drops into C2 of Sorter V2, and C2 → C3 → C4
keep V2's 80 mm drops and centre distances. `bom.html` opens with this comparison, and `detail_cartridge_and_drive.png` shows the closed
end, the gear, the baffles and the drum drive from close up.

| | `c1_c4` | `stave_helical` |
|---|---|---|
| Label | V2 C1–C4 | Stave helix (removable cap) |
| Barrel | - | 280 mm, 8 birch staves |
| Closed end | - | 3 mm cap, four M3, outside the 280 mm |
| Loading height | 1232 mm | 833 mm |
| Hopper | 8.5 L | 2.2 L that tumble, 2.8 L up to the lip |
| Whole machine, exact count [E] | 531 € | 538 € |
| Whole machine, small hardware in packs with spares [E] | 557 € | 575 € |
| Whole machine in packs and kits [E] | 465 € | 469 € |
| New prints for the feeder | 0 g | 19 g, 1.3 h |
| V2 prints [E] | 3.30 kg, 236 h | 1.55 kg, 111 h |
| Parts over 235 mm | 8 | 3 |
| Extra laser beds, tools included | 1× 3 mm | 7× 6 mm, 5× 3 mm |
| Travel round C2 / C3 / C4 | 235° / 276° / 241° | 241° / 276° / 241° |
| Torque margin of the feeder motor | - | 3.5 |
| Jam risk | Low to medium | Low to medium |

[E] are estimates. Print time is at 14 g/h, preparation and slow walls included. Every machine also needs 778 g (56 h) of prints below
the plate. Beds are 400 × 300 mm. C2 is measured from where an Ø80 ball lands. Pieces that ride 35° up the wall land about 35° closer to the exit.

- **`c1_c4`** is V2 as published, with its bulk cap on C1. Space claims only. Its printed bulk cap could be an eight-sided birch
  hopper instead: about 0.87 kg, 62 h and 4 € less [E], for four more laser beds. That is not modelled.
- **`stave_helical`**: a cartridge of flat birch. Eight 3 mm staves stand edge to edge in two octagonal 6 mm hoops, `cartridge_rear_hoop` and
  `cartridge_gear_hoop`. Nothing in it is printed, glued, bent or clear, so you see the load only through the mouth.

**The removable cap.** `cartridge_back_cap` closes the rear hoop. Eight M3 screws go in from behind: the four M3 × 16 at the even
places run through cap, hoop and lock ring, and the four M3 × 12 between them, under the cap, hold only hoop and lock ring. So
the cap comes off with four screws and the barrel stays whole. The cap lies behind the staves and adds 3 mm: the barrel is 280 mm long, the cartridge 283 mm.

**How the staves are locked.** Next to each hoop every stave has a notch in both edges. A lock ring, 6 mm `cartridge_flange` in front and 3 mm
`cartridge_rear_lock` at the rear, turns by 22.5° until its eight teeth stand in the notches, and is bolted to the hoop: the staves
cannot slide. Outwards they lie on the hoops. Inwards they hang on their ends: at either end of the barrel one edge of a stave is a finger that
reaches past the corner, and the wood of `cartridge_rear_hoop` and of `cartridge_mouth_ring` goes round it and lies under it, flush with the wall.
The two fingers of a stave are at opposite corners, so it cannot tilt in either, and no ledge stands in the barrel.
Order: lay gear hoop, flange, track and rear lock ring together and thread the staves through them one by one, wide end first and
the last one 11 mm further in. Push the rear hoop and the mouth ring over the two ends, turn and bolt the lock rings, screw the mouth ring to four staves
from the inside, then put in the baffles, starting at the closed end.

**Stepped baffles.** Thirteen straight 3 mm baffles stand in slanted slots at 18.1° and meet in mitred butt joints at the corners of the
barrel. At the wall each starts 1.5 mm lower than the last one ends, so a piece on its way to the mouth steps down there. Nothing has to be
wedged between them: no slit along a mitre is wider than 1.5 mm, less than half of the thinnest LEGO plate, 3.2 mm.
A flat board climbs less near the axis than at the wall, so the step cannot be the same all along the mitre: it shrinks to nothing 6 mm from the
wall, and at the crest, 23 mm from it, the next board stands 4.6 mm *higher*. Small pieces ride at the wall; a large one may turn over there.
The last baffle pushes right to the mouth, less than 0.5 mm short of it, so small pieces do not slide back from a bare edge. Its tabs stay 10 mm inside the rim.

**Cradle.** Two yokes, two stringers, three idlers and two thrust rollers on 608 bearings, and one pinion. The cartridge lies on them by its own
weight and lifts straight off with one hand: no belt, no screw, no latch.

**Gear and rolling track.** The 84 teeth of the 6 mm gear hoop and the 20 teeth of the printed pinion are standard 20° involutes of module 2.5,
with full addendum and dedendum and six cuts in each flank. The contact ratio is 1.69 and the tips of the pinion are 1.74 mm wide. The teeth stand 2.5 mm proud of
the track beside them, `cartridge_flange` and `cartridge_track`, 12 mm wide together, whose Ø210 rim is a true circle. The front idler and the plain shoulder of the pinion roll on that
rim, on the pitch circles of the gear: they carry the weight and set the centre distance of 130 mm, and the teeth only push. Dust cannot make it slip. Backlash is
0.3 mm, all taken from the birch teeth: if your laser's kerf makes it bind, change `BACKLASH` in `short_helical.py`.
It has no torque limit: set the current of the TMC2209 so that the motor stalls before a tooth breaks, and use its stall detection.

**Rear thrust rollers.** The tube slopes down towards its closed end, so it pushes backwards with about 6 N. Two 608 bearings behind the cap take that,
47° to either side of its lowest line and 88 mm from the axis. Each hangs on a birch `thrust_arm`, tabbed and screwed to the low yoke, square to the line from the axis:
its axle points at the axis, so the rim rolls along the cap and does not scrub, and its two edges differ by 8 % in speed. On the stringers, whose axles would be level,
the cap would drag it 43° sideways. Lifted straight up, the cartridge moves away from both, and a test checks that nothing blocks the way.

**Axles.** Every M8 bolt has a flat washer under its head and its nuts, with a shim ring between washer and bearing. The tyres run 2.6 mm or more from the yokes.

**Cables.** Pairs of 5 × 2.5 mm slots in the stringers and in the stands of C2 and C3 take zip ties for motor and camera cables.

**Spare holes.** The high yoke, both stringers, the sub-plate and the upper chute walls have patterns of unused Ø3.2 mm holes, for a sensor, a cable clip or a guard.
Each keeps at least 3 mm of wood to everything else that is cut.

**Table sieve.** `table_sieve_3mm.dxf` is a loose birch disc. Stand the cartridge on its closed end, lay the sieve on the mouth and
pour. It keeps out what is wider than 79 mm; a long thin beam can still go through on end. Take it off before you load the cartridge.

**Layout.** `chain_bearings` and `tube_heading` in `params.py` come from a search over the plate. C2, C3 and C4 stand in the same places under both feeders, so one
feeder plate with its ten holes takes either. All of them lie over the plate, and a strip 189 mm wide along its -X side stays free. The Ø80 ball passes
0.1 mm under the camera ring of C2, which is only an envelope here: measure the real one.
The cameras of C3 and C4 see their whole channel. There is no guide at the mouth: whatever drops off its lower edge, up to 40° to
either side of the lowest line, lands inside C2. A piece carried higher than that could fall on the plate, so try the discharge with real pieces first.

**NEVER laser-cut PVC.** It gives off chlorine gas, which harms people and the machine. The cartridge is birch only.

**Stands of C2 and C3.** With the cartridge one sheet of 6 mm birch, `feeder_stands_6mm.dxf`, replaces V2's layout guides and printed legs.
Two panels meet in a T, screwed to the plate from below, and three loose keys cross them. Panel and key end in a tongue that fills the
20 mm socket of a V2 `support-dovetail-adapter`, and the adapter locks the key. C4 lies flat on the plate.

**Sub-plate.** The cradle stands on `feeder_subplate_6mm.dxf`, held from below by four flush M3 screws and keyed by two tabs of each stringer. Four M5 × 25 bolts on a square of
130 × 130 mm fix it to the feeder plate, with their nuts below. Undo them, and cradle, thrust rollers and motor come off as one unit.
The stringers are 6 mm shorter for it, so it does not raise the loading height. It clears the top beams, the chute opening and the stand of C2 by more than 10 mm.

**Room for V2's C1.** A V2 C1 would fit on another sub-plate with the same four holes; that plate is not drawn. At V2's 200.5 mm from C2 and 235°
before its exit, where it also stands in `c1_c4`, the centre of C1 is at x 94.1, y −147.6 mm in the machine. `report` measures, and a test checks:

| From C1 | To | Clearance |
|---|---|---|
| Body, r 120 with its hopper | C2 with its camera | **2.5 mm**, as close as in V2: C1 hangs over C2 |
| Body | C3, C4 | over 40 mm |
| Body, in plan | Inner faces of the top beams | 42.4 mm |
| Legs, on a circle of 100 mm | C3, C4 and the stand of C3 | over 40 mm |
| Legs | Chute opening | 25.8 mm |
| Legs | C2 and its stand | free over 295° of the circle; V2's three legs 90° apart fit at 185°, 275° and 5°, with over 40 mm |

**Holes of the frame parts.** Three groups of holes in the feeder plate are not on the drill template: four of Ø5.5 mm for the laptop shelf, at x −290 and −194, y −134 and +170 mm, and twice four of
Ø3.2 mm for the zip-tie saddles. Those of the saddles under the plate are countersunk from above. Those of the saddles on top are plain, with the heads and washers below:

| Saddle | Screw at x, y | Wires run at | Takes |
|---|---|---|---|
| Under the plate | −123.2, −20 and −223.2, −60 | 0° | AS5600 |
| Under the plate | −143.2, 100 and 146.8, 110 | 0° | 24 V and PWM to the servo converter |
| On top, 1 | 125, −2 | 35° | C4 and C3 |
| On top, 2 | 55, −28 | 30° | the same |
| On top, 3 | −30, −95 | 37° | and C2 |
| On top, 4 | −150, −185 | 25° | and C1 or the motor of the cradle, then the wire slot at −275, −210 |

The angle is that of the long side of the saddle to the x axis, with its arch at the upper end. The stands of C2 and C3 are walls on the plate: the way goes round the end of the stand of C2, between it and the sub-plate.
It is free under both feeders, with a V2 C1 on the four bolts, and under the cartridge as you lift it.

**Drill template.** `drill_template_3mm.dxf` is a tool, cut once in 3 mm birch. Join its two halves by the dovetails, lay them on the feeder plate over the
91 × 91 mm chute opening, and push the three keys through the slots into the opening: two side by side and one across, they centre it and keep it square. Mark or drill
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
| `motor_bracket` | upside down, motor plate down | PETG | 4.0 mm | flat plate with the belt guard, whose skirts grow straight from it and bend into the ribs, birch shim round the motor boss, 45° screw seats |
| `tensioner_slide` | upside down, sliding face down | PETG | 3.7 mm | nut slot ends in a 45° V |
| `bearing_housing` | as it hangs, slab down | PETG | 5.5 mm | columns from the bed, cone over the bearing, screws from below |
| `as5600_holder` | upside down, flat top down | PETG | 3.0 mm roof | nuts sit on 45° cones, conical hollow, countersinks open upwards |
| `magnet_cap` | upside down | PETG | 2.3 mm | 45° cone on top, coned magnet seat |
| `shaft_coupler` | upright, flange down | PLA | 4.8 mm | full-height flats under the washers |
| `shaft_collar`, `top_collar` | either way up; upright | PLA; PETG | 3.0; 3.5 mm | full-height flats under the washers |
| `drive_wheel_188t` | flange with the flag down | PETG | 1.7 mm rim, 3.0 mm foot, 4.3 mm over the bearings | the upper flange is a 45° cone, the hollow has a 45° gable, and the journal stands on the bed |
| `bottom_bearing_housing` | as it stands, foot down | PETG | 4.0 mm round the bearings, 3.5 mm under the nuts | 45° cone between the two seats |
| `bottom_collar` | flat | PETG | 1.2 mm high, 1.85 mm wide | a plain ring |
| `flap_panel` | standing on its free edge, with a brim | PETG | 1.5 mm round the pivots | the flat of the D-socket is a wall, not a ceiling |
| `chute_flange_left`, `_right` | on end, the L down | PLA | 5.0 mm | - |
| `chute_bracket` | on the face against the chute | PLA | 3.2 mm ears | round holes in the zip-tie ears |
| `servo_standoff` | standing on end | PLA | 2.5 mm | - |
| `cable_clip_2020` | on its side | PETG | 1.2 mm legs, 1.6 mm arms | one outline all the way up; legs and arms flex along the layers |
| `hub_spacer` | standing on end | PLA | 4.2 mm | - |
| `drive_pinion` | teeth down, hub up | PETG, 100 % solid | 1.74 mm tooth tips | every step above is smaller |

In `as5600_holder` 3.8 mm of print or more stand between the M3 holes of the board and the pocket of the chip; over the countersunk heads the hole is
straight for 1.5 mm of the 3 mm roof. The flap has 1.5 mm round its two pivot sockets, because its barrel is only 6 mm thick.

**Fits.** Printed seats have more play than cut ones: 0.125 mm a side for both 6807 bearings and the 51107 (Ø34.75 journals, Ø47.25 and Ø52.25 seats), 0.1 mm for the magnet (Ø8.2),
0.15 mm for the spigot of the sensor holder, and 20.4 mm for every square bore on the 2020 shaft. Boards that slot together dry, as in cartridge, cradle, stands and drill template,
use `dry_fit` = 0.08 mm; bins, mouths and chute use `joint_fit` = 0.15 mm. The staves have 0.28 mm to the flats of their hoops.

## Levels: 2+1, and 3+1

All presets have two upper levels of 8 × 45° bins and a bottom ring of 12 × 30° bins: 28 bins. A third upper
level is one more entry in the configuration:

```python
cfg = PRESETS["c1_c4"].with_(upper_bin_angles=(45, 45, 45))   # 36 bins
```

It adds one `level_pitch` of 194 mm to every height above the lowest level (plate at 921 mm, loading at 1.43 m)
and changes nothing below it. The tests build it for both feeders and check interference, the Ø48 mm ball at every
mouth and the engineering report. The long upper walls of the chute then grow to 592 mm and no longer fit a 400 mm bed.

## What changed in v0.17

- **No more turntable, and nothing to drill in metal.** The drum stands on a thrust bearing 51107 and is centred at the bottom by a second 6807, both in the new `bottom_bearing_housing`.
  All heights over the base board are those of v0.16. New prints: `bottom_bearing_housing` and `bottom_collar`. **`drive_wheel_188t` changed, and the shaft is 572 mm long, 8 mm more. The base board
  has four Ø9.5 holes at x, y = ±32 mm instead of the four countersunk ones at ±56, ±40.**
- The AS5600 board is held by two M3 × 10 with washers and nuts. There is no M2 screw left in the machine.
- **Fewer kinds of screws.** `stave_helical` takes 32 kinds of fasteners instead of 43 in v0.16, washers, nuts and T-nuts included. All M8 bolts are M8 × 40. Gone are M3 × 8 cap and countersunk, M3 × 25 and × 30 countersunk,
  M3 × 3 and × 12 grub screws, M5 × 16 and × 20 cap, M5 × 10 and × 14 countersunk, M8 × 30 and × 35. The tiny screws of crank arm, collar and servo horn come with those parts, as with the pulley.
- **42 wood countersinks less to cut by hand (44 countersunk screws fewer overall on stave_helical, 134 → 90).** Covers, cradle, saddles on the plate, gear hoop, feeder plate and base board have cap or button heads on washers. A countersink is left only where something slides, lies or turns over it.
- **The eight screws of the feeder plate moved from ±200 to ±210 mm along the beams**, with plain Ø5.5 holes, M5 × 16 button heads and two washers each. A plate drilled for v0.16 does not fit.
- `power_switch`: a 24 V master switch in a new cutout of `electronics_plate_6mm.dxf`. Every other cut in it is where it was, but nothing in it is countersunk any more.
- The shim of the upper bearing housing is now two pads, one per column, so that the longer screws of the AS5600 board pass between them. The flange of `shaft_coupler` is 7 mm thick instead of 5.
- Parts list: four WAGO connectors, fuse, ferrules and wire, a hub with its own 5 V, and notes on USB-B, MJPEG and dimming the LED rings.
- `calibration_3mm.dxf` and `calibration_6mm.dxf`: small coupons to cut before anything else.
- The grub screw and nut of `magnet_cap` should be brass or nylon.

## What changed in v0.16

- Corner plates of the casters: eight equal ones, held by flush M5 × 16 screws through both into the slots. No glue and no washers. The outline of the plates changed;
  the four upper ones of v0.15 are the same as these, the four lower ones are not.
- `motor_bracket`: skirts, ribs and the edge of the plate are one wall that bends from the nose to the legs, with round free edges.
- The covers over controller, Orange Pi 5 and servo converter need no glue. Their walls stand in closed slots, and flush screws open every lid from the front.
- The controller box is larger, with 22 mm or more round every terminal and pin header, and its ways for cables are 17 mm high instead of 9 mm.
- The power supply stands on a birch cradle. Hub, supply and boards moved, the USB ports look down, and there are slots for a coil of the 24 V lead.
  **`electronics_plate_6mm.dxf`, `electronics_box_3mm.dxf` and `opi_box_3mm.dxf` changed: a plate cut from v0.15 does not fit.**
- `caster_plates_6mm.dxf` also has the three boards of the cradle.
- Four more zip-tie saddles, on top of the feeder plate, lead the wires of the feeders to the wire slot.
- Parts list: a right-angle mains lead, a DIN 4-pin adapter and two WAGO 221-415 for the 24 V.
- What is bought as one thing is one leaf of the viewer and one piece of the parts list: casters, boards, supply, hub, fan, converters, panel port and cameras. Their screws stay apart.
  The rows `caster_frame` and `as5600_pcb` are now `caster` and `as5600_module`, also in `?focus=`.

## What changed in v0.15

- A bolted birch shelf with a lip carries the whole base of the laptop. It is cut only for that choice.
- Vented birch covers over the controller, with a 24 V fan, and over the Orange Pi 5. `electronics_plate_6mm.dxf` has eight more M3 holes for them, and the slots of the 5 V converter
  moved by 3 mm; a plate cut from v0.14 can be drilled by hand.
- The servos have a 6 V converter of their own on the chute post.
- `cable_clip_2020` closes round its wires: they go in through a bend 2.9 mm wide and no straight pull takes them out. Six of them stand only where wires follow a profile.
- Four bought zip-tie saddles under the feeder plate, and cable lengths in the parts list.
- The belt guard is part of `motor_bracket`: one print and two sets of M3 screws, washers and nuts fewer.
- `electronics_plate_6mm.dxf` has a D-type cutout, and the laptop choice a panel USB port in it.

## What changed in v0.14

- Electronics are in the model: power supply, hub, converter, cameras, controller and host, in four choices on one plate. The viewer switches between them.
- The holes of `electronics_plate_6mm.dxf` changed on the right side: a 102 × 76 mm mainboard or two upright SKR Pico, a PCA9685 and slots for the converter.
  A plate cut from v0.13 does not fit.
- Bill of materials: real pictures and places for the electronics, nylon standoffs, and a price comparison of the four choices.

## What changed in v0.13

- Viewer: a search box above the specification tree.
- Tests: a fast core by default; the slow full checks are marked `release`.
- C2, C3 and C4 stand in the same places under both feeders, with C4 wholly over the plate. One feeder plate and one drill template serve both.
- Cartridge: staves held inwards at both ends, a last baffle that reaches the mouth, and a 12 mm rolling track.
- Cradle: two thrust rollers on radial axles instead of the post, washers on every M8 bolt, stringers keyed into the sub-plate, slots for zip ties.
- Drum: a round deck, and a hub step 14 mm higher on a printed spacer.
- Frame: four locking casters under birch corner plates, a guard over the belt, a birch plate for the electronics and cable clips.
  The machine stands 58 mm higher for the casters, and nothing in it is tapped.
- Feeder plate at 727 mm, 11 mm higher over the chute. The closed top flap ends 2.24 mm under the plate, less than the thinnest LEGO plate of
  3.2 mm, and 11.24 mm under C4; it was 0.24 mm. The chute walls now end under the plate, and its 91 × 91 mm opening is flush with the bore.
- Flaps: a D-shaft Ø3 × 40 mm and a dowel pin Ø3 × 20 mm, both as sold, in place of the filed rod and the clamp jaws. No screw is left in the chute.
- Mouths: a visor, `hood_visor`, over the inner half of the bin, against pins that bounce out.
- Chute: slots and ears for zip ties behind the outer wall and on the brackets, for the servo wires.
- Bill of materials: zip ties, threadlocker and cyanoacrylate, and an M5 tap named where an optional cut needs one.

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
prices, which are **estimates [E]**, and what the CAD does not contain: wires, the guard, tape, glues, zip ties and the inside of the V2 channels.
Three V2 parts exceed a 235 × 235 mm printer bed: the 240 mm `stator`, the `layout-guide` (249 × 233 mm; 240 mm at 45°), and the `bulk-cap` (247 × 247 × 244 mm). They need a 256 mm bed, a FabLab or a print service. The `c1_c4` BOM also lists C1's three 228 mm 2020 extrusion support legs (`ext-2020-c1`, 0.68 m total) inside the V2 feeder section.

| 2+1 machine | `c1_c4` | `stave_helical` |
|---|---|---|
| 2020 extrusion | 10.60 m | 10.60 m |
| 3 mm birch, parts / blanks | 2.12 / 4.69 m² | 2.35 / 5.17 m² |
| 6 mm birch, parts / blanks | 0.57 / 0.85 m² | 0.82 / 1.69 m² |
| Sawn boards | 0.51 m² | 0.51 m² |
| Printed, PLA / PETG | 182 / 596 g | 182 / 614 g |
| Fasteners, washers and T-nuts included, Used | 685 | 874 |
| Kinds of fasteners, rows of the list | 29 | 32 |
| All small hardware, Used / Order | 737 / 1070 | 943 / 1405 |
| Parts, all sections, Used / Order [E] | about 531 / 557 € | about 538 / 575 € |

**Pictures.** `thumbs.py` draws them as vectors straight from the triangles of the solids; nothing has to be installed for it, and the
page still needs no network. On the left is the part in the colours of the model, printed parts as they lie on the bed; for a DXF, its nested outlines
on a dashed 400 × 300 mm sheet (600 × 600 mm for the deck). On the right the whole machine in grey with every piece of the row in orange. Pieces of a few
pixels get a dot, and rings where there are few groups. What the CAD does not contain has a symbol marked "not in 3D CAD" and
an "approx. zone (not modeled)": **these zones are suggestions, not a design.**
A row that cannot be drawn or placed stops the build. The pictures are only in `bom.html`: each backdrop once per machine and equal pictures
once for all, about 1.5 MB in all. `bom.json` stays short and readable.

**Packs and kits [E].** The rows of the list stay exact, piece by piece. Below them `bom.html` shows the same machine bought in packs, and counts
a pack only if it is cheaper for one machine: about 469 € instead of 538 € for `stave_helical`. One pack of five NEMA 17 for 20 € covers
every stepper: C2, C3, C4, the roller and the drum. The optional cuts (cardboard bins, no corner brackets, a hub you
have) bring it to about 446 €. Full sheets of birch and M3 assortments only pay from the second or third machine on.
**The certified external 24 V 120 W power supply is never on a list of cuts,** and a test checks it. A machine for a
classroom always has its guard and interlock.

A T-slot screw counts as two, the screw and its T-nut. Masses are at 60 % solid and leave out the V2 channels.

## Fasteners

Each fastener carries the code of what to buy, such as `m3_csk_10`, `m5_nut` or `2020_620`: size, head and length. Bolts
and nuts are named after it; a `t_slot_screw` carries the codes of its button-head or countersunk screw and of its T-nut.
A test checks that a fastener touches every part that is not glued, pressed in or meant to lift off.

- **Washers.** Every socket head and every free nut on wood or print bears on a flat washer, `m3_washer` or `m5_washer` (DIN 125). The four motor screws, which
  cross slots, have wide ones, `m3_penny` (DIN 9021). Countersunk heads and nuts held in a pocket have none. A test checks that each nut is full of thread.

- **Few kinds.** `stave_helical` takes 29 different screws, nuts and washers; with corner brackets, standoffs and zip-tie saddles the section has 32 rows. Lengths are M3 × 8, 10, 12, 16, 20, 30 and 35, M5 × 8, 12, 16, 25 and 50, and M8 × 40, but not every head in every length.
  `LENGTHS` in `core.py` is the only place where they are set, and a test keeps the count at 32 or less.
- **Countersinks.** 90 screws are flush, and only where something slides, lies or turns over the head: in chute, mouths and linkages, on the barrel, under sub-plate and laptop, on top of the feeder plate over the wires, between caster plate and beam, round the panel USB port and over the magnet cap. Everywhere else a cap or button head stands on a washer.
- **Feeder plate.** Eight M5 × 16 button heads, each on **two** washers. With one washer the screw would reach the floor of the slot before it pulls: do not leave the second out. The base board has M5 × 12 on one washer.
- **Casters.** Four M5 × 25 cap screws with washers and locknuts hold each caster to its two 6 mm corner plates. Four flush M5 × 16 screws go up through both plates
  into T-nuts in the base beams, so nothing is glued or tapped. All eight plates are alike: countersink the four holes over the beams in the lower one of each pair, Ø10 mm, until the heads are flush.
  Do not take longer screws: M5 × 16 ends 1.7 mm off the floor of the slot, 2 mm deep in the T-nut, and M5 × 18 would already touch it.
- **Drive wheel.** Clamp the wheel on the shaft before the deck goes on: the deck covers its two T-slot screws.
- **Bottom bearing housing.** Four M5 × 16 button-head screws come from below through Ø9.5 holes in the base board, each on a wide washer, `m5_penny` (DIN 9021), into nuts that lie in the foot.
  A 3 mm key reaches them from under the machine with the drum in place. The screws end 1.2 mm below the turning wheel: do not take longer ones.
- **Not magnetic beside the magnet.** The M3 × 8 grub screw and the nut in `magnet_cap` should be brass or nylon. Steel so close to the diametric magnet bends its field and
  adds angular error, and the bottom ring only allows ±0.58°. The two screws and nuts of the AS5600 board stand still 12 mm from the axis; brass or nylon is better there too.

## Layout

| File in `src/tinysorter_cad/` | Contents |
|---|---|
| `params.py` | `SorterConfig`: every dimension, plus the two presets and the drum angles that serve a bin |
| `core.py` | Materials, 2020 profile, nominal fasteners with their codes, fillets and small solid helpers |
| `bins.py` | Laser-cut bins: one flat sketch per panel feeds both the solid and the DXF |
| `drum.py` | Shaft with magnet cap, drive wheel with the bottom journal, ribbed deck with locating rings, plywood hubs, bins, assembly gauge |
| `frame.py` | 2020 frame, both bearing housings, sensor holder, NEMA 17 on its slotted bracket, belt and its tensioner, index sensor |
| `chute.py` | Laser-cut 90 × 90 mm chute in two parts, mouths, flaps, pivots and servo linkages |
| `panels.py` | Boards that slot and bolt together: joints, motors, axles and nesting |
| `channels.py` | Envelopes of the V2 channels, and the birch stands of C2 and C3 |
| `short_helical.py` | The stave cartridge, its gear and track, cradle, thrust rollers, sub-plate and table sieve |
| `feeder.py` | Picks the feeder of a preset, its sheets, its holes in the plate and the drill template for them |
| `electronics.py` | Boards, power supply, cameras and hosts of the four choices, the holes that they need in their plate, their covers, the cradle of the power supply, the servo converter and the laptop shelf |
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

**Cut the coupons first.** 3 mm birch measures 2.85 to 3.25 mm and 6 mm birch 5.75 to 6.30 mm, and the kerf of a laser is wider on one side. Cut `calibration_3mm.dxf` and
`calibration_6mm.dxf` from the sheets and with the settings that you will use for the machine. The tab has to go into the slot of `dry_fit` (next to the Ø3.2 hole) by hand without play,
and in 3 mm into that of `joint_fit` (next to the Ø5.5 hole) with room for glue. An M3 nut has to drop into the T-slot, and an M3 × 12 (× 16 in 6 mm) through the Ø3.2 hole pulls the joint together.
Roll the six teeth on the printed `drive_pinion`: they must not bind. If a fit is off, change `kerf`, `dry_fit` or `joint_fit` in `params.py` and build again.

| File in `cad/out/` | Contents | Size | Cut |
|---|---|---|---|
| `bin_45deg_3mm.dxf` | 5 panels, one upper bin | 269 × 261 mm | 16 times |
| `bin_30deg_bottom_3mm.dxf` | 6 panels, one bottom bin | 355 × 273 mm | 12 times |
| `chute_upper_3mm.dxf` | The two sides of the upper chute | 398 × 238 mm | once |
| `chute_lower_3mm.dxf` | 4 walls of the cuff, 2 splice plates, and the outer wall of the upper chute | 398 × 281 mm | once |
| `hood_3mm.dxf` | 6 panels, mouth of level 2 | 338 × 297 mm | once |
| `hood_top_3mm.dxf` | 6 panels, mouth of level 1 | 383 × 297 mm | once |
| `bottom_deck_locators_3mm.dxf` | 3 inner and 3 outer ring segments | 289 × 291 mm | twice |
| `deck_ribs_6mm.dxf` | 12 ribs with their tabs | 309 × 270 mm | once |
| `bottom_deck_6mm.dxf` | Round deck with its key slots, from a 600 × 600 mm blank | 598 × 598 mm | once |
| `hub_rings_3mm.dxf` | Ledge Ø200, step Ø143.4 and hook ring Ø143 of one upper level | 349 × 292 mm | twice (three times for 3+1) |
| `hub_assembly_gauge_3mm.dxf` | Four assembly gauges, the shim of the motor and the two of the bearing housing | 300 × 260 mm | once |
| `caster_plates_6mm.dxf` | Eight equal corner plates for the casters, two under each corner, and the three boards of the cradle of the power supply | 378 × 255 mm | once |
| `electronics_plate_6mm.dxf` | Mounting plate for any of the four choices of electronics, with the cutouts of the USB port and the master switch | 396 × 296 mm | once |
| `electronics_box_3mm.dxf` | Controller box, and mount and cover of the servo converter | 388 × 288 mm | once |
| `laptop_shelf_6mm.dxf` | Shelf and lip, only with a laptop | 340 × 277 mm | once |
| `opi_box_3mm.dxf` | Cover of an Orange Pi 5, only with one | 193 × 287 mm | once |
| `feeder_stands_6mm.dxf` | Stands of C2 and C3 | 398 × 296 mm | once |
| `feeder_subplate_6mm.dxf` | Sub-plate under the cradle | 176 × 172 mm | once |
| `calibration_3mm.dxf` | Strip and tab, a tool: `dry_fit` and `joint_fit` slots, nut slot, Ø3.2 and Ø5.5 holes | 92 × 56 mm | once, first |
| `calibration_6mm.dxf` | Strip and tab, a tool, and six teeth of the gear hoop | 92 × 86 mm | once, first |
| `table_sieve_3mm.dxf` | Loose sieve for filling the cartridge, a tool | 210 × 210 mm | once |
| `drill_template_3mm.dxf` | Two halves and three keys, a tool for the ten holes in the feeder plate | 397 × 294 mm | once |
| `stave_helical_1_3mm.dxf` to `_3_3mm.dxf` | Staves, baffles, cap and rear lock ring | up to 393 × 296 mm | once each |
| `stave_helical_1_6mm.dxf` to `_5_6mm.dxf` | Yokes, stringers, thrust arms, hoops, mouth ring, rolling track and roller cores | up to 395 × 266 mm | once each |

All are in millimetres, on the layer `CUT`, and the outlines already include half the kerf. Before
cutting a full set, measure your sheet and your laser's kerf, set `ply`, `kerf`, `joint_fit` and `dry_fit` in
`params.py`, and cut one bin. Only the deck needs a bed of 600 mm; everything else fits 400 × 300 mm, and a test
checks it. Outer corners are rounded in the files, and the hook roots have a radius of 0.8 mm against cracks. The outer wall of the upper chute shares a sheet with the cuff because three walls of 96 × 398 mm do not
fit one bed. The holes for M3 screws are cut as Ø3.2; countersink those that face the inside of the chute.

The laser cut pack is complete: 14 files for the machine, two calibration coupons, one more for a laptop or an Orange Pi 5, and those of the chosen feeder. Every flat part in the 3D model has a
matching DXF, drawn from the same sketch as the solid, and a test compares them. Two
boards are sawn from thicker or larger stock and have no file: the 240 × 240 × 6 mm base
board and the 9 mm feeder plate with its chute opening.

To remove an upper bin, lift it 11 mm and pull; one hand is enough. Its bottom corner rests on the hub
ledge and two hooks drop 10 mm into the ring above. The step behind its back wall stands 14 mm up on a printed `hub_spacer`, so a lifted bin cannot
ride up on it. A bottom bin lifts straight off.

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
- **Two parts.** The walls butt at a height of 320 mm, above the rim of the bottom bins and below the lowest
  mouth. Inside, the two parts are one straight 90 × 90 mm bore without a step. Outside, a 3 mm splice plate with four
  M3 bolts bridges each side, and the lower bracket clamps the outer wall with four more. The inner wall of the
  cuff runs on 9 mm past the joint and centres the cuff between the upper sides. The cuff keeps the 96 × 96 mm section
  that the whole chute had at the rim.
- **Fastening.** Two printed angles hang the chute from the feeder plate and two brackets hold it to the chute
  post. The walls end flush under the plate. Its opening is 91 × 91 mm: the 90 mm bore and 0.5 mm a side.
- **Wires.** Three ears of the left side stand behind the outer wall, each with a pair of 5 × 2.5 mm slots, and each bracket has two ears.
  Tie the servo wires there on their way up. No zip tie passes through the bore, where a flap or a piece could catch it.
- **Mouths.** Cheeks lap the outside of the chute and the sill sits in notches of its edge. Open the flap, take
  off four nuts, and the mouth slides towards the drum, past the pivots and the crank. Each roof covers the joint with the sill
  above it, so take the mouths off from the bottom up.
- **Visor.** `hood_visor` goes on from the lower end of the roof and slopes down over the bin to a radius of 95 mm, 6 mm above the bin walls.
  A pin that bounces up or sideways hits it and falls back into the bin. The mouth stays 55 mm high.
- **Shingle.** The nose of the open flap reaches 3 mm over the top edge of the lip and lies about 4 mm above it: a
  step down in the direction of travel, never up.
- **Flap edges.** The gap is 0.5 mm a side, less than the thinnest LEGO panel. Only two narrow lands come
  that close. A rebate between them, 1.7 mm deep, leaves room for whatever is forced past.
- **Slide tape.** Line the inside of the chute sides and mouth cheeks next to the flap with PTFE or UHMW-PE tape,
  0.13 to 0.25 mm thick. Take its thickness off the 0.5 mm gap. Do not use rubber or foam there: it grips
  pieces and drags on the flap.
- **Flap on its two pivots.** Nothing is cut, filed or screwed inside the chute. Hold the flap in place from the drum side, with the mouth off.
  On the servo side push a Ø3 × 40 mm D-shaft through crank arm and bushing, 20 mm into the D-shaped socket of the flap, and tighten
  the grub screw of the crank on its flat, which looks towards the drum when the flap is closed. On the other side press a Ø3 × 20 mm dowel pin 10 mm into the flap and
  clamp the collar on it, just off the bushing. To take the flap out, loosen the crank and pull the shaft; pull the pin by its collar.
  The linkage keeps the shaft from sliding out. The pin is held outwards only by its press fit: if yours is loose, print the hole smaller.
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

1. Unplug the servos from their converter, which stays on the post, and lift off all bins.
2. Undo the four screws through the feeder plate and the T-slot screw of each bracket.
3. Lower the chute 32 mm, move it 45 mm sideways (+Y) past the post, then 25 mm towards the drum, and
   slide it out along +Y.

## Wires

| Lead | Way | Take |
|---|---|---|
| AS5600, I²C | from the holder under two saddles to the controller box | 0.48 m; SDA and SCL each twisted with GND, 2.2 kΩ pull-ups |
| 24 V and PWM of the servos | under the other two saddles to the chute post, down one clip to the converter | 1.08 m, 1.35 m at most |
| 6 V to the servos | from the converter along the post and the ears of the chute | the servos' own leads |
| Drum motor | up the post beside it, two clips | 1.5 m |
| Index sensor | along the lower -X beam, two clips, then with the drum motor | 1.5 m |
| Motors of C4 and C1 | over the four saddles on the feeder plate and through the wire slot | 1.5 m |
| Cameras, USB | the same way, to the hub | 1.5 to 2.0 m |
| Mains | from a right-angle plug straight down inside the frame | your own length |
| 24 V of the supply | coil under its plug, DIN adapter, master switch, four WAGO 221-415, fuse for fan and converters | its own 1.2 m, uncut; 16–18 AWG behind the adapter |
| LED rings | with the cameras, to a PWM MOSFET output of the mainboard | 22 AWG, 1.5 to 2.0 m |
| 5 V to the hub | from the converter above it | 18–20 AWG, short |
| USB of a laptop | to `usb_panel_port`, and from its back to the hub | the lead of the hub, and one of your own |
| 24 V to the mainboard, 5 V to an Orange Pi 5 | on the electronics plate | 16–18 AWG |

Crimp a ferrule on every stranded wire that goes into a screw terminal. Never tin it: solder creeps under the screw, and the joint gets loose and hot.

`cable_clip_2020` snaps into the slot of a profile. Push a wire in between the outer arm and the lip under it, one at a time and round the bend. The two arms overlap by 65°, so a wire
cannot leave sideways, down or along any other straight line. The ways of the first two leads are drawn in `detail_electronics.png`, and a test measures them.
Where the servo lead crosses under the gantry beam, tie it up to the beam: 19 mm are left there to the shaft head.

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
with two countersunk M3 × 10 screws from below, washers and nuts on top. Their heads end flush with the ceiling of the hollow, 1 mm over the magnet cap. Its four M3 × 35 screws come from below into nuts that are captive in the roof, so nothing has to be held in the 16 mm under
the gantry beam. The screws out, it lifts 7.5 mm, over the magnet, and comes out through the side window. The screws of the board then pass 1.5 mm under the beam, between the two shims.

### Bottom bearings

| Height | What | Turns |
|---|---|---|
| 94–106 mm | Thrust bearing 51107, 35 × 52 × 12 mm, on the base board | its upper race |
| 106–107.2 mm | `bottom_collar`, Ø35.1 × Ø38.8 mm | yes |
| 107.2–114.2 mm | Radial bearing 6807-2RS, the same as at the top | its inner ring |
| from 104 mm up | Journal Ø34.75 mm, one piece with `drive_wheel_188t`, whose 45° shoulder sits on the inner ring | yes |

The weight of the drum goes from the clamped hub of the wheel through the inner ring of the 6807 and the collar into the upper race of the 51107, and from its lower race into the board.
The 6807 takes the pull of the belt, which runs at 109.5 to 119.5 mm. Its outer ring is free to slide in the housing, so it never gets any of the weight. The journal belongs to the wheel
because a separate one would leave the middle of the wheel in the air on the print bed; so belt, bearing and hub also share one axis.
`bottom_bearing_housing` stays 2 mm off the turning wheel all round, and is open below: the 51107 lies on the birch itself.

To put it together: screw the housing on loosely and lay in the 51107 with some grease, the race with the Ø35 bore on top. Push the 6807 and then the collar on the journal of the wheel.
Set the drum down and fasten the bearing at the top. Turn the drum by hand a few times: the housing moves up to 2 mm any way until it is centred. Then tighten its four screws from below, crosswise,
and check that the drum still turns as freely.

The drum motor is a NEMA 17: 42.3 mm square, holes on a 31 mm square, Ø22 mm boss, Ø5 mm shaft. It slides ±9 mm along the belt before its
four M3 screws are tightened (two M3 × 12 and, through the slide of the tensioner, two M3 × 20). They come from below, on wide washers that bridge the
slots, and end 3.2 mm deep in the motor face. The motor is turned by 45°, so the slots run beside each other. It stands on a 3 mm birch
shim, whose opening takes the boss of the motor face. So the printed plate is flat, prints without support, and gets less of the heat.

| Drum, all bins full | 180° in 3 s | 180° in 2 s |
|---|---|---|
| Torque margin, 2+1 | **2.36** | 1.22 |
| Torque margin, 3+1 | 2.26 | 1.16 |

The margin is against 0.20 N·m, half of the 0.40 N·m holding torque. Three seconds is the design speed; at two seconds hardly any reserve is left.

### Motor bracket

- **Material: print `motor_bracket`, `tensioner_slide`, `bearing_housing`, `as5600_holder`, `top_collar`, `magnet_cap`,
  `drive_wheel_188t`, `bottom_bearing_housing` and `bottom_collar` in PETG, ABS or ASA, not in PLA.** The motor
  can reach 50 to 65 °C, and PLA creeps at that temperature under the constant pull of the belt. Use at least five walls
  and 40 % infill, and print the bracket with the motor plate on the bed: it then needs no support under the plate.
- **Four M5 screws** hold it to T-nuts in the two base beams, two in each. All are reached from above through the legs.
- **Ribs.** One at the outer edge of each leg ties the plate to the foot of the leg, and the boss of the tensioner does the same job on the
  first leg. All stay clear of belt, pulley and keys over the whole stroke. No wall is under 4 mm, and the bracket weighs 152 g with the guard (171 g without it in v0.11).
- **Belt guard, in the same print.** The plate reaches over the belt up to an arc 305.5 mm from the drum axis, 5.5 mm clear of the bottom ring, and
  two 4.2 mm skirts under it stand on either side of the belt, 5.5 mm from it or more over the whole stroke. Each bends into the rib of its leg, flush with the edge of the plate. It has no screws and nothing to leave off.

### Belt and tensioner

The pitch length of the belt, for 188 and 20 teeth with 2 mm pitch, follows from the distance between the axes:

| Motor in its slots | Pitch length |
|---|---|
| −9 mm, towards the drum | 938.97 mm |
| 0 | 956.78 mm |
| +9 mm, away from the drum | 974.60 mm |

A standard **`960-2GT-10`** closed belt (480 teeth, 10 mm wide) is taut at **+1.6 mm**, near the middle of the slots. A
**`950-2GT-10`** (475 teeth) is taut at −3.4 mm. The belt runs 2.5 mm above the foot of the drive wheel and 3.5 mm below the deck ribs, in the middle of the pulley.

An M5 × 50 cap screw pulls the motor away from the drum, parallel to the belt axis. Its head bears on a boss of the bracket.
Its nut sits in a small printed slide under the motor plate, through which two of the motor screws go, so
it cannot turn. The nut has to be in the slide and not in the bracket, because a screw that pulls needs its nut in the
part that moves. The screw runs 22 mm beside the belt axis: on the axis itself the corner post would block the key.

1. Drop an M5 nut into the slide from above. Hold the slide under the plate and start its two M3 × 20 screws with their wide washers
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

1. **Exact geometry** (`uv run pytest`, and `uv run pytest -m release` before a release): solid-to-solid interference over several drum angles and
   flap positions, the cartridge in several poses, the mitres of the baffles and the lock of the staves, the teeth in mesh, the washers and nuts, the whole stroke of the linkage, of the motor slots and of the belt tensioner, clearances, wall thickness, bin
   retention, export round trips. Balls of Ø48 mm (upper bins) and
   Ø80 mm (bottom ring, through the cartridge to C2) are moved along the piece's path and must touch nothing.
   Positive controls prove that the interference and ball checks can fail.
2. **Physics** (`uv run tinysorter-cad report`): mass, inertia, motor, belt and tipping margins measured
   on the solids.
3. **Rendered sheets** (`uv run tinysorter-cad render`): open all seven PNGs and look for floating,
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
  margin of 3.46 at 90 % gear efficiency. The weight on the pinion holds the teeth together 4.9 times over.
- GT2 belt is rated at 111 N per 25.4 mm of width, so 44 N at 10 mm. This is scaled from a general figure, not
  taken from a 10 mm data sheet.
- Screws and nuts are smooth nominal shapes. Those inside the V2 channels, wiring
  and guards are not. Sensors, servos and electronics are envelopes.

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
- **A held stall can overload the belt.** Turning the full drum 180° in 3 s pulls about 13 N, and the motor stalling at its dynamic torque of 0.20 N·m
  pulls 31 N, below the 44 N rating. But standing still at its full holding torque of 0.40 N·m it could pull 63 N. Set the current of the driver to about 65 % or less.
- **The tensioner can overload the belt.** An M5 screw pulls far harder than the 44 N rating. Stop as soon as the belt is taut.
- **The motor bracket is not calculated for creep.** Its shape is stiffer than in v0.5, but no load or temperature was
  simulated. Check the belt tension again after the first day of warm running.
- **The motor shaft has to be 24 mm long** to hold the pulley over the full width of the belt. Measure yours.
- **The rings hold a bottom bin only 3 mm deep.** They locate it; they do not lock it.
- **The flap turns on two short pivots.** The play of the D-socket and the press fit of the pin depend on your printer. Check for slip and play
  after some thousands of strokes, and the 0.5 mm side gap after a humid week: plywood moves.
- **The drum stands on 10 cm² of the base board.** The 51107 presses the 6 mm birch between the cross beams, 120 mm apart. By hand calculation it sinks less than 0.5 mm under a full drum, not tested.
  That moves the magnet away from the encoder by as much, and its gap may be 0.5 to 3 mm.
- **The master switch is made for thin panels.** The clips of a KCD1 hold in 1 to 3 mm, not in 6 mm birch: add a drop of hot glue from behind, and measure yours before you cut its hole.
- **No firmware of Sorter V2 drives a 5-axis printer board**, and on the SKR Pico it expects a PCA9685 for the servos. See [Electronics](#electronics-four-choices-one-plate).
- **The deck is one Ø600 piece of 6 mm plywood**, too large for most hobby lasers. Order it, or rout it.
- **All ways into C2 are estimates.** The ball follows an assumed fall line. Try each discharge with real pieces first.
- **The cartridge is small.** 2.2 L tumble, against 8.5 L in C1: refill it, or keep a second one ready.
- **The baffles step up at their crest.** They step down 1.5 mm at the wall, but flat boards cannot do so over their whole depth. Watch large flat pieces in the first test.
- **The teeth have not been cut yet.** Kerf, damp birch and an out-of-round hoop eat up the 0.3 mm of backlash. Cut one hoop first.
- **The 80 mm ball has 0.1 mm to the camera ring of C2.** The ring is an envelope; measure yours before you cut the yokes.

The V2 channel positions come from Sorter V2 by Basically Technologies LLC and its contributors. See
[ATTRIBUTION.md](../ATTRIBUTION.md) for credits and licence terms.
