# tinysorter CAD

Parametric 3D model of the desktop sorter, written in Python with build123d. It follows
[ADR 0003](../docs/adr/0003-desktop-compact-architecture.md). Nothing has been built yet: every number here is calculated `[C]` on
the solids or estimated `[E]`, none is measured.

| | `desktop_2lvl` | `desktop_3lvl` |
|---|---|---|
| Bins, from the top level down | 8 + 16 = 24 | 8 + 12 + 16 = 36 |
| Frame, width × depth | 455 × 395 mm | 470 × 395 mm |
| Over all, flaps closed | 465 × 395 × 612 mm | 483 × 395 × 722 mm |
| Top of the feeder plate / lip of the mini helix | 320 / 486 mm | 430 / 596 mm |
| Largest ball, wide levels / lowest level | Ø64 / Ø40 mm | Ø64 / Ø40 mm |
| Flaps with a fixed servo | 1 | 2 |
| Empty mass | 10.6 kg | 11.7 kg |
| Parts: used / to order / in packs and kits `[E]` | 391 / 410 / 398 € | 425 / 443 / 431 € |

LEGO goes into the mini helix, which pours it into C3, then C4, then the chute. A flap sends each piece to one level, and the drum
turns the right bin to the chute. No cable, sensor or actuator turns with the drum.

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

The build cache notices a change in any geometry source. `--no-build-cache` skips it.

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
- **Certified external 24 V 120 W PSU — NEVER on any cost-cut list!** It is strapped on whole, and nobody opens, cuts or replaces it.
- Both cameras are listed as OV9732 (720p). Bench test B4 decides whether C4 needs 1080p, 2K or 4K: do not buy that one yet.

## Laser-cut parts

Each machine has its own folder with the DXFs: `birch_3mm_*`, `birch_6mm_*`, one `bin_*_cardboard` for each bin size, and two coupons. All are in
millimetres, fit a bed of 400 × 300 mm and already include half the kerf. Do not mix the folders.

1. **Cut `calibration_3mm.dxf` and `calibration_6mm.dxf` first**, from the same sheets and with the same settings as the machine. The tab has to go into its slot by hand
   without play, and an M3 nut has to drop into the T-slot.
2. If a fit is off, set `ply`, `deck_ply`, `kerf`, `dry_fit` or `joint_fit` in `params.py` and build again.
3. Fold and glue one cardboard bin of each size before you cut the rest. Board thicker than 3 mm does not fit.

## Printed parts

Every part of ours prints without supports and fits a bed of 220 × 220 mm; `bom.html` says how each one lies on the bed and which need PETG. Drum, housings, flaps and pinion must be PETG:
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

- **Friction, bounce and jams are not modelled.** The ball checks only prove that there is room along an assumed path.
- **Each level is served at its own drum angle**: −22.5°, −15° and −11.25° for bin 1 of 8, 12 and 16. The firmware has to turn the drum for each.
- **Many "5:1" gearboxes are 5.18:1.** Set the steps for each turn from the data sheet, and home on the index sensor, which gives one pulse a turn.
- **The motor margin assumes half of the holding torque** while moving, and loose LEGO at 0.26 kg/L `[E]`.
- **The boards are envelopes** with the usual hole patterns. Measure yours before you cut `electronics_plate`.
- **The master switch is made for thin panels.** In 6 mm birch its clips do not hold: add a drop of hot glue from behind.
- **A 1×15 beam falls 80 mm from C3 to C4**, less than its length. Test it; the stand of C3 can also be built for 100 mm (`c3_drop`).

The V2 channels come from Sorter V2 by Basically Technologies LLC and its contributors. See
[ATTRIBUTION.md](../ATTRIBUTION.md) for credits and licence terms.
