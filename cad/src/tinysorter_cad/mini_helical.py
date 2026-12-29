"""The mini helix as an envelope: a tilted barrel that feeds C3 a few pieces at a time, on three rollers, and turned by a pinion.

Two rollers under the track carry the front, one on the axis carries the back and takes all of the thrust; gravity alone holds the barrel. The gear
ring and the pinion are drawn as smooth cylinders over the tips of their teeth, so their axes stand 4 mm further apart than the pitch radii ask for.
Frame: the axis of C3 at plate height, with x the way the barrel points.
"""

from functools import lru_cache
from math import cos, radians, sin

from build123d import Compound, Edge, Face, Location, Plane, Pos, Shell, Solid, Vector, Wire

from .core import box, cyl, group, part, prism
from .params import HELIX_AXES as AXES
from .params import HELIX_BASE, HELIX_LEGS, HELIX_WING, NEMA17, NEMA17_LONG, SorterConfig
from .params import HELIX_BODY as BODY
from .params import HELIX_CONTACT as CONTACT
from .params import HELIX_INNER as INNER
from .params import HELIX_LENGTH as LENGTH
from .params import HELIX_PINION as PINION_R
from .params import HELIX_REAR as REAR
from .params import HELIX_RING as RING
from .params import HELIX_RING_Z as RING_Z
from .params import HELIX_ROLLER as ROLLER
from .params import HELIX_TRACK as TRACK
from .params import HELIX_YOKE as YOKE

FLOOR = 2.4  # of the closed end
# The flight leans towards the mouth by a little more than 45 deg; pieces lie in the groove between it and the wall. Its depth, thickness along the
# barrel, slope and rise per turn, and the bevel of its crest towards the mouth, so that nothing wedges there
FIN, FIN_THICK, LEAN, PITCH, BEVEL = 20.0, 3.8, 1.05, 62.0, 1.8
TRACK_Z = RING_Z[0] - 8, RING_Z[0]  # both ends of the rolling track; the gear ring follows

# The drive, for its torque: module 2, 20 deg, 79 : 20 teeth. The pinion is drawn over its tips
MODULE, PRESSURE, TEETH, PINION = 2.0, radians(20), 79, 20


def tube_frame(cfg: SorterConfig) -> Plane:
    """Axis of the barrel as local z from the closed end, local x pointing up."""
    base, axis, up = cfg.helix_axis
    return Plane(origin=base, x_dir=up, z_dir=axis)


def place(cfg: SorterConfig) -> Location:
    x, y, _ = cfg.channel_at("C3")
    return Location((x, y, 0), (0, 0, cfg.helical_heading))


def tilted_frame(cfg: SorterConfig) -> Plane:
    """That of the barrel, in the frame of the feeder."""
    return Plane(place(cfg) * tube_frame(cfg).location)


def lip(cfg: SorterConfig) -> Vector:
    """Lowest point of the mouth, in the frame of the feeder: here pieces drop into C3."""
    return tilted_frame(cfg).from_local_coords(Vector(-INNER, 0, LENGTH))


# Barrel ----------------------------------------------------------------------------

def _flight() -> Solid:
    """Left-handed, from under the floor to past the mouth: five ruled faces between helices, and two ends. It starts so far under the floor that all of
    it grows out of that: no step, and no ledge."""
    z, root, crest = FLOOR - LEAN * (FIN + 0.6) - FIN_THICK, INNER + 0.6, INNER - FIN
    rise = LEAN * (root - crest)
    corners = [(root, z), (root, z + FIN_THICK), (crest + BEVEL, z + FIN_THICK + rise - LEAN * BEVEL), (crest, z + FIN_THICK + rise - LEAN * BEVEL - BEVEL), (crest, z + rise)]
    lines = [Edge.make_helix(PITCH, LENGTH - z, r, center=(0, 0, h), lefthand=True) for r, h in corners]
    sides = [Face.make_surface_from_curves(a, b) for a, b in zip(lines, lines[1:] + lines[:1])]
    ends = [Face(Wire.make_polygon([e @ k for e in lines], close=True)) for k in (0, 1)]
    return Solid(Shell([*sides, *ends]))


@lru_cache(maxsize=1)
def barrel() -> Solid:
    """From its closed end at z = 0 to the mouth."""
    body = cyl(BODY, 0, LENGTH) - cyl(INNER, FLOOR, LENGTH + 1) + (_flight() & cyl(INNER + 0.6, FLOOR - 0.5, LENGTH))
    body += [s - cyl(BODY - 0.5, 0, LENGTH) for s in (cyl(TRACK, *TRACK_Z), cyl(RING, *RING_Z))]
    return part(body, "helical_barrel", "print_wall")


def barrel_sweep(play: float = 0.0) -> tuple[Solid, ...]:
    """What the turning barrel can touch, as cylinders. `play` makes all of it thicker, to ask for that much air."""
    return cyl(BODY + play, -play, LENGTH + play), cyl(TRACK + play, TRACK_Z[0] - play, TRACK_Z[1] + play), cyl(RING + play, RING_Z[0] - play, RING_Z[1] + play)


# Cradle ----------------------------------------------------------------------------

def _cradle(f: Plane) -> Solid:
    """Two yokes square to the barrel, whose feet go straight down to one base."""
    def at(d, z):  # x and height of a point d under the axis
        p = f.from_local_coords(Vector(-d, 0, z))
        return p.X, p.Z

    def leg(ds, zs, wide):
        """From d0 to d1 under the axis square to the barrel, and on down to the plate."""
        (d0, d1), (z0, z1) = ds, zs
        a, b, c, d = at(d0, z0), at(d0, z1), at(d1, z1), at(d1, z0)
        return Pos(0, f.origin.Y, 0) * prism([a, b, c, (c[0], 0), (d[0], 0), d], Plane.XZ, wide, both=True), d[0], c[0]

    (rear, x0, _), (front, _, x1) = (leg(*sizes) for sizes in HELIX_LEGS)
    (half, high), (end, more) = HELIX_BASE, HELIX_WING
    side, down = (TRACK + ROLLER) * sin(radians(CONTACT)), (TRACK + ROLLER) * cos(radians(CONTACT))
    wing = box(-end, more - down, -side - more, side + more, *YOKE) - cyl(BODY + 3, YOKE[0] - 1, YOKE[1] + 1)
    body = rear + front + box(x0, x1, f.origin.Y - half, f.origin.Y + half, 0, high) + f.location * wing
    body -= f.location * (cyl(BODY + 3, YOKE[0] - 1, YOKE[1] + 1) + cyl(12, YOKE[0] - 1, YOKE[1] + 1, -AXES))
    body += [f.location * cyl(4, YOKE[1] - 1, TRACK_Z[0] + 0.5, -down, s * side) for s in (-1, 1)]
    return part(body, "roller_cradle", "board")


def build_helix(cfg: SorterConfig) -> Compound:
    f, where = tube_frame(cfg), place(cfg)
    a = radians(CONTACT)
    side, down = (TRACK + ROLLER) * sin(a), (TRACK + ROLLER) * cos(a)
    rollers = [cyl(ROLLER, TRACK_Z[0] + 0.5, TRACK_Z[0] + 7.5, -down, s * side) for s in (-1, 1)] + [cyl(ROLLER, REAR[1], 0)]
    placed = where * f.location
    return group("mini_helical", [
        part(where * _cradle(f), "roller_cradle", "board"), *(part(placed * r, "roller_608", "steel") for r in rollers),
        part(placed * box(-AXES - NEMA17 / 2, -AXES + NEMA17 / 2, -NEMA17 / 2, NEMA17 / 2, YOKE[0] - NEMA17_LONG, YOKE[0]), "helical_nema17", "motor"),
        part(placed * (cyl(PINION_R, *RING_Z, -AXES) + cyl(8, YOKE[0], RING_Z[0] + 1, -AXES)), "drive_pinion", "print"),
        part(placed * barrel(), "helical_barrel", "print_wall")])
