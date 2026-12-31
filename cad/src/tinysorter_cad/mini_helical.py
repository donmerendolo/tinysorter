"""The mini helix: a printed barrel on a laser-cut cradle, which feeds C3 a few pieces at a time.

The barrel is one print that stands on its closed back: wall, inner flight, rolling track and gear ring. It runs on three 608
bearings, no more than it needs: two under the track carry the front, and one on the axis carries the back and takes all of the thrust.
Gravity alone holds it: pushed forward by 8 mm, it lifts out. A NEMA 17 drives it through a printed pinion.
Frame: the axis of C3 at plate height, with x the way the barrel points.
"""

from functools import lru_cache
from math import acos, atan2, cos, degrees, pi, radians, sin, sqrt, tan

from build123d import Compound, Cone, Edge, Face, GeomType, Location, Plane, Pos, Rot, Shell, Solid, Vector, Wire, extrude

from .core import MID, MIN, box, cyl, group, part, prism, tube
from .params import NEMA17, NEMA17_LONG, SorterConfig, front_profile, polar
from .params import HELIX_AXES as AXES

from .params import HELIX_BODY as BODY
from .params import HELIX_CONTACT as CONTACT
from .params import HELIX_INNER as INNER
from .params import HELIX_LENGTH as LENGTH
from .params import HELIX_PINION as PINION_R  # noqa: F401 - shared with render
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

THRUST_SEAT = 8.0
FLANK = 3
ADDENDUM, DEDENDUM, BACKLASH = 2.0, 2.5, 0.25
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
    corners = [
        (root, z),
        (root, z + FIN_THICK),
        (crest + BEVEL, z + FIN_THICK + rise - LEAN * BEVEL),
        (crest, z + FIN_THICK + rise - LEAN * BEVEL - BEVEL),
        (crest, z + rise),
    ]
    lines = [Edge.make_helix(PITCH, LENGTH - z, r, center=(0, 0, h), lefthand=True) for r, h in corners]
    sides = [Face.make_surface_from_curves(a, b) for a, b in zip(lines, lines[1:] + lines[:1])]
    ends = [Face(Wire.make_polygon([e @ k for e in lines], close=True)) for k in (0, 1)]
    return Solid(Shell([*sides, *ends]))


def outline(points):
    return Face(Wire.make_polygon(points, close=True))


def _half_tooth(teeth: int, r: float, backlash: float) -> float:
    """Half the angle, in degrees, that a tooth takes up at a radius: an involute on either side."""
    pitch = MODULE * teeth / 2
    base = pitch * cos(PRESSURE)

    def involute(radius):
        a = acos(min(1.0, base / radius))
        return tan(a) - a

    return degrees((pi * MODULE / 2 - backlash) / 2 / pitch + involute(pitch) - involute(max(r, base)))


@lru_cache(maxsize=None)
def gear(teeth: int, backlash: float) -> Face:
    """Outline of a spur gear with a tooth on the x axis; each flank is `FLANK` straight cuts, and radial below the base circle."""
    pitch = MODULE * teeth / 2
    root, tip = pitch - DEDENDUM, pitch + ADDENDUM
    low = max(root, pitch * cos(PRESSURE))
    radii = [low + (tip - low) * k / FLANK for k in range(FLANK + 1)]
    if low > root:
        radii.insert(0, root)
    return outline(
        [
            (*polar(r, 360 / teeth * k + side * _half_tooth(teeth, r, backlash)), 0)
            for k in range(teeth)
            for side, order in ((-1, radii), (1, radii[::-1]))
            for r in order
        ]
    )


def contact_ratio() -> float:
    """Pairs of teeth in mesh, on average."""
    r1, r2 = MODULE * PINION / 2, MODULE * TEETH / 2
    reach = [sqrt((r + ADDENDUM) ** 2 - (r * cos(PRESSURE)) ** 2) for r in (r1, r2)]
    return (sum(reach) - (r1 + r2) * sin(PRESSURE)) / (pi * MODULE * cos(PRESSURE))


@lru_cache(maxsize=1)
def barrel() -> Solid:
    """On its back, z = 0 to the mouth. Inside with the flight and outside with the teeth are made apart and sewn along their shared
    circles; the bevelled gear ring is one tooth sector cut by the cone and rotated once for every tooth instead of intersecting all teeth at once."""
    z0, z1 = TRACK_Z
    z2, z_cone = RING_Z[1], z0 - (TRACK - BODY)
    inside = cyl(BODY, 0, LENGTH) - cyl(INNER, FLOOR, LENGTH + 1) + (_flight() & cyl(INNER + 0.6, FLOOR - 0.5, LENGTH))
    # pocket of the rear bearing, and the cone that covers it
    r, seat = ROLLER + 0.1, THRUST_SEAT
    inside += cyl(r + 2.4, 0, seat + 1) + Pos(0, 0, seat + 1) * Cone(r + 2.4, 3, r - 0.6, align=(MID, MID, MIN))
    inside -= cyl(r, -1, seat) + Pos(0, 0, seat) * Cone(r, 0, r, align=(MID, MID, MIN))

    pitch = MODULE * TEETH / 2
    root, tip = pitch - DEDENDUM, pitch + ADDENDUM
    low = max(root, pitch * cos(PRESSURE))
    radii = [low + (tip - low) * k / FLANK for k in range(FLANK + 1)]
    if low > root:
        radii.insert(0, root)
    pts = [(*polar(rad, side * _half_tooth(TEETH, rad, BACKLASH)), 0) for side, order in ((-1, radii), (1, radii[::-1])) for rad in order]
    half_ang, r_in = 180.0 / TEETH, BODY - 0.5
    ring_pts = [(*polar(r_in, -half_ang), 0), (*polar(root, -half_ang), 0), *pts, (*polar(root, half_ang), 0), (*polar(r_in, half_ang), 0)]
    tooth = Pos(0, 0, z1) * extrude(outline(ring_pts), amount=z2 - z1)
    cone = Pos(0, 0, z1) * Cone(TRACK, TRACK + 12, 12, align=(MID, MID, MIN))
    tooth_bev = (tooth & cone) - cyl(BODY, z1 - 1, z2 + 1)
    ann_sec = outline(
        [(*polar(root - 0.5, -half_ang), 0), (*polar(TRACK + 1, -half_ang), 0), (*polar(TRACK + 1, half_ang), 0), (*polar(root - 0.5, half_ang), 0)]
    )
    ledge = (Pos(0, 0, z1) * extrude(ann_sec, amount=0.2) & cyl(TRACK, z1 - 0.1, z1 + 0.3)) - tooth
    ledge_faces = [-f for f in ledge.faces() if f.geom_type == GeomType.PLANE and abs(f.center().Z - z1) < 1e-4]
    tf = []
    for f in tooth_bev.faces():
        if f.geom_type == GeomType.CYLINDER and abs(f.radius - BODY) < 1e-4:
            continue
        if f.geom_type == GeomType.PLANE:
            if abs(f.center().Z - z1) < 1e-4:
                continue
            if abs(degrees(atan2(f.center().Y, f.center().X))) > half_ang - 0.05 and abs(f.normal_at().Z) < 0.1:
                continue
        tf.append(f)

    def wall(f):  # the plain cylinder, which the other half replaces
        return f.geom_type == GeomType.CYLINDER and abs(f.radius - BODY) < 1e-6

    skin = [f for f in inside.faces() if not wall(f)]
    low_s = cyl(BODY, 0, z_cone) + Pos(0, 0, z_cone) * Cone(BODY, TRACK, TRACK - BODY, align=(MID, MID, MIN)) + cyl(TRACK, z0, z1)
    skin += [f for f in low_s.faces() if f.geom_type != GeomType.PLANE]
    skin += [f for f in cyl(BODY, z2, LENGTH).faces() if f.geom_type != GeomType.PLANE]
    for k in range(TEETH):
        rot = Rot(0, 0, 360.0 * k / TEETH)
        skin.extend(rot * f for f in tf)
        skin.extend(rot * f for f in ledge_faces)
    return part(Solid(Shell(skin)), "helical_barrel", "print_wall")


@lru_cache(maxsize=1)
def pinion():
    """Teeth down on the bed. The D flat sits 2 mm from the shaft axis."""
    z0, z1 = RING_Z
    teeth = Pos(0, 0, z0) * extrude(gear(PINION, 0), amount=z1 - z0)
    bore = cyl(2.55, YOKE[1], z1 + 1) - box(2.05, 4, -4, 4, YOKE[1] - 1, z1 + 2)
    return (teeth + cyl(10, YOKE[1] + 0.8, z0 + 1)) - bore


@lru_cache(maxsize=None)
def barrel_sweep(play: float = 0.0):
    """Continuous sweep, including the track bevel and the conical bearing seat."""
    r, z = ROLLER + 0.1 - play, THRUST_SEAT - play
    body = cyl(BODY + play, -play, LENGTH + play)
    pocket = cyl(r, -play - 1, z) + Pos(0, 0, z) * Cone(r, 0, r, align=(MID, MID, MIN))
    start = TRACK_Z[0] - play
    bevel = Pos(0, 0, start - 4) * Cone(BODY + play, TRACK + play, 4, align=(MID, MID, MIN))
    return (body - pocket).solids()[0], bevel.solid(), cyl(TRACK + play, start, TRACK_Z[1] + play), cyl(RING + play, RING_Z[0] - play, RING_Z[1] + play)


def cradle(f, down, side):
    """Stringers run vertically in the shop frame. Tenons enter both tilted yokes."""

    def at(d, z):
        v = f.from_local_coords(Vector(-d, 0, z))
        return v.X, v.Z

    rear = box(-110, 15, -48, 48, *REAR) - cyl(4, -15, -7)
    front = prism(front_profile(down, side), Plane.XY.offset(YOKE[0]), 6)
    front -= [
        cyl(BODY + 3, 122, 130),
        cyl(11.25, 122, 130, -AXES),
        *(cyl(4, 122, 130, -down, s * side) for s in (-1, 1)),
        *(cyl(1.7, 122, 130, -AXES + x, y) for x in (-15.5, 15.5) for y in (-15.5, 15.5)),
    ]
    boards = []
    for y in (-39, 39):
        a, b, c, d = at(73, REAR[1]), at(110, REAR[1]), at(124, YOKE[0]), at(73, YOKE[0])
        rail = Pos(0, f.origin.Y - y + 3, 0) * prism([a, b, (b[0], 0), (c[0] - 8, 0), c, d], Plane.XZ, 6)
        for span in (REAR, YOKE):
            tab = box(-100, -82, y - 3, y + 3, *span)
            rail += f.location * tab
            if span == REAR:
                rear -= tab
            else:
                front -= tab
        boards.append(part(rail, "stringer", "board"))
    return group("roller_cradle", [part(f.location * rear, "yoke_rear", "board"), part(f.location * front, "yoke_front", "board"), *boards])


def build_helix(cfg: SorterConfig) -> Compound:
    f, where = tube_frame(cfg), place(cfg)
    a = radians(CONTACT)
    side, down = (TRACK + ROLLER) * sin(a), (TRACK + ROLLER) * cos(a)
    rollers = [tube(ROLLER, 4, TRACK_Z[0] + 0.5, TRACK_Z[0] + 7.5, -down, s * side) for s in (-1, 1)] + [tube(ROLLER, 4, 1.1, 8.1)]
    placed = where * f.location
    support = cradle(f, down, side)
    support.location = where
    return group(
        "mini_helical",
        [
            support,
            *(part(placed * r, "roller_608", "steel") for r in rollers),
            part(placed * box(-AXES - NEMA17 / 2, -AXES + NEMA17 / 2, -NEMA17 / 2, NEMA17 / 2, YOKE[0] - NEMA17_LONG, YOKE[0]), "helical_nema17", "motor"),
            part(placed * Pos(-AXES, 0, 0) * pinion(), "drive_pinion", "print"),
            part(placed * barrel(), "helical_barrel", "print_wall"),
        ],
    )
