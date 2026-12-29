"""The mini helix: a printed barrel on a laser-cut cradle, which feeds C3 a few pieces at a time.

The barrel is one print that stands on its closed back: wall, inner flight, rolling track and gear ring. It runs on three 608
bearings, no more than it needs: two under the track carry the front, and one on the axis carries the back and takes all of the thrust.
Gravity alone holds it: pushed forward by 8 mm, it lifts out. A NEMA 17 drives it through a printed pinion.
Frame: the axis of C3 at plate height, with x the way the barrel points.
"""

from functools import lru_cache
from math import acos, atan2, cos, degrees, pi, radians, sin, sqrt, tan

from build123d import Cone, Edge, Face, GeomType, Location, Plane, Pos, Rot, Shell, Solid, Vector, Wire, extrude

from .channels import channel_center
from .core import MID, MIN, WASHER, NUT_HEIGHT, box, cap_screw, cyl, grub_screw, nut, part, tube, washer
from .panels import AUX, Kit, disc, facing_y, outline
from .params import SorterConfig, polar

T = 6.0
LENGTH, INNER, WALL, FLOOR = 200.0, 72.0, 2.0, 2.4  # of the barrel
BODY = INNER + WALL
# The flight leans towards the mouth by a little more than 45 deg, so that it prints without support; pieces lie in the groove
# between it and the wall. Its depth, thickness along the barrel, slope and rise per turn, and the bevel of its crest towards the mouth, so that
# nothing wedges there
FIN, FIN_THICK, LEAN, PITCH, BEVEL = 20.0, 3.8, 1.05, 62.0, 1.8

FRONT = 114.0  # front face of the yoke that carries the drive and the rollers, along the barrel
TRACK, TRACK_Z = 78.0, (FRONT + 2.2, FRONT + 10.2)  # radius of the rolling track and both of its ends; the gear ring follows
GEAR_Z = (TRACK_Z[1], TRACK_Z[1] + 7.8)
ROLLER, CONTACT = 11.0, 55.0  # radius of a 608, and angle from the lowest line of the barrel
THRUST_SEAT = 8.0  # depth of the pocket of the rear bearing; over it a cone of 45 deg bears on the edge of its outer ring
REAR = THRUST_SEAT - 6.9 - (WASHER["washer"][8][1] + NUT_HEIGHT[8] + 1)  # front face of the rear yoke: washer, nut and shim to the bearing
STRINGERS, EDGE = {-1: -39.0, 1: 39.0}, 73.0  # places beside the axis, and their upper edge under the axis

# Involute spur gears of standard proportions, 20 deg. The rollers set the distance of the axes, so the teeth carry only torque.
MODULE, PRESSURE = 2.0, radians(20)
TEETH, PINION = 79, 20  # pitch radii 79 and 20 mm, ratio 3.95; the root of the ring lies outside the barrel
ADDENDUM, DEDENDUM, BACKLASH = MODULE, 1.25 * MODULE, 0.25
AXES = MODULE * (TEETH + PINION) / 2
FLANK = 4  # straight cuts in each flank


def tube_frame(cfg: SorterConfig) -> Plane:
    """In the frame of the kit: axis of the barrel as local z from the closed end, local x pointing up."""
    a, side = radians(cfg.helical_tilt), cfg.helical_lip_side
    axis, up = Vector(cos(a), 0, sin(a)), Vector(-sin(a), 0, cos(a))
    lip = Vector(-sqrt(cfg.helical_lip_radius**2 - side**2), side, cfg.helical_lip_z + cfg.c3_drop - SorterConfig.c3_drop)
    return Plane(origin=lip + up * INNER - axis * LENGTH, x_dir=up, z_dir=axis)


def place(cfg: SorterConfig) -> Location:
    c3 = channel_center(cfg, "C3")
    return Location((c3.X, c3.Y, 0), (0, 0, cfg.helical_heading))


def lip(cfg: SorterConfig) -> Vector:
    """Lowest point of the mouth, in the frame of the feeder: here pieces drop into C3."""
    f = tube_frame(cfg)
    return (place(cfg) * Pos(*f.from_local_coords(Vector(-INNER, 0, LENGTH)))).position


# Gear ------------------------------------------------------------------------------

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
    return outline([(*polar(r, 360 / teeth * k + side * _half_tooth(teeth, r, backlash)), 0)
                    for k in range(teeth) for side, order in ((-1, radii), (1, radii[::-1])) for r in order])


def contact_ratio() -> float:
    """Pairs of teeth in mesh, on average."""
    r1, r2 = MODULE * PINION / 2, MODULE * TEETH / 2
    reach = [sqrt((r + ADDENDUM)**2 - (r * cos(PRESSURE))**2) for r in (r1, r2)]
    return (sum(reach) - (r1 + r2) * sin(PRESSURE)) / (pi * MODULE * cos(PRESSURE))


def _pinion(kit: Kit, axis: Plane) -> None:
    """Printed standing on the front face of its teeth; the hub over them has a slot for the nut of its grub screw, open to the top.
    Heights count from the face of the motor, whose shaft is 24 mm long."""
    z0, z1, z2 = T + 0.8, T + GEAR_Z[0] - FRONT + 0.2, T + GEAR_Z[1] - FRONT
    zg = z0 + 4.4
    body = Pos(0, 0, z1) * extrude(gear(PINION, 0), amount=z2 - z1) + cyl(11, z0, z1 + 1)
    body -= cyl(2.55, 0, z2 + 1) + box(5.2, 7.8, -2.8, 2.8, 0, zg + 3.2)
    body -= Plane(origin=(2, 0, zg), z_dir=(1, 0, 0)) * cyl(1.6, 0, 25)
    kit.add(part(axis * body, "drive_pinion", "print"))
    screw, held = grub_screw((2.5, 0, zg), (1, 0, 0), 8), nut((7.8, 0, zg), (-1, 0, 0), corner=(0, 0, 1))
    kit.hardware.extend(part(axis * s, s.label, "steel", s.stock) for s in (screw, held))


# Barrel ----------------------------------------------------------------------------

def helix() -> tuple[float, float, float]:
    """Height of the root of the flight at angle 0, its rise per turn and the radius of its crest. It starts so far under the floor that the whole flight
    grows out of it: no step, and no ledge."""
    return FLOOR - LEAN * (FIN + 0.6) - FIN_THICK, PITCH, INNER - FIN


def _flight() -> Solid:
    """Left-handed, from under the floor to past the mouth: five ruled faces between helices, and two ends."""
    z, root, crest = helix()[0], INNER + 0.6, INNER - FIN
    rise = LEAN * (root - crest)
    corners = [(root, z), (root, z + FIN_THICK), (crest + BEVEL, z + FIN_THICK + rise - LEAN * BEVEL), (crest, z + FIN_THICK + rise - LEAN * BEVEL - BEVEL), (crest, z + rise)]
    lines = [Edge.make_helix(PITCH, LENGTH - z, r, center=(0, 0, h), lefthand=True) for r, h in corners]
    sides = [Face.make_surface_from_curves(a, b) for a, b in zip(lines, lines[1:] + lines[:1])]
    ends = [Face(Wire.make_polygon([e @ k for e in lines], close=True)) for k in (0, 1)]
    return Solid(Shell([*sides, *ends]))


@lru_cache(maxsize=1)
def barrel() -> Solid:
    """On its back, z = 0 to the mouth. Inside with the flight and outside with the teeth are made apart and sewn along their shared
    circles; the bevelled gear ring is one tooth sector cut by the cone and rotated once for every tooth instead of intersecting all teeth at once."""
    z0, z1 = TRACK_Z
    z2, z_cone = GEAR_Z[1], z0 - (TRACK - BODY)
    inside = cyl(BODY, 0, LENGTH) - cyl(INNER, FLOOR, LENGTH + 1) + (_flight() & cyl(INNER + 0.6, FLOOR - 0.5, LENGTH))
    # pocket of the rear bearing, and the cone that covers it
    r, seat = ROLLER + 0.1, THRUST_SEAT
    inside += cyl(r + 2.4, 0, seat + 1) + Pos(0, 0, seat + 1) * Cone(r + 2.4, 3, r - 0.6, align=(MID, MID, MIN))
    inside -= cyl(r, -1, seat) + Pos(0, 0, seat) * Cone(r, 1.2, r - 1.2, align=(MID, MID, MIN))

    pitch = MODULE * TEETH / 2
    root, tip = pitch - DEDENDUM, pitch + ADDENDUM
    low = max(root, pitch * cos(PRESSURE))
    radii = [low + (tip - low) * k / FLANK for k in range(FLANK + 1)]
    if low > root:
        radii.insert(0, root)
    pts = [(*polar(rad, side * _half_tooth(TEETH, rad, BACKLASH)), 0)
           for side, order in ((-1, radii), (1, radii[::-1])) for rad in order]
    half_ang, r_in = 180.0 / TEETH, BODY - 0.5
    ring_pts = [(*polar(r_in, -half_ang), 0), (*polar(root, -half_ang), 0), *pts, (*polar(root, half_ang), 0), (*polar(r_in, half_ang), 0)]
    tooth = Pos(0, 0, z1) * extrude(outline(ring_pts, 0, 0), amount=z2 - z1)
    cone = Pos(0, 0, z1) * Cone(TRACK, TRACK + 12, 12, align=(MID, MID, MIN))
    tooth_bev = (tooth & cone) - cyl(BODY, z1 - 1, z2 + 1)
    ann_sec = outline([(*polar(root - 0.5, -half_ang), 0), (*polar(TRACK + 1, -half_ang), 0), (*polar(TRACK + 1, half_ang), 0), (*polar(root - 0.5, half_ang), 0)], 0, 0)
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


@lru_cache(maxsize=None)
def barrel_sweep(play: float = 0.0) -> tuple[Solid, ...]:
    """What the turning barrel can touch, as bodies of revolution: outside, with the teeth at their tips, and the pocket left open.
    `play` makes all of it thicker, to ask for that much air."""
    r, tip = ROLLER + 0.1 - play, TRACK + ADDENDUM + play
    walls = cyl(BODY + play, 0, LENGTH) - cyl(r, -1, THRUST_SEAT) - Pos(0, 0, THRUST_SEAT) * Cone(r, 1.2, r - 1.2, align=(MID, MID, MIN))
    return (walls.solids()[0], cyl(TRACK + play, *TRACK_Z), cyl(tip, *GEAR_Z))


# Cradle ----------------------------------------------------------------------------

def _square(f: Plane, z: float) -> Plane:
    """Plane square to the barrel, `z` along it."""
    return Plane(origin=f.from_local_coords(Vector(0, 0, z)), x_dir=f.x_dir, z_dir=f.z_dir)


def _cradle(kit: Kit, f: Plane) -> None:
    """Two yokes square to the barrel and two upright stringers between them, screwed to the feeder plate from below."""
    def at(z, d, y=0.0):  # d under the axis; the y of the sketch of a yoke runs against that of the kit
        return f.from_local_coords(Vector(-d, -y, z))

    def deep(z, height):  # distance under the axis of a height over the plate
        return at(z, 0).Z / f.x_dir.Z - height / f.x_dir.Z

    foot = other = STRINGERS[1] + 9
    a = radians(CONTACT)
    side, down = (TRACK + ROLLER) * sin(a), (TRACK + ROLLER) * cos(a)  # of the front rollers
    low, high = deep(REAR - T, 5), AXES + 24
    rear = kit.board("yoke_rear", T, _square(f, REAR - T), [(15, -15), (15, 15), (-60, other), (12 - low, other), (-low, other - 8), (-low, -foot), (-60, -foot)])
    front = kit.board("yoke_front", T, _square(f, FRONT - T), [(11 - down, -side - 4), (11 - down, side + 4), (1 - down, side + 12), (-13 - down, side + 12), (-93, other), (-high, other), (-high, -foot), (-93, -foot), (-13 - down, -side - 12), (1 - down, -side - 12)])
    front.cuts.append(disc(BODY + 3))

    for s in (-1, 1):  # both front rollers
        kit.axle(front, at(FRONT, down, s * side), f.z_dir)
    _pinion(kit, kit.motor("helical_nema17", front, at(FRONT - T - 1, AXES), f.x_dir))

    # The rear bearing is pushed against its shim and needs nothing in front of it
    out, flat = f.z_dir, WASHER["washer"][8][1]
    front_of_yoke, behind = at(REAR, 0), at(REAR - T, 0)
    rear.drill(front_of_yoke, 4.1)
    start = THRUST_SEAT - 6.9 - REAR
    kit.hardware.extend([washer(behind, -out, 8), cap_screw(behind - out * flat, out, 30, 8), washer(front_of_yoke, out, 8), nut(front_of_yoke + out * flat, out, 8)])
    for z, r_out, r_in, high_, name in ((start - 1, 6, 4.1, 1, "axle_shim"), (start, 11, 4, 7, "bearing_608")):
        kit.add(part(Plane(origin=front_of_yoke + out * z, z_dir=out) * tube(r_out, r_in, 0, high_), name, "steel"))

    for s in (-1, 1):
        y, d1, d2 = STRINGERS[s], deep(REAR, 6), high - 3
        p, q = [at(REAR, d, y) for d in (EDGE, d1)], [at(FRONT - T, d, y) for d in (EDGE, d2)]
        toe = q[1].X - 8
        stringer = kit.board("stringer", T, facing_y(f.origin.Y + y + T / 2), [(v.X, v.Z) for v in (p[0], p[1], Vector(p[1].X, 0, 0), Vector(toe, 0, 0), q[1], q[0])])
        stringer.zip_tie(at(60, 0).X, 30)
        kit.join(rear, stringer, *p, tabs=(9,), screws=(25,))
        kit.join(front, stringer, *q, tabs=(14, 50), screws=(32,))
        kit.join(kit.plate, stringer, (p[1].X, f.origin.Y + y, 0), (toe, f.origin.Y + y, 0), screws=FEET, slot=5)
        for x in SPARE:
            stringer.drill((p[1].X + x, stringer.plane.origin.Y, 14), AUX)


FEET = (16, 60)  # screws of each stringer into the feeder plate: all on one half of it, clear of the beams
SPARE = (38, 82)  # and free M3 holes over them


def cradle(cfg: SorterConfig) -> Kit:
    """All but the barrel, which takes the longest to build and which nothing that is cut depends on."""
    return _cradle_cached(
        cfg.c3_drop, cfg.chute_angle, cfg.c4_at, cfg.c3_bearing, cfg.helical_heading, cfg.helical_tilt,
        cfg.helical_lip_z, cfg.helical_lip_radius, cfg.helical_lip_side,
        cfg.feeder_plate_thickness, cfg.dry_fit, cfg.deck_ply,
    )


@lru_cache(maxsize=None)
def _cradle_cached(c3_drop, chute_angle, c4_at, c3_bearing, heading, tilt, lip_z, lip_radius, lip_side, plate_t, dry_fit, deck_ply) -> Kit:
    cfg = SorterConfig(
        c3_drop=c3_drop, chute_angle=chute_angle, c4_at=c4_at, c3_bearing=c3_bearing, helical_heading=heading,
        helical_tilt=tilt, helical_lip_z=lip_z, helical_lip_radius=lip_radius, helical_lip_side=lip_side,
        feeder_plate_thickness=plate_t, dry_fit=dry_fit, deck_ply=deck_ply,
    )
    kit = Kit(cfg, place(cfg))
    kit.unit = "roller_cradle"
    _cradle(kit, tube_frame(cfg))
    return kit


def placed_barrel(cfg: SorterConfig) -> Solid:
    """In the frame of the feeder."""
    return part((place(cfg) * tube_frame(cfg).location) * barrel(), "helical_barrel", "print_wall")
