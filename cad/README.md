# tinysorter CAD

Parametric 3D model of the desktop sorter, written in Python with build123d. It follows
[ADR 0003](../docs/adr/0003-desktop-compact-architecture.md). Nothing has been built yet: every number here is calculated `[C]` on
the solids or estimated `[E]`, none is measured.

| | `desktop_3lvl` (default) | `desktop_2lvl` |
|---|---|---|
| Bins, from the top level down | 8 + 12 + 16 = 36 | 8 + 16 = 24 |
| Frame, width × depth | 500 × 395 mm | 500 × 395 mm |
| Over all, flaps closed | 512 × 395 × 776 mm | 512 × 395 × 660 mm |
| Top of the feeder plate / lip of the mini helix | 480 / 650 mm | 364 / 534 mm |
| Largest ball through the chute, wide levels / lowest level | Ø64 / Ø40 mm | Ø64 / Ø40 mm |
| Flaps with a fixed servo | 2 | 1 |
| Empty mass | 13.0 kg | 11.7 kg |
| Birch beds of 400 × 300 × 6 mm | 10 | 8 |
| Parts: used / to order / in packs and kits `[E]` | 442 / 458 / 446 € | 406 / 424 / 412 € |

LEGO goes into the mini helix, which pours it into C3, then C4, then the chute. A flap sends each piece to one level, and the drum
turns the right bin to the chute. No cable, sensor or actuator turns with the drum.

The chute, with C4 over it, is turned by 8° (`chute_angle`) towards +Y, which leaves the -Y half of the plate to a barrel of Ø148 × 200 mm at 30°. Its outer
wall is flat from top to bottom and has no opening, and it narrows across only: 120 × 74, 70 × 74 and 50 × 74 mm inside (the machine with two levels has no 70 mm
part). Every flap turns on the side of the drum, at the root of its lip. Closed, it stands before the window of its level; open, it lies across the shaft. The closed flap of level 1 ends 2.3 mm
under the feeder plate, whose edge covers it: nothing that falls down the shaft can get into level 1. The hole in the plate shows the shaft alone: no end of a flap, no sill, no bin.
A 1×15 beam that leaves C4 along its tangent falls through that hole flat, with 9.4 mm to spare in X and 4.6 mm in Y `[C]`.

## Quick start

Requires [`uv`](https://docs.astral.sh/uv/). It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad build          # both machines: GLB, DXF, viewer.html, bom.html, bom.json, index.html
uv run tinysorter-cad build --step   # the same plus STEP AP242
uv run tinysorter-cad bom            # only bom.json and bom.html, and the totals
uv run tinysorter-cad render         # ten PNG sheets; run it alone, it uses three cores
uv run tinysorter-cad report         # masses, inertia, motor and tipping margins, as JSON
```

Everything goes to `cad/out/`, which git ignores. `build`, `bom` and `report` need only `build123d`; `render` and the tests need the dev
group, which `uv run` installs by default. Add packages with `uv add`, so that `uv.lock` stays correct.

## Tests

```bash
uv run pytest -q                  # every day: about 10 s once the solids are in the build cache
uv run pytest -q -m ""            # plus the release test: every file, page, link and picture
uv run pytest -q --cache-clear    # builds all solids again
uv run pytest -q --exact          # no fast prefilters, only the exact kernel
```

The build cache notices a change in any geometry source. It also keeps what `analysis.py` measured on single shapes (thinnest walls, overhangs, volumes that two solids
share), and drops that when `analysis.py` changes too. `--no-build-cache` skips all of it.

## Viewer

Open `cad/out/viewer.html`. It is one file with the geometry inside; it needs no server, network or library.

| Action | `CATIA` mode (default) | `Standard` mode (trackpads) |
|---|---|---|
| Pan | Middle button | Right button, or Shift + left |
| Rotate | Middle + left or right, inside the circle | Left button |
| Roll | The same, outside the circle | - |
| Zoom | Hold middle and click left or right once, Ctrl + middle, or the wheel | Wheel |
| Centre on a point | Click the middle button on it | The same |
| Select a part | Click it; `Esc` clears | The same |

On a touch screen one finger orbits, two pan and zoom, and a double tap sets the centre. The tree on the left has one leaf for every part
that is made or bought: a checkbox hides it, `Find part…` searches it.

**Links.** `viewer.html?variant=desktop_3lvl&focus=bearing_6204` highlights every part of one row of the parts list. `focus` also takes the
name of a part or of a DXF, or a path of the tree. The other parameters are `proj=persp`, `nav=standard`,
`view=Front`, `angle=-15`, `helix=45` and `flap=2`.

## Bill of materials

`bom.html` compares both machines and lists every part with a picture, its place in the machine, a link to the viewer, a checkbox, search,
CSV and the packs worth buying. It works offline. `bom.json` has the same rows without pictures.

- Every solid of the model is counted in exactly one row, and `build` stops at a part that has none. Only a T-slot screw is in two: the model draws it as one
  solid with its nut.
- **Used** is the exact count. **Order** adds a fifth to screws, nuts, washers and small bearings and rounds up to packs. **Packs and kits** is the
  same order bought as sets.
- Prices are estimates `[E]` in euros with VAT, without shipping or tools. The V2 parts are counted at 500 g each `[E]`.
- **Certified external 24 V 120 W PSU — NEVER on any cost-cut list!** It stands whole in a birch cradle, held by two end boards and a bar in front, without a zip tie. Nobody opens, cuts or replaces it.
- Both cameras are listed as OV9732 (720p). Bench test B4 decides whether C4 needs 1080p, 2K or 4K: do not buy that one yet.

## Laser-cut parts

Each machine has its own folder with the DXFs: `birch_6mm_*`, one `bin_*_cardboard` for each bin size, and one coupon. All birch is 6 mm thick. All are in
millimetres, fit a bed of 400 × 300 mm and already include half the kerf. Do not mix the folders.

1. **Cut `calibration_6mm.dxf` first**, from the same sheet and with the same settings as the machine. The tab has to go into its slot by hand
   without play, an M3 nut has to drop into the T-slot, and one printed `bin_clip` has to press into its slot and stay there.
2. If a fit is off, set `deck_ply`, `kerf`, `dry_fit`, `joint_fit` or `clip_fit` in `params.py` and build again.
3. Fold and glue one cardboard bin of each size before you cut the rest. Board thicker than 3 mm does not fit.

No hole in birch is countersunk: screws have socket or button heads on washers. The free Ø3.2 mm holes are for what you add later. The slot for cables in the feeder plate
lies outside the drum.

Every shelf lies on a printed flange of Ø116 mm and is clamped by a ring on top of it with six M5 × 20. A `bin_clip` between any two bins keeps them from sliding out or
around; lift a bin by 5 mm to take it out.

## Printed parts

The shell of the chute is two prints on both machines, `chute_top` and `chute_lower`, joined by four M3 × 16.

Every part of ours prints without supports and fits a bed of 220 × 220 mm; `bom.html` says how each one lies on the bed and which need PETG. Drum, clips, housings, flaps and pinion must be PETG:
PLA creeps under a clamp and beside a warm motor.

C3 and C4 are the unmodified STLs of Sorter V2 and only envelopes here. Their 240 mm stator needs a bed of 256 mm.

## Changing the model

| File | What it holds |
|---|---|
| `params.py` | every dimension, both presets, the camera angles |
| `frame.py`, `drum.py`, `bins.py`, `chute.py` | frame and drive; what rotates; cardboard bins, kerf, nesting and DXF; chute, flaps and linkages |
| `mini_helical.py`, `channels.py`, `feeder.py`, `electronics.py` | what stands on the feeder plate, and the open electronics plate |
| `core.py`, `panels.py` | materials and hardware; boards that slot and bolt together |
| `assembly.py` | joins everything |
| `analysis.py` | clearances, balls, overhangs, walls, loads |
| `export.py`, `bom.py`, `thumbs.py`, `render.py`, `cli.py` | files, pages, pictures, commands |

**Never model a helical thread.** Use plain cylinders, cones and hexagons: threads only make files and checks slower. Aluminium is only cut to length: no
drilling, no tapping. No heat-set inserts.

After a change, run the tests, then `report`, then `render`, and look at all ten sheets: numbers do not show a part that floats or is upside down. Then
look at the viewer. None of this replaces a prototype.

## Known limits

- **What C4 lets through is less than the chute takes.** Between its finned rotor and the edge of the opening only a ball of about Ø51 mm falls straight down `[C]`; the Ø64 mm are
  those of the chute, checked from below C4.
- **Friction, bounce and jams are not modelled.** The ball checks only prove that there is room along an assumed path.
- **Each level is served at its own drum angle**: −14.5°, −7° and −3.25° for bin 1 of 8, 12 and 16, which is `chute_angle` less half a bin. The firmware has to turn the drum for each.
- **Many "5:1" gearboxes are 5.18:1.** Set the steps for each turn from the data sheet, and home on the index sensor, which gives one pulse a turn.
- **The motor margin assumes half of the holding torque** while moving, and loose LEGO at 0.26 kg/L `[E]`.
- **The boards are envelopes** with the usual hole patterns. Measure yours before you cut `electronics_plate`.
- **The edges of ramps, sills and flaps are blades on purpose**, down to 0.5 mm at their tips: nothing can rest on them.
- **The master switch is made for thin panels.** In 6 mm birch its clips do not hold: add a drop of hot glue from behind.
- **A 1×15 beam falls 80 mm from C3 to C4**, less than its length. Test it; the stand of C3 can also be built for 100 mm (`c3_drop`).

The V2 channels come from Sorter V2 by Basically Technologies LLC and its contributors. See
[ATTRIBUTION.md](../ATTRIBUTION.md) for credits and licence terms.
