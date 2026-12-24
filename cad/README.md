# tinysorter CAD

Parametric 3D model of the inverted-drum sorter, written in Python with
[build123d](https://build123d.readthedocs.io/). It is a concept model for review: nothing has been
built, and the feeder above the plate is an envelope, not a set of printable parts.

## Quick start

Requires [uv](https://docs.astral.sh/uv/). It installs Python 3.12 and the exact locked packages.

```bash
cd cad
uv run tinysorter-cad build          # GLB, laser DXF and viewer.html
uv run tinysorter-cad build --step   # the same plus STEP AP242, for SolidWorks and others
uv run tinysorter-cad render         # four PNG review sheets
uv run tinysorter-cad report         # masses, inertia, motor and tipping margins (JSON)
uv run pytest                        # geometry and physics checks, four processes
```

Everything is written to `cad/out/`, which git ignores. Add packages with `uv add`, never with
`uv pip install`, so that `uv.lock` stays correct.

## Looking at the model without SolidWorks

Double-click `cad/out/viewer.html`. It is one file with the geometry inside, uses plain WebGL 2,
and needs no server, network or library. You can switch feeder, hide sub-assemblies, turn the drum,
open a flap and show a 1.60 m person for scale. For scripted screenshots it accepts
`?variant=helical&view=Front&flap=2&human=1`.

The `.glb` files keep part names, hierarchy and colours and open in Blender, Windows 3D Viewer or
any glTF viewer.

## Two variants

| | `c1_c4` | `helical` |
|---|---|---|
| Feeder | Sorter V2 channels C1–C4 | Internal-helix tube in place of C1, then C2–C4 |
| Loading mouth | about 1.17 m | about 0.74 m |

Frame, drum, chute and bins are the same in both.

## Layout

| File in `src/tinysorter_cad/` | Contents |
|---|---|
| `params.py` | `SorterConfig`: every dimension, plus the two presets |
| `core.py` | Materials, 2020 profile, small solid helpers |
| `bins.py` | Laser-cut bins: one flat sketch per panel feeds both the solid and the DXF |
| `drum.py` | Shaft, drive wheel, bottom deck, compact hubs, bins |
| `frame.py` | 2020 frame, bearings, NEMA 23 and belt |
| `chute.py` | Straight 90 × 90 mm chute, three flaps, servos, shingle lips |
| `feeder.py` | Envelopes of the V2 channels and of the helical tube |
| `assembly.py` | Joins the sub-assemblies through joints; sets drum angle and open flap |
| `analysis.py` | Interference, clearance, mass, inertia, motor and tipping |
| `export.py`, `viewer.html` | GLB, STEP, DXF and HTML viewer |
| `render.py` | Annotated PNG sheets |

To try a change, build a new configuration:

```python
from tinysorter_cad.analysis import report
from tinysorter_cad.params import PRESETS

cfg = PRESETS["c1_c4"].with_(upper_bin_angles=(45, 60, 90))
print(report("c1_c4", cfg))
```

Upper levels accept 45°, 60° and 90° bins on the 24-slot grid. With a `bottom_ring_outer_radius`
too small to reach under the whole chute the model still builds, but `direct_drop` becomes false:
that design would need a ramp.

## Laser-cut bin

`cad/out/bin_45deg_3mm.dxf` holds the five panels of one bin on a sheet under 300 × 300 mm, in
millimetres, on the layer `CUT`. Outlines already include half the kerf. Before cutting a full set,
measure your sheet and your laser's kerf, set `ply`, `kerf` and `joint_fit` in `params.py`, and cut
one bin.

To remove a bin, lift it 8 mm and pull. Its bottom corner rests on the lower hub ledge and two hooks
drop 7 mm into the upper ring.

## The four-layer feedback loop

Each layer catches what the previous one cannot. Run all four after any change.

1. **Exact geometry** (`uv run pytest`): solid-to-solid interference over several drum angles and
   flap positions, clearances, bin retention, export round trips. A positive control proves that
   the interference check can fail.
2. **Physics** (`uv run tinysorter-cad report`): mass, inertia, motor and tipping margins measured on
   the solids.
3. **Rendered sheets** (`uv run tinysorter-cad render`): open all four PNGs and look for floating,
   inverted or misplaced parts, which numbers do not show.
4. **Human review** (`viewer.html`, or STEP in a CAD program): proportions, ergonomics and assembly.

None of this replaces a prototype: friction, bounce, jams and plywood tolerance are not modelled.

## Assumptions

- Mass uses effective densities per material (`core.py`). Printed parts count as about 60 % solid.
- Loose LEGO is 0.26 kg/L. A full bin is filled to 5 mm below its front rim and slopes up at 25°.
- The NEMA 23 delivers half of a 1.2 N·m holding torque while moving; friction is 0.2 N·m at the drum.
- Screws, wiring, guards, homing sensor and electronics are not modelled.

The V2 channel positions come from Sorter V2 by Basically Technologies LLC and its contributors. See
[ATTRIBUTION.md](../ATTRIBUTION.md) for credits and licence terms.
